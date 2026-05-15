/* ────────────────────────────────────────────────────────────────────────────
   AHL Underwriting Engine — Frontend Logic
──────────────────────────────────────────────────────────────────────────── */

// ── State ─────────────────────────────────────────────────────────────────
let selectedFiles = [];
let currentSessionId = null;
let currentLoanData  = {};

// ── Step navigation ───────────────────────────────────────────────────────
function goToStep(n) {
  [1, 2, 3].forEach(i => {
    const panel = document.getElementById(`step${i}`);
    const ind   = document.getElementById(`step${i}-indicator`);
    if (panel) panel.style.display  = (i === n) ? '' : 'none';
    if (panel) panel.classList.toggle('active', i === n);
    if (ind)   ind.classList.remove('active', 'done');
    if (ind) {
      if (i === n)      ind.classList.add('active');
      else if (i < n)   ind.classList.add('done');
    }
  });
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

// ── File handling ─────────────────────────────────────────────────────────
function handleDragOver(e) {
  e.preventDefault();
  document.getElementById('uploadZone').classList.add('drag-over');
}
function handleDragLeave(e) {
  document.getElementById('uploadZone').classList.remove('drag-over');
}
function handleDrop(e) {
  e.preventDefault();
  document.getElementById('uploadZone').classList.remove('drag-over');
  addFiles(Array.from(e.dataTransfer.files));
}
function handleFileSelect(e) {
  addFiles(Array.from(e.target.files));
  e.target.value = '';   // allow re-selecting same file
}

function addFiles(newFiles) {
  newFiles.forEach(f => {
    const ext = f.name.split('.').pop().toLowerCase();
    if (!['pdf','xml','docx','xlsx','xls','txt'].includes(ext)) {
      toast(`"${f.name}" — unsupported file type`, 'error');
      return;
    }
    if (f.size > 50 * 1024 * 1024) {
      toast(`"${f.name}" exceeds 50 MB limit`, 'error');
      return;
    }
    if (!selectedFiles.find(x => x.name === f.name && x.size === f.size)) {
      selectedFiles.push(f);
    }
  });
  renderFileList();
}

function removeFile(idx) {
  selectedFiles.splice(idx, 1);
  renderFileList();
}

function renderFileList() {
  const container = document.getElementById('fileList');
  const btn = document.getElementById('btnExtract');

  if (!selectedFiles.length) {
    container.style.display = 'none';
    btn.disabled = true;
    return;
  }

  container.style.display = '';
  btn.disabled = false;
  container.innerHTML = selectedFiles.map((f, i) => `
    <div class="file-item">
      <span class="file-icon">${fileIcon(f.name)}</span>
      <span class="file-name">${esc(f.name)}</span>
      <span class="file-size">${formatBytes(f.size)}</span>
      <button class="file-remove" onclick="removeFile(${i})" title="Remove">✕</button>
    </div>
  `).join('');
}

function fileIcon(name) {
  const ext = name.split('.').pop().toLowerCase();
  return { pdf: '📄', xml: '🗂️', docx: '📝', xlsx: '📊', xls: '📊', txt: '📋' }[ext] || '📁';
}

function formatBytes(b) {
  if (b < 1024) return `${b} B`;
  if (b < 1024*1024) return `${(b/1024).toFixed(1)} KB`;
  return `${(b/1024/1024).toFixed(1)} MB`;
}

function esc(str) {
  return String(str)
    .replace(/&/g,'&amp;').replace(/</g,'&lt;')
    .replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

// ── Upload & Extract ──────────────────────────────────────────────────────
async function runExtract() {
  if (!selectedFiles.length) return;

  showOverlay('Uploading documents…');

  const fd = new FormData();
  selectedFiles.forEach(f => fd.append('files', f));

  try {
    setProgress(20, 'Uploading…');
    document.getElementById('uploadProgress').style.display = '';

    const res  = await fetch('/upload', { method: 'POST', body: fd });
    const json = await res.json();

    if (!json.ok) {
      hideOverlay();
      toast(json.error || 'Upload failed', 'error');
      return;
    }

    setProgress(75, 'Extracting loan data…');
    await sleep(300);
    setProgress(100, 'Done!');

    currentSessionId = json.session_id;
    currentLoanData  = json.data || {};

    hideOverlay();
    populateForm(currentLoanData);
    goToStep(2);
    toast('Data extracted — please review and confirm', 'success');

  } catch (err) {
    hideOverlay();
    toast('Network error: ' + err.message, 'error');
  }
}

function setProgress(pct, label) {
  document.getElementById('progressFill').style.width  = pct + '%';
  document.getElementById('progressLabel').textContent = label;
}

// ── Populate form from extracted data ────────────────────────────────────
function populateForm(data) {
  const fields = [
    'borrower_name','coborrower_name','fico_score','credit_report_date',
    'subject_property_address','subject_property_county','occupancy','units',
    'appraised_value','loan_amount','ltv','loan_purpose','interest_rate',
    'amort_type','loan_term','is_interest_only','io_term','program','doc_type',
    'lien_position','rental_income','dscr_ratio','monthly_income','expense_factor',
    'dti_ratio','down_payment','closing_costs','reserves_amount','reserve_months',
    'cash_out_amount','broker_company','broker_nmls','lo_name','lo_nmls',
    'lo_phone','lo_email','approval_date','expiration_date','loan_number',
    'underwriter_name',
  ];

  fields.forEach(key => {
    const el = document.getElementById(`f_${key}`);
    if (!el) return;
    const val = data[key];
    if (val !== undefined && val !== null && val !== '') {
      el.value = String(val);
      el.classList.add('extracted');
    }
  });

  // Show/hide conditional program fields
  updateProgramFields();
}

function updateProgramFields() {
  const prog = document.getElementById('f_program').value;
  const isDSCR = prog === 'DSCR';
  const isBS   = prog.toLowerCase().includes('bank statement');

  document.getElementById('dscrFields').style.display     = isDSCR ? '' : 'none';
  document.getElementById('bankStmtFields').style.display = isBS   ? '' : 'none';
}

document.addEventListener('DOMContentLoaded', () => {
  const progSel = document.getElementById('f_program');
  if (progSel) progSel.addEventListener('change', updateProgramFields);
  updateProgramFields();
});

// ── Collect form data ─────────────────────────────────────────────────────
function collectFormData() {
  const data = {};
  document.querySelectorAll('#loanForm [name]').forEach(el => {
    const v = el.value.trim();
    if (v !== '') data[el.name] = v;
  });

  // Coerce numeric types
  ['fico_score','loan_amount','ltv','interest_rate','loan_term','io_term',
   'units','rental_income','dscr_ratio','monthly_income','down_payment',
   'closing_costs','reserves_amount','reserve_months','cash_out_amount',
   'appraised_value'].forEach(k => {
    if (data[k] !== undefined) {
      const num = parseFloat(String(data[k]).replace(/[,$%]/g, ''));
      if (!isNaN(num)) data[k] = num;
    }
  });

  // Boolean
  if (data.is_interest_only !== undefined) {
    data.is_interest_only = data.is_interest_only === 'true';
  }

  return data;
}

// ── Preview conditions ────────────────────────────────────────────────────
async function previewConditions() {
  const data = collectFormData();
  showOverlay('Calculating conditions…');

  try {
    const res  = await fetch('/conditions', {
      method:  'POST',
      headers: {'Content-Type': 'application/json'},
      body:    JSON.stringify({ data })
    });
    const json = await res.json();
    hideOverlay();

    if (!json.ok) { toast(json.error, 'error'); return; }

    renderConditionsPreview(json.conditions);
    document.getElementById('conditionsPreview').style.display = '';
    document.getElementById('conditionsPreview').scrollIntoView({ behavior: 'smooth', block: 'start' });

  } catch (err) {
    hideOverlay();
    toast('Error: ' + err.message, 'error');
  }
}

// ── Generate approval ─────────────────────────────────────────────────────
async function runGenerate() {
  const data = collectFormData();

  // Basic validation
  if (!data.borrower_name) { toast('Borrower name is required', 'error'); return; }
  if (!data.loan_amount)   { toast('Loan amount is required', 'error');   return; }

  showOverlay('Underwriting loan…');

  try {
    const res = await fetch('/underwrite', {
      method:  'POST',
      headers: {'Content-Type': 'application/json'},
      body:    JSON.stringify({ data, session_id: currentSessionId })
    });
    const json = await res.json();
    hideOverlay();

    if (!json.ok) { toast(json.error || 'Generation failed', 'error'); return; }

    // Show results
    currentSessionId = json.session_id;
    showResults(json);
    goToStep(3);

  } catch (err) {
    hideOverlay();
    toast('Error: ' + err.message, 'error');
  }
}

function showResults(json) {
  // Summary card
  const s = json.summary || {};
  document.getElementById('summaryCard').innerHTML = `
    <div class="summary-stat">
      <span class="stat-value">${esc(formatCurrency(s.loan_amount))}</span>
      <span class="stat-label">Loan Amount</span>
    </div>
    <div class="summary-stat">
      <span class="stat-value">${s.ptd_open || 0}</span>
      <span class="stat-label">Open PTD Conditions</span>
    </div>
    <div class="summary-stat">
      <span class="stat-value">${(s.ptd_total||0) + (s.ptc_total||0) + (s.ptf_total||0)}</span>
      <span class="stat-label">Total Conditions</span>
    </div>
  `;

  // Download buttons
  const docxLink = document.getElementById('downloadDocx');
  const pdfLink  = document.getElementById('downloadPdf');

  if (json.docx_url) {
    docxLink.href = json.docx_url;
    docxLink.style.display = '';
  } else {
    docxLink.style.display = 'none';
  }

  if (json.pdf_url) {
    pdfLink.href = json.pdf_url;
    pdfLink.style.display = '';
  } else {
    pdfLink.style.display = 'none';
  }

  // Step 3 subtitle
  document.getElementById('step3Subtitle').textContent =
    `${esc(s.borrower || 'Loan')} — ${esc(s.program || '')} — ${esc(formatCurrency(s.loan_amount))}`;

  // Conditions summary on results page
  if (json.conditions) {
    const el = document.getElementById('conditionsResult');
    el.innerHTML = '<h3 style="font-size:14px;font-weight:700;color:var(--navy-mid);margin-bottom:16px;text-transform:uppercase;letter-spacing:.5px">Conditions Summary</h3>' +
      renderConditionsHTML(json.conditions);
  }
}

// ── Conditions rendering ──────────────────────────────────────────────────
function renderConditionsPreview(conditions) {
  document.getElementById('conditionsBody').innerHTML = renderConditionsHTML(conditions);
}

function renderConditionsHTML(conditions) {
  const groups = [
    { key: 'ptd', label: 'Prior to Document (PTD)' },
    { key: 'ptc', label: 'Prior to Closing (PTC)' },
    { key: 'ptf', label: 'Prior to Funding (PTF)' },
  ];

  return groups.map(g => {
    const list = conditions[g.key] || [];
    if (!list.length) return '';

    const items = list.map(c => {
      const isInfo  = c.description && c.description.toLowerCase().startsWith('informational');
      const isOpen  = c.is_open && !isInfo;
      const cls     = isInfo ? 'info' : (isOpen ? 'open' : 'closed');
      const badge   = isInfo ? 'INFO' : (isOpen ? 'OPEN' : 'CLEARED');
      const bcls    = isInfo ? 'badge-info' : (isOpen ? 'badge-open' : 'badge-closed');

      return `
        <div class="cond-item ${cls}">
          <span class="cond-code">${esc(c.code || '')}</span>
          <div class="cond-text">
            <div class="cond-name">${esc(c.name || '')}</div>
            <div class="cond-desc">${esc(c.description || '')}</div>
          </div>
          <span class="cond-badge ${bcls}">${badge}</span>
        </div>`;
    }).join('');

    return `
      <div class="cond-group">
        <div class="cond-group-title">${g.label} &mdash; ${list.length} condition${list.length !== 1 ? 's' : ''}</div>
        ${items}
      </div>`;
  }).join('');
}

// ── Reset ─────────────────────────────────────────────────────────────────
function resetAll() {
  selectedFiles    = [];
  currentSessionId = null;
  currentLoanData  = {};

  renderFileList();
  document.getElementById('uploadProgress').style.display = 'none';
  document.getElementById('conditionsPreview').style.display = 'none';

  // Clear form
  document.querySelectorAll('#loanForm input, #loanForm select').forEach(el => {
    el.value = '';
    el.classList.remove('extracted');
  });

  goToStep(1);
}

// ── Logout ────────────────────────────────────────────────────────────────
async function doLogout() {
  await fetch('/logout', { method: 'POST' });
  window.location.href = '/login';
}

// ── UI helpers ────────────────────────────────────────────────────────────
function showOverlay(label) {
  document.getElementById('overlayLabel').textContent = label || 'Processing…';
  document.getElementById('overlay').style.display = '';
}

function hideOverlay() {
  document.getElementById('overlay').style.display = 'none';
}

let toastTimer = null;
function toast(msg, type = '') {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.className   = 'toast' + (type ? ` ${type}` : '');
  el.style.display = '';
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.style.display = 'none'; }, 4000);
}

function sleep(ms) {
  return new Promise(r => setTimeout(r, ms));
}

function formatCurrency(val) {
  const n = parseFloat(String(val || '').replace(/[,$%]/g,''));
  if (isNaN(n)) return String(val || '');
  return '$' + n.toLocaleString('en-US', { maximumFractionDigits: 0 });
}

"""
approval_generator.py — AHL Approval Template Population
Generates DOCX + PDF from loan data and underwriting conditions.
"""
import os
import re
import html
import zipfile
import shutil
import tempfile
from datetime import date

TEMPLATE_PATH = os.path.join(os.path.dirname(__file__), 'template_assets', 'AHL_Approval_Template_Fixed.docx')


def esc(text):
    return html.escape(str(text), quote=False)


# ─────────────────────────────────────────────────────────────────────────────
# XML PARAGRAPH BUILDERS
# ─────────────────────────────────────────────────────────────────────────────

def _make_para(text_content, bold=False, size='18', color=None, indent=None):
    rpr_inner = [
        '<w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/>',
        f'<w:sz w:val="{size}"/>',
    ]
    if bold:
        rpr_inner.append('<w:b/>')
    if color:
        rpr_inner.append(f'<w:color w:val="{color}"/>')
    rpr_xml = '<w:rPr>' + ''.join(rpr_inner) + '</w:rPr>'
    ppr_inner = [
        '<w:tabs><w:tab w:val="left" w:pos="1692"/></w:tabs>',
        '<w:spacing w:before="40" w:after="80"/>',
    ]
    if indent:
        ppr_inner.append(f'<w:ind w:left="{indent}"/>')
    ppr_inner.append(rpr_xml)
    ppr_xml = '<w:pPr>' + ''.join(ppr_inner) + '</w:pPr>'
    return (
        f'<w:p>{ppr_xml}'
        f'<w:r>{rpr_xml}<w:t xml:space="preserve">{text_content}</w:t></w:r>'
        f'</w:p>'
    )


def _cond_xml(cond_dict):
    """Convert a condition dict to XML paragraphs."""
    code = cond_dict['code']
    name = cond_dict['name']
    desc = cond_dict.get('description', '')
    owner = cond_dict.get('owner', 'LP')
    is_open = cond_dict.get('is_open', False)
    color = 'CC0000' if is_open else None
    open_flag = '  [OPEN - BROKER ACTION REQUIRED]' if is_open else ''
    header = esc(f'{code}  {name}{open_flag}  [{owner}]')
    paras = [_make_para(header, bold=is_open, color=color)]
    if desc:
        paras.append(_make_para(esc(desc), indent='360'))
    return '\n'.join(paras)


# ─────────────────────────────────────────────────────────────────────────────
# MAIN GENERATOR
# ─────────────────────────────────────────────────────────────────────────────

def generate_approval(data, conditions, output_dir):
    """
    Populate the AHL approval template and save DOCX + PDF.
    Returns { 'docx': path, 'pdf': path, 'filename_base': str }
    """
    # Normalize alternate key names so both the web form and direct scripts work
    data = dict(data)  # don't mutate caller's dict
    if 'subject_property_address' in data and not data.get('property_address'):
        data['property_address'] = data['subject_property_address']
    if 'subject_property_county' in data and not data.get('property_county'):
        data['property_county'] = data['subject_property_county']
    if 'underwriter_name' in data and not data.get('underwriter'):
        data['underwriter'] = data['underwriter_name']
    if 'loan_purpose' in data and not data.get('purpose_display'):
        data['purpose_display'] = data['loan_purpose']

    # Build filename from borrower_last; fall back to parsing borrower_name
    borrower_last = data.get('borrower_last', '').strip().upper()
    if not borrower_last:
        full = data.get('borrower_name', 'BORROWER').strip()
        borrower_last = full.split()[-1].upper() if full else 'BORROWER'
    today_str = date.today().strftime('%Y-%m-%d')
    filename_base  = f"{borrower_last}_Approval_{today_str}"

    # Unpack template to a temp dir
    tmpdir = tempfile.mkdtemp(prefix='ahl_approval_')
    try:
        with zipfile.ZipFile(TEMPLATE_PATH, 'r') as z:
            z.extractall(tmpdir)

        xml_path = os.path.join(tmpdir, 'word', 'document.xml')
        with open(xml_path, 'r', encoding='utf-8') as f:
            xml = f.read()

        # ── Build display strings ────────────────────────────────────────────
        program_display, doc_type_display, loan_program_display = _build_program_labels(data)
        fico_display = _build_fico_display(data)
        payment_display = _build_payment_display(data)
        reserves_display = _build_reserves_display(data)
        income_display = _build_income_display(data)
        dti_display = _build_dti_display(data)
        lo_full = _build_lo_display(data)

        approval_date = data.get('approval_date', date.today().strftime('%m/%d/%Y'))
        approval_expire = data.get('approval_expire', '')
        if not approval_expire:
            from datetime import timedelta
            exp = date.today() + timedelta(days=90)
            approval_expire = exp.strftime('%m/%d/%Y')

        amort_type = data.get('amort_type', '30-Year Fixed')
        if data.get('io_yn', 'No').lower().startswith('yes'):
            amort_type = f'{amort_type} / Interest Only'

        term = data.get('term_months', '360')
        months_due_in = f'{term} / {term}'

        # ── Placeholder replacements ─────────────────────────────────────────
        replacements = {
            '{{Loan Number}}':            data.get('loan_number', 'TBD - Assign at Submission'),
            '{{Approval Date}}':          approval_date,
            '{{Borrower Last Name}}':     data.get('borrower_last', ''),
            '{{Borrower First Name}}':    data.get('borrower_first', ''),
            '{{Borrower Credit Score}}':  fico_display,
            '{{Co-Borrower Last Name}}':  data.get('coborrower_last', 'N/A'),
            '{{Co-Borrower First Name}}': data.get('coborrower_first', ''),
            '{{Co-Borrower Credit Score}}': data.get('coborrower_fico', 'N/A'),
            '{{Loan Officer Full Name}}': data.get('lo_name', ''),
            '{{Loan Officer Phone}}':     data.get('lo_phone', ''),
            '{{Loan Officer Email}}':     data.get('lo_email', ''),
            '{{Account Manager Full Name}}': 'Elaine Valdez',
            '{{Account Manager Phone}}':  '951-440-1599',
            '{{Account Manager Email}}':  'Elaine.valdez@ahlfunding.com',
            '{{Account Executive Name}}': data.get('ae_name', ''),
            '{{Underwriter Name}}':       data.get('underwriter', 'TBD'),
            '{{Property Address}}':       data.get('property_address', ''),
            '{{Property County}}':        data.get('property_county', ''),
            '{{Occupancy}}':              data.get('occupancy', ''),
            '{{Property Type}}':          data.get('property_type', 'Single Family Residence (1-Unit)'),
            '{{Units}}':                  data.get('units', '1'),
            '{{Estimated Valuie}}':       _fmt_currency(data.get('estimated_value', 'TBD')),
            '{{Appraised Value}}':        _fmt_currency(data.get('appraised_value', 'TBD')),
            '{{Sales Price}}':            _fmt_currency(data.get('sales_price', 'N/A')),
            '{{Loan Amount}}':            _fmt_currency(data.get('loan_amount', '')),
            '{{Loan Program}}':           loan_program_display,
            '{{Purpose of Loan}}':        data.get('purpose_display', data.get('loan_purpose', '')),
            '{{Type of Loan}}':           'Non-QM / Conventional',
            '{{IO Y/N}}':                 data.get('io_yn', 'No'),
            '{{Payment}}':                payment_display,
            '{{Lien Position}}':          data.get('lien_position', '1st'),
            '{{Amort Type}}':             amort_type,
            '{{Months Due In}}':          months_due_in,
            '{{LTV}}':                    data.get('ltv', ''),
            '{{CLTV}}':                   data.get('cltv', data.get('ltv', '')),
            '{{PPP Term}}':               data.get('ppp_term', '3-Year PPP'),
            '{{Impound Y/N}}':            data.get('impounds', 'TBD at Closing'),
            '{{Doc Type}}':               doc_type_display,
            '{{Cash Out}}':               data.get('cash_out', 'N/A'),
            '{{DSCR Ratio}}':             data.get('dscr_ratio', 'N/A'),
            '{{Reserves}}':               reserves_display,
            '{{Interest Rate}}':          _fmt_rate(data.get('note_rate', '')),
            '{{Qualifying Rate}}':        _fmt_rate(data.get('qualifying_rate', data.get('note_rate', ''))),
            '{{DTI}}':                    dti_display,
            '{{Borrwer Income}}':         income_display,
            '{{Co-Borrower Income}}':     data.get('coborrower_income', 'N/A'),
            '{{Program}}':                program_display,
            '{{CTC Date}}':               data.get('ctc_date', 'TBD'),
            '{{Approval Expire Date}}':   approval_expire,
            '{{Sus Date}}':               data.get('sus_date', 'N/A'),
            '{{Lock Expiration Date}}}':  data.get('lock_expiration', 'TBD'),
        }

        for ph, val in replacements.items():
            xml = xml.replace(ph, esc(str(val)))

        # Fix hardcoded broker name — show Loan Originator Organization Name ONLY (no NMLS)
        broker_display = data.get('broker_company', '') or data.get('broker_name', '')
        if broker_display:
            xml = xml.replace('AHL Funding d/b/a American Home Loans', esc(broker_display))

        # ── Build condition XML blocks ────────────────────────────────────────
        ptd_paras = [_make_para(esc('PTD: Prior to Document Conditions'), bold=True)]
        ptd_paras.append(_make_para(esc('BROKER SUBMIT (LP):'), bold=True))
        for c in conditions.get('ptd', []):
            ptd_paras.append(_cond_xml(c))

        ptc_paras = [_make_para(esc('PTC: Prior to Closing Conditions'), bold=True)]
        for c in conditions.get('ptc', []):
            ptc_paras.append(_cond_xml(c))

        ptf_paras = [_make_para(esc('PTF: Prior to Funding Conditions'), bold=True)]
        for c in conditions.get('ptf', []):
            ptf_paras.append(_cond_xml(c))

        ptd_xml = '\n'.join(ptd_paras)
        ptc_xml = '\n'.join(ptc_paras)
        ptf_xml = '\n'.join(ptf_paras)

        # Inject into {{Condition Sets}} placeholders
        pattern = re.compile(
            r'<w:p\b[^>]*>(?:(?!<w:p\b).)*<w:t[^>]*>\{\{Condition Sets\}\}</w:t>(?:(?!</w:p>).)*</w:p>',
            re.DOTALL
        )
        for rep in [ptd_xml, ptc_xml, ptf_xml]:
            m = pattern.search(xml)
            if m:
                xml = xml[:m.start()] + rep + xml[m.end():]

        # Write updated XML
        with open(xml_path, 'w', encoding='utf-8') as f:
            f.write(xml)

        # ── Pack back to DOCX ─────────────────────────────────────────────────
        docx_path = os.path.join(output_dir, f'{filename_base}.docx')
        with zipfile.ZipFile(docx_path, 'w', zipfile.ZIP_DEFLATED) as zout:
            for root_dir, dirs, files in os.walk(tmpdir):
                for file in files:
                    abs_p = os.path.join(root_dir, file)
                    arc_p = os.path.relpath(abs_p, tmpdir)
                    zout.write(abs_p, arc_p)

        # ── Generate PDF ──────────────────────────────────────────────────────
        pdf_path = os.path.join(output_dir, f'{filename_base}.pdf')
        _generate_pdf_from_docx(docx_path, pdf_path)

        return {'docx': docx_path, 'pdf': pdf_path, 'filename_base': filename_base}

    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


# ─────────────────────────────────────────────────────────────────────────────
# PDF GENERATION
# ─────────────────────────────────────────────────────────────────────────────

def _generate_pdf_from_docx(docx_path, pdf_path):
    """Generate a readable PDF from the DOCX using reportlab."""
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

        lines = _docx_to_lines(docx_path)
        doc = SimpleDocTemplate(pdf_path, pagesize=letter,
                                leftMargin=0.6*inch, rightMargin=0.6*inch,
                                topMargin=0.5*inch, bottomMargin=0.5*inch)
        normal = ParagraphStyle('N', fontName='Helvetica', fontSize=8, leading=11, spaceAfter=2)
        bold_s = ParagraphStyle('B', fontName='Helvetica-Bold', fontSize=8.5, leading=12, spaceAfter=3)
        small  = ParagraphStyle('S', fontName='Helvetica', fontSize=7, leading=9, spaceAfter=1,
                                textColor=colors.HexColor('#444444'))
        story = []
        for line in lines:
            if not line.strip():
                story.append(Spacer(1, 3)); continue
            raw = html.unescape(line)
            if any(kw in raw for kw in ['AHL FUNDING', 'Underwriting Conditional Approval',
                                         'Borrower Information', 'Broker Information',
                                         'Property Information', 'Loan Information',
                                         'Important Dates', 'BROKER SUBMIT', 'UNDERWRITER TASKS',
                                         'PTD: Prior', 'PTC: Prior', 'PTF: Prior',
                                         'Conditions &', 'OPEN - BROKER']):
                story.append(Paragraph(line, bold_s))
            elif (raw.startswith('Page ') or 'AHL Funding DBA' in raw or
                  'v.10' in raw or raw.startswith('Loan #')):
                story.append(Paragraph(line, small))
            else:
                story.append(Paragraph(line, normal))
        doc.build(story)
    except Exception as e:
        # Non-fatal — DOCX is still available
        print(f'PDF generation warning: {e}')


def _docx_to_lines(docx_path):
    with zipfile.ZipFile(docx_path, 'r') as z:
        with z.open('word/document.xml') as f:
            xml = f.read().decode('utf-8')
    paras = re.findall(r'<w:p\b[^>]*>(.*?)</w:p>', xml, re.DOTALL)
    lines = []
    for para in paras:
        texts = re.findall(r'<w:t[^>]*>(.*?)</w:t>', para, re.DOTALL)
        raw = ''.join(texts)
        raw = (raw.replace('&lt;', '<').replace('&gt;', '>')
                  .replace('&amp;', '&').replace('&#xa0;', ' '))
        lines.append(html.escape(raw))
    return lines


# ─────────────────────────────────────────────────────────────────────────────
# DISPLAY STRING BUILDERS
# ─────────────────────────────────────────────────────────────────────────────

def _build_program_labels(data):
    program = data.get('program', 'dscr')
    labels = {
        'dscr':         ('Fusion Series / DSCR Investor',
                         'Fusion - Investor DSCR (01)',
                         'DSCR'),
        'bank_stmt_12': ('Fusion Series / 12-Mo Business Bank Statements',
                         'Fusion - 12-Month Business Bank Statements (03)',
                         '12-Month Business Bank Statements'),
        'bank_stmt_24': ('Fusion Series / 24-Mo Personal Bank Statements',
                         'Fusion - 24-Month Personal Bank Statements (04)',
                         '24-Month Personal Bank Statements'),
        'full_doc':     ('Fusion Series / Full Documentation',
                         'Fusion - Full Documentation (01)',
                         'Full Documentation'),
    }
    return labels.get(program, (program, program, program))


def _build_fico_display(data):
    eq   = str(data.get('fico_eq',  '') or '').strip()
    tu   = str(data.get('fico_tu',  '') or '').strip()
    ex   = str(data.get('fico_ex',  '') or '').strip()
    qual = str(data.get('fico_qualifying', '') or '').strip()

    # Fall back to fico_score for the qualifying score if not explicitly set
    if not qual:
        fs = data.get('fico_score', '')
        if fs:
            qual = str(fs)

    if eq or tu or ex:
        eq_label = eq if eq else 'N/A'
        tu_label = tu if tu else 'N/A'
        ex_label = ex if ex else 'N/A'
        return (f"EQ: {eq_label}  |  TU: {tu_label}  |  EX: {ex_label}  |  "
                f"Qualifying Score: {qual or 'TBD'}")

    # If no bureau breakdown, show qualifying score alone if we have it
    if qual:
        return f"Qualifying Score: {qual}"

    return data.get('fico_display', 'See Credit Report')


def _build_payment_display(data):
    payment = data.get('payment', '')
    if payment:
        return payment
    try:
        loan = float(str(data.get('loan_amount', '0')).replace(',', ''))
        rate = float(str(data.get('note_rate', '0')).replace('%', '')) / 100 / 12
        if data.get('io_yn', 'No').lower().startswith('yes'):
            pmt = loan * rate
            return f'{pmt:,.2f}  (IO P&I @ {data.get("note_rate","")})'
        elif rate > 0:
            n = 360
            pmt = loan * rate * (1 + rate)**n / ((1 + rate)**n - 1)
            return f'{pmt:,.2f}  (P&I)'
    except Exception:
        pass
    return 'TBD'


def _build_reserves_display(data):
    reserves = data.get('reserves', '')
    if reserves:
        return reserves
    try:
        payment = data.get('payment', '')
        pmt_num = float(str(payment).split()[0].replace(',', ''))
        mo = int(data.get('reserves_months', '6'))
        res = pmt_num * mo
        return f'{res:,.0f}  (est. {mo} months PITIA)'
    except Exception:
        return 'TBD'


def _build_income_display(data):
    program = data.get('program', 'dscr')
    income  = data.get('income', '')
    if program == 'dscr':
        return 'N/A - DSCR'
    if income:
        return f'{income}  ({_income_label(program)})'
    return 'TBD'


def _income_label(program):
    labels = {
        'bank_stmt_12': '12-mo Bus BS, 35% expense factor',
        'bank_stmt_24': '24-mo Personal BS, 50% expense factor',
        'full_doc':     'W-2 / Tax Return income',
    }
    return labels.get(program, '')


def _build_dti_display(data):
    program = data.get('program', 'dscr')
    if program == 'dscr':
        return 'N/A - DSCR'
    dti = data.get('dti', '')
    if dti:
        return dti
    return 'TBD - Pending Full Liability Review'


def _build_lo_display(data):
    lo = data.get('lo_name', '')
    broker = data.get('broker_name', '')
    nmls   = data.get('lo_nmls', '')
    parts  = [lo]
    if broker:
        parts.append(broker)
    if nmls:
        parts.append(f'NMLS# {nmls}')
    return ' - '.join(p for p in parts if p)


def _fmt_currency(val):
    """Format a number as $X,XXX,XXX. Pass-through if already formatted or non-numeric."""
    if not val:
        return ''
    s = str(val).replace('$', '').replace(',', '').strip()
    try:
        num = float(s)
        if num == int(num):
            return f'${int(num):,}'
        return f'${num:,.2f}'
    except (ValueError, TypeError):
        return str(val)


def _fmt_rate(rate_str):
    """Ensure rate has % suffix."""
    if not rate_str:
        return ''
    s = str(rate_str).replace('%', '').strip()
    try:
        return f'{float(s):.3f}%'
    except Exception:
        return rate_str

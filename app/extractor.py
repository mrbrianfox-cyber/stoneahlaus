"""
extractor.py — Document data extraction for AHL Underwriting Engine
Supports: MISMO 3.x XML (POINT, Encompass), 1003 URLA PDF (text-based)
"""
import re
import os
import xml.etree.ElementTree as ET

# ─────────────────────────────────────────────────────────────────────────────
# MISMO XML EXTRACTOR
# ─────────────────────────────────────────────────────────────────────────────

def _tag(el):
    return el.tag.split('}')[-1] if '}' in el.tag else el.tag

def _find_text(root, *tags):
    """Return first matching element text for any of the given tag names."""
    for el in root.iter():
        if _tag(el) in tags and el.text and el.text.strip():
            return el.text.strip()
    return ''

def _find_all_text(root, tag):
    """Return list of all text values for elements with given tag."""
    return [el.text.strip() for el in root.iter()
            if _tag(el) == tag and el.text and el.text.strip()]

def extract_from_mismo_xml(xml_path):
    """Extract loan data from a MISMO 3.x XML file (POINT, Encompass, etc.)."""
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
    except Exception as e:
        return {'_error': f'XML parse error: {e}'}

    data = {}

    # ── Borrower ──────────────────────────────────────────────────────────────
    first_names = _find_all_text(root, 'FirstName')
    last_names  = _find_all_text(root, 'LastName')
    data['borrower_first'] = first_names[0].upper() if first_names else ''
    data['borrower_last']  = last_names[0].upper()  if last_names  else ''
    data['coborrower_first'] = first_names[1].upper() if len(first_names) > 1 else 'N/A'
    data['coborrower_last']  = last_names[1].upper()  if len(last_names) > 1  else ''

    # ── Subject Property ──────────────────────────────────────────────────────
    # Find the subject property (SubjectPropertyIndicator=true or last address block)
    subj_addr = ''; subj_city = ''; subj_state = ''; subj_zip = ''; subj_county = ''
    for el in root.iter():
        if _tag(el) == 'SubjectIndicator' and el.text and el.text.strip().lower() == 'true':
            parent = el  # walk up isn't easy in ElementTree; use sibling search
            break
    # Simpler: find CountyName (only on subject property in MISMO)
    subj_county = _find_text(root, 'CountyName')
    # Find address lines — the subject property address is typically the one with CountyName nearby
    # We'll collect all address blocks and pick the one with a county
    addr_els = list(root.iter())
    for i, el in enumerate(addr_els):
        if _tag(el) == 'CountyName' and el.text:
            # Look backward for AddressLineText, CityName, StateCode, PostalCode
            nearby = addr_els[max(0,i-15):i+5]
            for e in nearby:
                t = _tag(e)
                if t == 'AddressLineText' and e.text: subj_addr  = e.text.strip()
                if t == 'CityName'       and e.text: subj_city  = e.text.strip()
                if t == 'StateCode'      and e.text: subj_state = e.text.strip()
                if t == 'PostalCode'     and e.text: subj_zip   = e.text.strip()
            break

    data['property_address'] = f"{subj_addr}, {subj_city}, {subj_state}  {subj_zip}".strip(', ')
    data['property_county']  = subj_county.title() if subj_county else ''

    # ── Property details ──────────────────────────────────────────────────────
    usage = _find_text(root, 'PropertyUsageType')
    usage_map = {
        'Investment': 'Non-Owner Occupied / Investment',
        'PrimaryResidence': 'Owner Occupied / Primary',
        'SecondHome': 'Second Home',
    }
    data['occupancy']     = usage_map.get(usage, usage)
    data['property_type'] = 'Single Family Residence (1-Unit)'  # default; refine below
    units_raw = _find_text(root, 'FinancedUnitCount')
    data['units'] = units_raw if units_raw else '1'
    if units_raw and units_raw != '1':
        data['property_type'] = f'{units_raw}-Unit Residential'

    # ── Loan amounts ──────────────────────────────────────────────────────────
    loan_amt = _find_text(root, 'BaseLoanAmount', 'RequestedLoanAmount', 'LoanAmount')
    data['loan_amount'] = _fmt_money(loan_amt)

    sales_price = _find_text(root, 'SalesContractAmount')
    appraised   = _find_text(root, 'PropertyValuationAmount', 'AppraisedValueAmount')
    data['sales_price']     = _fmt_money(sales_price) if sales_price else 'N/A'
    data['appraised_value'] = _fmt_money(appraised)   if appraised   else 'TBD'
    data['estimated_value'] = data['appraised_value']

    # LTV calculation
    if loan_amt and (sales_price or appraised):
        denom = float(sales_price or appraised)
        if denom > 0:
            ltv = float(loan_amt) / denom * 100
            data['ltv']  = f'{ltv:.2f}%'
            data['cltv'] = f'{ltv:.2f}%'

    # ── Loan terms ────────────────────────────────────────────────────────────
    data['loan_purpose']  = _find_text(root, 'LoanPurposeType')   # Purchase | Refinance | etc.
    data['note_rate']     = _find_text(root, 'NoteRatePercent')
    data['amort_type']    = _find_text(root, 'AmortizationType')  # Fixed | ARM
    data['io_yn']         = 'Yes - Interest Only' if _find_text(root,'InterestOnlyIndicator','').lower()=='true' else 'No'
    data['lien_position'] = '1st' if 'First' in _find_text(root,'LienPriorityType','') else '2nd'
    data['term_months']   = _find_text(root, 'LoanMaturityPeriodCount') or '360'
    data['mortgage_type'] = _find_text(root, 'MortgageType')  # Conventional etc.

    # Purpose mapping
    purpose_map = {
        'Purchase':          'Purchase',
        'Refinance':         'Cash-Out Refinance',
        'NoCashOutRefinance':'Rate/Term Refinance',
        'CashOutRefinance':  'Cash-Out Refinance',
    }
    data['purpose_display'] = purpose_map.get(data['loan_purpose'], data['loan_purpose'])

    # ── LO info (from Section 9 of MISMO) ────────────────────────────────────
    # Look for LoanOriginatorOrganizationName or similar
    data['broker_name']  = _find_text(root, 'LoanOriginatorOrganizationName', 'OriginatorName')
    data['broker_nmls']  = _find_text(root, 'LoanOriginatorOrganizationNMLSRIdentifier',
                                           'OriginatorOrganizationNMLSRIdentifier')
    data['lo_name']      = _find_text(root, 'LoanOriginatorName', 'LoanOriginatorFullName')
    data['lo_nmls']      = _find_text(root, 'LoanOriginatorNMLSRIdentifier')
    data['lo_email']     = _find_text(root, 'LoanOriginatorEmail')
    data['lo_phone']     = _find_text(root, 'LoanOriginatorPhone', 'LoanOriginatorTelephoneNumber')

    data['_source'] = 'MISMO XML'
    return data


# ─────────────────────────────────────────────────────────────────────────────
# 1003 PDF TEXT EXTRACTOR (fallback)
# ─────────────────────────────────────────────────────────────────────────────

def extract_from_1003_pdf(pdf_path):
    """Extract loan data from a text-based 1003 URLA PDF using pdfplumber."""
    try:
        import pdfplumber
    except ImportError:
        return {'_error': 'pdfplumber not installed'}

    data = {}
    try:
        with pdfplumber.open(pdf_path) as pdf:
            full_text = '\n'.join(p.extract_text() or '' for p in pdf.pages)
    except Exception as e:
        return {'_error': f'PDF read error: {e}'}

    # ── Borrower name ─────────────────────────────────────────────────────────
    m = re.search(r'Borrower Name[:\s]+([A-Z][a-zA-Z]+)[,\s]+([A-Z][a-zA-Z]+)', full_text)
    if m:
        data['borrower_last']  = m.group(1).upper()
        data['borrower_first'] = m.group(2).upper()

    # ── Property address ──────────────────────────────────────────────────────
    m = re.search(r'Subject Property Address[:\s]+(.+?)(?:\n|City)', full_text, re.IGNORECASE)
    if m:
        data['property_address'] = m.group(1).strip()

    # ── Loan amount ───────────────────────────────────────────────────────────
    m = re.search(r'Loan Amount[:\s]+\$?([\d,]+)', full_text, re.IGNORECASE)
    if m:
        data['loan_amount'] = m.group(1).replace(',', '')

    # ── FICO / credit scores ──────────────────────────────────────────────────
    # Try to find credit scores in the document
    scores = re.findall(r'\b([678]\d{2})\b', full_text)
    if scores:
        data['_fico_candidates'] = list(set(scores))

    # ── Section 9 LO info ────────────────────────────────────────────────────
    sec9 = re.search(r'Section 9.*?Loan Originator(.*?)(?:Section 10|$)', full_text, re.DOTALL | re.IGNORECASE)
    if sec9:
        sec_text = sec9.group(1)
        m = re.search(r'Organization Name[:\s]+(.+?)(?:\n|NMLS)', sec_text, re.IGNORECASE)
        if m: data['broker_name'] = m.group(1).strip()
        m = re.search(r'Organization.*?NMLS.*?([0-9]{5,10})', sec_text, re.IGNORECASE)
        if m: data['broker_nmls'] = m.group(1)
        m = re.search(r'Loan Originator Name[:\s]+(.+?)(?:\n|NMLS)', sec_text, re.IGNORECASE)
        if m: data['lo_name'] = m.group(1).strip()
        m = re.search(r'Individual.*?NMLS.*?([0-9]{5,10})', sec_text, re.IGNORECASE)
        if m: data['lo_nmls'] = m.group(1)
        m = re.search(r'Email[:\s]+(\S+@\S+)', sec_text, re.IGNORECASE)
        if m: data['lo_email'] = m.group(1)
        m = re.search(r'Phone[:\s]+([\d\s\-\(\)]+)', sec_text, re.IGNORECASE)
        if m: data['lo_phone'] = m.group(1).strip()

    data['_source'] = '1003 PDF'
    return data


# ─────────────────────────────────────────────────────────────────────────────
# CREDIT REPORT PDF EXTRACTOR
# ─────────────────────────────────────────────────────────────────────────────

def extract_from_credit_report(pdf_path):
    """Extract FICO scores from a tri-merge credit report PDF."""
    try:
        import pdfplumber
        with pdfplumber.open(pdf_path) as pdf:
            full_text = '\n'.join(p.extract_text() or '' for p in pdf.pages[:5])
    except Exception:
        return {}

    scores = {}
    # Common patterns in tri-merge reports
    for bureau in ['Equifax','Experian','TransUnion']:
        abbr = bureau[:2].upper()
        patterns = [
            rf'{bureau}[^\d]{{0,30}}(\d{{3}})',
            rf'{abbr}[:\s]+(\d{{3}})',
        ]
        for pat in patterns:
            m = re.search(pat, full_text, re.IGNORECASE)
            if m:
                score = int(m.group(1))
                if 300 <= score <= 850:
                    scores[abbr] = str(score)
                    break

    # Fallback: find all 3-digit numbers in 300-850 range near score keywords
    if len(scores) < 3:
        score_section = re.search(r'(Score|FICO|Credit).{0,500}', full_text, re.IGNORECASE | re.DOTALL)
        if score_section:
            candidates = re.findall(r'\b([678]\d{2})\b', score_section.group(0))
            unique = list(dict.fromkeys(candidates))[:3]
            bureaus = ['EQ', 'TU', 'EX']
            for i, s in enumerate(unique):
                if bureaus[i] not in scores:
                    scores[bureaus[i]] = s

    return scores


# ─────────────────────────────────────────────────────────────────────────────
# MASTER EXTRACTION FUNCTION
# ─────────────────────────────────────────────────────────────────────────────

def extract_all(file_paths):
    """
    Given a list of uploaded file paths, extract loan data by trying each extractor.
    Returns a merged data dict.
    """
    data = _default_data()
    credit_scores = {}

    for path in file_paths:
        fname = os.path.basename(path).lower()
        ext   = os.path.splitext(fname)[1]

        if ext in ('.xml',):
            xml_data = extract_from_mismo_xml(path)
            if '_error' not in xml_data:
                data.update({k: v for k, v in xml_data.items() if v and v != 'N/A'})

        elif ext == '.pdf':
            if any(kw in fname for kw in ['1003', 'urla', 'application', 'loan_app']):
                pdf_data = extract_from_1003_pdf(path)
                data.update({k: v for k, v in pdf_data.items() if v and k not in data})
            elif any(kw in fname for kw in ['credit', 'tri', 'report', 'merge']):
                credit_scores.update(extract_from_credit_report(path))
            else:
                # Try both
                pdf_data = extract_from_1003_pdf(path)
                data.update({k: v for k, v in pdf_data.items() if v and k not in data})
                credit_scores.update(extract_from_credit_report(path))

    # Merge credit scores
    if credit_scores:
        eq = credit_scores.get('EQ', '')
        tu = credit_scores.get('TU', '')
        ex = credit_scores.get('EX', '')
        scores = [s for s in [eq, tu, ex] if s]
        mid = _middle_score(scores) if len(scores) == 3 else (scores[0] if scores else '')
        if eq or tu or ex:
            data['fico_display'] = (
                f"EQ: {eq or 'N/A'}  |  TU: {tu or 'N/A'}  |  EX: {ex or 'N/A'}  |  "
                f"Qualifying Score: {mid or 'TBD'}"
            )
            data['fico_eq'] = eq
            data['fico_tu'] = tu
            data['fico_ex'] = ex
            data['fico_qualifying'] = mid

    return data


def _default_data():
    return {
        'borrower_first': '', 'borrower_last': '',
        'coborrower_first': 'N/A', 'coborrower_last': '',
        'fico_display': '', 'fico_eq': '', 'fico_tu': '', 'fico_ex': '',
        'fico_qualifying': '',
        'broker_name': '', 'broker_nmls': '',
        'lo_name': '', 'lo_nmls': '', 'lo_phone': '', 'lo_email': '',
        'property_address': '', 'property_county': '',
        'occupancy': 'Non-Owner Occupied / Investment',
        'property_type': 'Single Family Residence (1-Unit)',
        'units': '1',
        'estimated_value': 'TBD', 'appraised_value': 'TBD',
        'sales_price': 'N/A',
        'loan_amount': '', 'ltv': '', 'cltv': '',
        'loan_purpose': 'Purchase', 'purpose_display': 'Purchase',
        'note_rate': '', 'qualifying_rate': '',
        'amort_type': '30-Year Fixed',
        'io_yn': 'No', 'lien_position': '1st',
        'term_months': '360',
        'program': 'dscr',
        'doc_type': 'DSCR',
        'ppp_term': '3-Year PPP',
        'impounds': 'TBD at Closing',
        'cash_out': 'N/A',
        'dscr_ratio': '',
        'income': '', 'dti': 'N/A - DSCR',
        'reserves': '', 'reserves_months': '6',
        'payment': '',
        'ae_name': 'AHL Funding AE',
        'underwriter': 'AHL Funding Underwriting',
        'account_mgr': 'AHL Funding Account Management',
        'account_mgr_phone': '(949) 415-5000',
        'account_mgr_email': 'ops@ahlfunding.com',
        'approval_date': '',
        'loan_number': 'TBD - Assign at Submission',
        'lock_expiration': 'TBD',
        'ctc_date': 'TBD',
        'sus_date': 'N/A',
        'vesting_type': 'individual',
        'entity_name': '',
    }


def _fmt_money(val):
    """Strip decimals from a money string like '588000.00' → '588,000'."""
    try:
        return f"{int(float(str(val).replace(',',''))):,}"
    except Exception:
        return str(val)


def _middle_score(scores):
    """Return the middle of three credit scores."""
    try:
        nums = sorted([int(s) for s in scores])
        return str(nums[1])
    except Exception:
        return ''

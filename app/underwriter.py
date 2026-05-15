"""
underwriter.py — AHL Funding Non-QM Underwriting Engine
Generates PTD / PTC / PTF conditions for Fusion DSCR and Bank Statement programs.
"""
import html
from datetime import date, timedelta

def esc(text):
    return html.escape(str(text), quote=False)

# ─────────────────────────────────────────────────────────────────────────────
# MAIN ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────

def underwrite(data):
    """
    Given a populated data dict (from form + extractor), return:
      { 'ptd': [...], 'ptc': [...], 'ptf': [...], 'summary': {...} }
    Each condition is a dict: { code, name, description, owner, is_open }
    """
    program  = data.get('program', 'dscr')
    purpose  = data.get('loan_purpose', 'Purchase')
    occupancy = data.get('occupancy', '')
    is_purchase   = 'purchase' in purpose.lower()
    is_cashout    = 'cash' in purpose.lower()
    is_rateterm   = 'rate' in purpose.lower() or ('refinance' in purpose.lower() and not is_cashout)
    is_investment = 'investment' in occupancy.lower() or 'non-owner' in occupancy.lower()
    is_llc        = data.get('vesting_type', 'individual').lower() in ('llc', 'entity', 'corporation', 'trust')

    ptd, ptc, ptf = [], [], []

    # ── ASSETS ────────────────────────────────────────────────────────────────
    _add_asset_conditions(ptd, data, is_purchase, is_cashout, is_rateterm, is_llc)

    # ── CREDIT ────────────────────────────────────────────────────────────────
    _add_credit_conditions(ptd, data, program, is_purchase, is_cashout, is_investment)

    # ── INCOME / PROGRAM ──────────────────────────────────────────────────────
    if program == 'dscr':
        _add_dscr_conditions(ptd, data, is_investment)
    elif program in ('bank_stmt_12', 'bank_stmt_24'):
        _add_bank_stmt_conditions(ptd, data, program, is_llc)
    elif program == 'full_doc':
        _add_full_doc_conditions(ptd, data)

    # ── PROPERTY ──────────────────────────────────────────────────────────────
    _add_property_conditions(ptd, ptc, data, is_purchase, is_cashout, is_investment)

    # ── LEGAL / VESTING ───────────────────────────────────────────────────────
    _add_legal_conditions(ptd, data, is_llc, is_purchase, is_cashout)

    # ── UNDERWRITER TASKS ─────────────────────────────────────────────────────
    _add_uw_tasks(ptd, data, program, is_purchase, is_cashout)

    # ── PTC conditions ────────────────────────────────────────────────────────
    _add_ptc_conditions(ptc, data, is_purchase, is_cashout, is_llc, is_investment)

    # ── PTF conditions ────────────────────────────────────────────────────────
    _add_ptf_conditions(ptf, data, is_purchase)

    # ── Approval dates ────────────────────────────────────────────────────────
    today = date.today()
    data.setdefault('approval_date', today.strftime('%m/%d/%Y'))
    data.setdefault('approval_expire', (today + timedelta(days=90)).strftime('%m/%d/%Y'))

    return {'ptd': ptd, 'ptc': ptc, 'ptf': ptf}


# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def cond(code, name, description, owner='LP', is_open=False):
    return {'code': code, 'name': name, 'description': description,
            'owner': owner, 'is_open': is_open}


# ─────────────────────────────────────────────────────────────────────────────
# ASSET CONDITIONS
# ─────────────────────────────────────────────────────────────────────────────

def _add_asset_conditions(ptd, data, is_purchase, is_cashout, is_rateterm, is_llc):
    loan_amt  = _parse_money(data.get('loan_amount', '0'))
    reserves  = data.get('reserves', '')
    res_mo    = data.get('reserves_months', '6')
    cash_out  = _parse_money(data.get('cash_out', '0'))
    res_amt   = _parse_money(reserves) if reserves else 0

    if is_purchase:
        down_pct   = 1 - (_parse_money(data.get('ltv','').rstrip('%')) / 100) if data.get('ltv') else 0.20
        down_amt   = int(loan_amt / (1 - down_pct) * down_pct) if down_pct else 0
        close_cost = int(loan_amt * 0.025)
        total_need = down_amt + close_cost + res_amt
        ptd.append(cond('1.00', 'Assets - Cash to Close / Reserves',
            f'Provide most recent 2 months bank account statements to document estimated '
            f'${down_amt:,} down payment + approx ${close_cost:,} closing costs '
            f'+ ${res_amt:,} in verified {res_mo}-month reserves '
            f'(${total_need:,} total). '
            f'Broker to specify accounts and amounts designated for each component.',
            owner='LP'))
        ptd.append(cond('1.001', 'Assets - Source of Funds to Close (Informational)',
            'All closing funds deposited to escrow must come only from verified accounts listed '
            'in the asset section. Any large deposits or transfers must be sourced and explained. '
            'Gift funds are NOT permitted for investment property purchases.',
            owner='LP'))
    elif is_cashout:
        if cash_out > 0 and res_amt > 0 and cash_out >= res_amt:
            ptd.append(cond('1.00', 'Assets - Reserves (Satisfied by Cash-Out)',
                f'INFORMATIONAL — No proof of reserves required. Per AHL Funding guidelines, '
                f'on cash-out refinance transactions cash-out proceeds may satisfy the reserve '
                f'requirement. Estimated cash-out to borrower: ${cash_out:,}. '
                f'Reserve requirement: ${res_amt:,} ({res_mo} months PITIA). '
                f'Cash-out exceeds reserves required — no reserve documentation needed.',
                owner='LP'))
        else:
            ptd.append(cond('1.00', 'Assets - Reserves',
                f'Provide most recent 2 months bank statements to document '
                f'${res_amt:,} in {res_mo}-month PITIA reserves. '
                f'NOTE: Exclude any wire transfers identified as loan proceeds — '
                f'broker to confirm eligible reserve balance from operating deposits only.',
                owner='LP'))
    else:
        # Rate/term
        ptd.append(cond('1.00', 'Assets - Reserves',
            f'Provide most recent 2 months bank statements to document '
            f'${res_amt:,} in {res_mo}-month PITIA reserves.',
            owner='LP'))


# ─────────────────────────────────────────────────────────────────────────────
# CREDIT CONDITIONS
# ─────────────────────────────────────────────────────────────────────────────

def _add_credit_conditions(ptd, data, program, is_purchase, is_cashout, is_investment):
    ptd.append(cond('2.00', 'Credit - Tri-Merge Credit Report',
        'Provide tri-merge credit report (Equifax, TransUnion, Experian). '
        'Report must be dated within 120 days of anticipated closing. '
        'Qualifying score = middle of three bureau scores (or lower of two if only two available).',
        owner='LP'))

    ptd.append(cond('2.02', 'Credit - Mortgage History / Payment History',
        'Verify 12-month mortgage history. '
        'AHL Fusion program requires 0x30 mortgage lates in the most recent 12 months. '
        'If rental history only: provide 12-month cancelled checks or VOR from management company.',
        owner='LP'))

    fico = data.get('fico_qualifying', '')
    if fico:
        try:
            fico_int = int(fico)
            if fico_int < 660:
                ptd.append(cond('2.03', 'Credit - FICO Score Review  [OPEN]',
                    f'Qualifying FICO {fico_int} is below AHL Fusion minimum. '
                    f'Minimum qualifying score for Non-QM programs is 660. '
                    f'Please verify scores and program eligibility.',
                    owner='LP', is_open=True))
        except ValueError:
            pass

    ptd.append(cond('2.17', 'Credit - Inquiries LOE',
        'Provide Letter of Explanation (LOE) for any credit inquiries in the past 90 days. '
        'If new debt was opened, provide statement and monthly payment must be included in liability review.',
        owner='LP'))

    ptd.append(cond('2.18', 'Credit - Public Records / Derogatory Items',
        'If credit report reflects any judgments, liens, collections, or public records: '
        'provide LOE from borrower and evidence of payoff/payment plan where applicable. '
        'Unpaid judgments and open tax liens must be paid prior to or at closing.',
        owner='LP'))


# ─────────────────────────────────────────────────────────────────────────────
# DSCR CONDITIONS
# ─────────────────────────────────────────────────────────────────────────────

def _add_dscr_conditions(ptd, data, is_investment):
    dscr_raw = data.get('dscr_ratio', '').strip()
    dscr_val = None
    try:
        clean = dscr_raw.replace('>=','').replace('>','').replace('N/A','').strip()
        if clean:
            dscr_val = float(clean.split()[0])
    except Exception:
        pass

    if not dscr_val:
        ptd.append(cond('3.00', 'Income - DSCR Calculation  [OPEN]',
            'DSCR not yet calculated — appraisal with market rent analysis required. '
            'DSCR = Monthly Market Rent ÷ PITIA (Principal + Interest + Taxes + Insurance + HOA). '
            'AHL Fusion DSCR minimum: 0.75 (program-specific). '
            'If DSCR < 1.00: note as NO RATIO transaction — verify eligibility at selected LTV.',
            owner='LP', is_open=True))
    elif dscr_val < 0.75:
        ptd.append(cond('3.00', f'Income - DSCR Below Minimum  [OPEN — DSCR: {dscr_raw}]',
            f'Calculated DSCR of {dscr_raw} falls below AHL Fusion minimum of 0.75. '
            f'Loan may not be eligible at current LTV/rate. '
            f'Broker to review pricing or provide updated rent/PITIA analysis.',
            owner='LP', is_open=True))
    else:
        ptd.append(cond('3.00', f'Income - DSCR Verification  [DSCR: {dscr_raw}]',
            f'DSCR reflected as {dscr_raw}. '
            f'UW to verify market rent from appraisal schedule (Form 1007 or comparable rent schedule). '
            f'PITIA = Principal + Interest + Taxes + Insurance + HOA. '
            f'Confirm DSCR meets program minimum at submitted LTV.',
            owner='LP'))

    ptd.append(cond('3.01', 'Income - Lease Agreement / Rental Income',
        'If subject property is currently leased: provide executed lease agreement. '
        'If vacant / new rental: market rent from appraisal (1007 or equivalent) is sufficient. '
        'Do NOT use current lease rent if below market — appraiser market rent controls.',
        owner='LP'))

    if is_investment:
        ptd.append(cond('3.02', 'Income - REO Schedule / Rental Income Review',
            'Per 1003 REO Schedule: UW to review all investment properties, confirm mortgage payment '
            'amounts against statements in file, and verify rental income. '
            'If 1003 REO is incomplete, broker must provide updated schedule accounting for all properties.',
            owner='LP'))


# ─────────────────────────────────────────────────────────────────────────────
# BANK STATEMENT CONDITIONS
# ─────────────────────────────────────────────────────────────────────────────

def _add_bank_stmt_conditions(ptd, data, program, is_llc):
    mo_label  = '12-Month' if program == 'bank_stmt_12' else '24-Month'
    stmt_type = 'Business' if is_llc else 'Personal'
    exp_factor = '35%' if is_llc else '50%'
    income = data.get('income', '')

    ptd.append(cond('3.00', f'Income - {mo_label} {stmt_type} Bank Statements',
        f'Provide {mo_label.lower()} {stmt_type.lower()} bank statements (all pages). '
        f'Income calculated using {exp_factor} expense factor: '
        f'Gross Deposits ÷ {len(mo_label.split("-")[0])} months × (1 - {exp_factor}) = Net Qualifying Income. '
        f'Exclude: NSF fees, loan proceeds, inter-account transfers, and one-time non-recurring deposits. '
        + (f'Calculated income: ${_parse_money(income):,}/mo. ' if income else '') +
        'UW to verify deposit consistency and confirm income is reasonable.',
        owner='LP'))

    ptd.append(cond('3.01', f'Income - {stmt_type} Bank Statement Continuity',
        f'All {mo_label.lower()} statements must be for the same account(s). '
        f'If multiple accounts are used, provide statements for all accounts and provide LOE '
        f'explaining business purpose and relationship between accounts. '
        f'Statements must be from a financial institution (no Cash App, Venmo, or payment platforms).',
        owner='LP'))

    if is_llc:
        ptd.append(cond('3.02', 'Income - Business P&L Statement (Informational)',
            'CPA-prepared or borrower-prepared Profit & Loss statement for the most recent 12 months '
            'may be required by UW for verification of expense factor and business income analysis. '
            'UW to determine if P&L is required based on deposit pattern review.',
            owner='LP'))

    ptd.append(cond('3.03', 'Income - DTI Liability Review',
        'Complete full liability review: include all debts on credit report plus any additional '
        'obligations (business debt, cosigned loans, etc.). '
        'AHL Fusion program DTI maximum varies by FICO and LTV — confirm within program guidelines.',
        owner='LP'))


# ─────────────────────────────────────────────────────────────────────────────
# FULL DOC CONDITIONS
# ─────────────────────────────────────────────────────────────────────────────

def _add_full_doc_conditions(ptd, data):
    ptd.append(cond('3.00', 'Income - Full Documentation',
        'Provide: (1) Most recent 2 years W-2s + 30 days pay stubs (W-2 employee), OR '
        '(2) Most recent 2 years personal + business tax returns with all schedules (self-employed). '
        'Income must be stable and continuing. '
        'Self-employed: use 2-year average; declining income requires lower year to be used.',
        owner='LP'))
    ptd.append(cond('3.01', 'Income - Employment Verification',
        'Verbal VOE required within 10 business days of closing. '
        'Provide most recent pay stub(s) within 30 days. '
        'Self-employed: CPA letter or business license confirming 2+ years in same business.',
        owner='LP'))


# ─────────────────────────────────────────────────────────────────────────────
# PROPERTY CONDITIONS
# ─────────────────────────────────────────────────────────────────────────────

def _add_property_conditions(ptd, ptc, data, is_purchase, is_cashout, is_investment):
    prop_addr = data.get('property_address', 'subject property')
    program   = data.get('program', 'dscr')
    is_dscr   = program == 'dscr'

    ptd.append(cond('5.00', 'Property - Appraisal',
        f'Full URAR appraisal required for {prop_addr}. '
        f'Appraiser must be on AHL Funding approved panel or AMC. '
        + ('Form 1007 (rent schedule) required for DSCR — market rent must support DSCR. ' if is_dscr else '') +
        'Appraisal must be effective within 120 days of note date. '
        'Report must reflect Appraiser License in active, non-probationary status.',
        owner='LP'))

    ptd.append(cond('5.01', 'Property - Appraisal Review',
        'UW to order appraisal review product per AHL Fusion guidelines: '
        'desk review, field review, or CDA equivalent. '
        'Appraisal condition rating: C4 or better required (C5/C6 not eligible). '
        'Quality rating: Q1-Q4 acceptable.',
        owner='UW'))

    if is_purchase:
        ptd.append(cond('5.10', 'Property - Purchase Contract (RPA)',
            f'Provide fully executed Residential Purchase Agreement (RPA) reflecting '
            f'Purchase Price, Loan Amount, Buyer Name, and Seller Name. '
            f'All addenda and counters must be included. '
            f'Contract must not have expired (confirm extended if original date has passed).',
            owner='LP'))

    if is_cashout:
        ptd.append(cond('5.11', 'Property - Cash-Out Seasoning',
            f'Subject property must be owned for minimum 6 months prior to application date. '
            f'UW to verify acquisition date via title/prelim and confirm seasoning requirement met. '
            f'If property acquired within past 12 months: LTV may be limited to lesser of '
            f'current appraised value or acquisition price.',
            owner='UW'))

    ptd.append(cond('5.20', 'Property - Title / Preliminary Report',
        f'Provide current Preliminary Title Report (within 30 days). '
        f'UW to review for: open liens, judgments, easements, encumbrances, vesting issues. '
        f'All liens not being paid at closing must be identified and disclosed. '
        f'Title company must be acceptable to AHL Funding.',
        owner='LP'))

    ptd.append(cond('5.21', 'Property - Homeowners Insurance (HOI)',
        f'Provide evidence of homeowners insurance with AHL Funding DBA American Home Loans, '
        f'ISAOA/ATIMA listed as mortgagee. '
        f'Coverage must be at minimum: replacement cost or loan amount, whichever is greater. '
        f'Policy must be effective at closing and extend 12 months from closing date.',
        owner='LP'))

    if is_investment:
        ptd.append(cond('5.22', 'Property - Investment Property Insurance',
            'If property is currently rented or intended for rental: provide landlord/dwelling '
            'fire policy (not homeowners). Loss of rents coverage recommended. '
            'Policy must reflect AHL Funding DBA American Home Loans, ISAOA/ATIMA as mortgagee.',
            owner='LP'))

    # PTC property conditions
    ptc.append(cond('C5.00', 'Property - Final Value Confirmation',
        'UW to confirm appraised value supports LTV at closing. '
        'If value changes materially between PTD and closing, re-underwrite required.',
        owner='UW'))

    ptc.append(cond('C5.01', 'Property - Title Insurance',
        f'Provide ALTA Lender\'s Policy of Title Insurance in the amount of the loan '
        f'(${data.get("loan_amount","TBD")}), naming AHL Funding DBA American Home Loans as Lender. '
        f'Standard ALTA endorsements required.',
        owner='LP'))


# ─────────────────────────────────────────────────────────────────────────────
# LEGAL / VESTING CONDITIONS
# ─────────────────────────────────────────────────────────────────────────────

def _add_legal_conditions(ptd, data, is_llc, is_purchase, is_cashout):
    entity = data.get('entity_name', 'the entity')
    lo_name = data.get('lo_name', 'loan originator')

    ptd.append(cond('4.00', 'Legal - Broker 1003 / Loan Application',
        f'Provide completed, signed, and dated Uniform Residential Loan Application (Form 1003 URLA). '
        f'Application must be signed by borrower(s) and loan originator ({lo_name}). '
        f'All sections must be complete — verify no blanks on REO schedule, liabilities, or declarations.',
        owner='LP'))

    ptd.append(cond('4.01', 'Legal - Government Monitoring / HMDA',
        'Confirm HMDA data fields completed on 1003 (ethnicity, race, sex — voluntary). '
        'ECOA adverse action notice requirements: confirm timeline compliance.',
        owner='LP'))

    if is_llc:
        ptd.append(cond('4.05', 'Legal - LLC / Entity Vesting Documentation',
            f'Loan is vested in {entity}. Provide: '
            f'(1) Articles of Organization / Incorporation (filed with Secretary of State), '
            f'(2) Operating Agreement (all pages including member schedule / Exhibit B), '
            f'(3) EIN Confirmation Letter (IRS Form SS-4), '
            f'(4) Certificate of Good Standing from Secretary of State (dated within 90 days), '
            f'(5) LLC Resolution authorizing the loan and signing authority, '
            f'(6) Personal Guaranty signed by all managing members.',
            owner='LP'))

        ptd.append(cond('4.06', 'Legal - Business Purpose Affidavit',
            f'Provide signed Business Purpose Affidavit confirming loan proceeds are for '
            f'business / investment purposes (not consumer/personal). '
            f'AHL Funding requirement for all LLC-vested loans.',
            owner='LP'))

    if is_purchase:
        ptd.append(cond('4.10', 'Legal - Escrow / Closing Instructions',
            f'AHL Funding to provide Closing Instructions to escrow. '
            f'Wire instructions: AHL Funding DBA American Home Loans, '
            f'4 Park Plaza Suite 730, Irvine CA 92614. '
            f'Disbursement only per signed Closing Instructions — no modifications accepted.',
            owner='LP'))

    if is_cashout:
        ptd.append(cond('4.11', 'Legal - Payoff Demand / Beneficiary Statement',
            'Provide current payoff demand / beneficiary statement for all liens being paid off. '
            'Payoff demand must be valid through anticipated closing date. '
            'Per diem charges must be confirmed with escrow.',
            owner='LP'))

    ptd.append(cond('4.20', 'Legal - Identification',
        'Provide copy of government-issued photo ID for all borrowers. '
        'Name on ID must match loan application and vesting. '
        'If name variation exists: provide LOE and legal documentation (marriage certificate, etc.).',
        owner='LP'))


# ─────────────────────────────────────────────────────────────────────────────
# UNDERWRITER TASKS
# ─────────────────────────────────────────────────────────────────────────────

def _add_uw_tasks(ptd, data, program, is_purchase, is_cashout):
    ptd.append(cond('2.00', 'Credit - Document Expiration Dates',
        'UW to track all document expiration dates: '
        'Credit report valid 120 days from closing; '
        'appraisal valid 120 days (12 months if updated); '
        'payoff demands must be valid through closing; '
        'leases must be current/active at closing.',
        owner='UW'))

    ptd.append(cond('L2.333', 'Credit - NON-QM Data Form',
        'UW to complete and retain Non-QM Data Form for loan file.',
        owner='UW'))

    ptd.append(cond('L5.333', 'Property - FEMA / Flood Zone Check',
        'UW to verify subject property is not in a FEMA Special Flood Hazard Area (SFHA). '
        'If in flood zone: flood insurance required with AHL Funding as mortgagee.',
        owner='UW'))

    ptd.append(cond('L5.334', 'Property - Disaster Check',
        'UW to verify no active disaster declarations (FEMA or state) at subject property location. '
        'Confirm no active disaster impact at time of funding.',
        owner='UW'))


# ─────────────────────────────────────────────────────────────────────────────
# PTC CONDITIONS
# ─────────────────────────────────────────────────────────────────────────────

def _add_ptc_conditions(ptc, data, is_purchase, is_cashout, is_llc, is_investment):
    loan_amt = data.get('loan_amount', 'TBD')

    ptc.append(cond('C1.00', 'Assets - Final Verification of Funds to Close',
        f'Confirm all funds required for closing are in verified accounts. '
        f'No new large deposits without sourcing. '
        f'Provide updated statements if more than 30 days old at time of closing.',
        owner='LP'))

    ptc.append(cond('C2.00', 'Credit - Updated Credit / Liability Check',
        'Run refreshed credit report if original is > 90 days old at closing. '
        'Verify no new derogatory items, new debt, or significant score changes. '
        'Any new liabilities must be included in final DTI calculation.',
        owner='UW'))

    ptc.append(cond('C4.00', 'Legal - Final 1003 / Closing Disclosure',
        'Provide final signed 1003 reflecting all loan terms as closed. '
        'Initial and final Closing Disclosure (CD) must be in file. '
        '3-business-day waiting period must be satisfied for Closing Disclosure.',
        owner='LP'))

    if is_purchase:
        ptc.append(cond('C4.01', 'Legal - Purchase Price Confirmation',
            'Confirm final purchase price on Closing Disclosure matches approved purchase price. '
            'Any concessions, credits, or price changes must be reviewed by UW prior to closing.',
            owner='LP'))

    if is_cashout:
        ptc.append(cond('C4.02', 'Legal - Payoff Confirmation',
            'Confirm all payoffs are reflected on Closing Disclosure. '
            'Net cash-out to borrower must not exceed approved amount without UW re-approval.',
            owner='LP'))

    if is_llc:
        ptc.append(cond('C4.05', 'Legal - Entity Authorization Confirmation',
            'Confirm all entity documents are current at closing. '
            'Certificate of Good Standing must be dated within 90 days of closing. '
            'LLC Resolution must be signed by authorized managing member.',
            owner='LP'))

    if is_investment:
        ptc.append(cond('C5.10', 'Property - Lease Confirmation',
            'If property is leased at closing: confirm lease is fully executed and effective. '
            'If property is vacant at closing: confirm vacancy status and rental marketing plan.',
            owner='LP'))


# ─────────────────────────────────────────────────────────────────────────────
# PTF CONDITIONS
# ─────────────────────────────────────────────────────────────────────────────

def _add_ptf_conditions(ptf, data, is_purchase):
    ptf.append(cond('F1.00', 'Funding - Wiring / Disbursement Instructions',
        'Funder to confirm wire instructions and disbursement authorization. '
        'All disbursements per Closing Instructions only. '
        'Confirm receipt of executed Note, Deed of Trust, and all closing documents.',
        owner='FND'))

    ptf.append(cond('F2.00', 'Funding - Final Document Review',
        'Funder to review executed Note, Deed of Trust, and TIL for accuracy. '
        'Confirm loan terms on executed documents match approved terms. '
        'Any discrepancy must be corrected prior to funding.',
        owner='FND'))

    ptf.append(cond('F3.00', 'Funding - Document Expiration Confirmation',
        'Funder to confirm no documents have expired between PTD clearance and funding date. '
        'Verify credit report, appraisal, payoff demands, insurance, and entity docs (if applicable) '
        'are all valid through funding date.',
        owner='FND'))

    ptf.append(cond('F4.00', 'Funding - FEMA / Disaster Check (Expanded)',
        'Funder to complete expanded disaster area check via FraudGuard or equivalent at funding.',
        owner='FND'))

    ptf.append(cond('F5.00', 'Funding - Hazard Insurance Premium Verification',
        'Confirm hazard insurance premium is paid current and policy is in force at time of funding. '
        'If impounded: confirm first premium amount and collect at closing.',
        owner='FND'))


# ─────────────────────────────────────────────────────────────────────────────
# UTILITY
# ─────────────────────────────────────────────────────────────────────────────

def _parse_money(val):
    try:
        return float(str(val).replace(',', '').replace('$', '').replace('%', '').strip())
    except Exception:
        return 0

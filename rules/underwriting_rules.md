# AHL Underwriting Engine — Business Rules

These are hard business rules that the underwriting engine must always enforce.

---

## LTV LIMITS ARE MATRIX-DRIVEN — NEVER HARD-CODE A SINGLE NUMBER

- LTV caps come from the Fusion Matrices PDFs in `guides/`
- LTV varies by ALL of these factors simultaneously:
  - Program (DSCR, Equity Edge, Bank Statement, Full Doc — each has its own grid)
  - FICO tier (720+ / 700+ / 680+ / 660+)
  - Loan amount tier ($200k-$1M / $1M-$1.5M / $1.5M-$2M / $2M-$2.5M / etc.)
  - Loan purpose (Purchase / Rate-Term Refi / Cash-Out Refi)
  - Occupancy (Primary Residence / Second Home / Investment)
  - Property type (SFR, Condo, Non-Warrantable Condo, Rural, Miami Condo, etc.)
  - DSCR ratio (>=1.00 vs <1.00 — below 1.0 reduces LTV further)
- Before generating any approval, look up the EXACT max LTV from the appropriate matrix grid using all the factors above
- If calculated LTV exceeds the matrix limit, ADJUST the loan amount down
- See `rules/ltv_matrix_lookup.md` for the complete lookup table

**Example — DSCR Investment Cash-Out:**
- FICO 770 → 720+ tier
- $300k loan → $200k-$1M tier
- Cash-Out Refi, Investment, SFR
- Matrix says: 75% max LTV
- $370k appraised x 75% = $277,500 max loan (not $300k)

---

## Approval Letter Defaults

**Account Manager (every approval):**
- Name: Elaine Valdez
- Phone: (951) 440-1599
- Email: elaine.valdez@ahlfunding.com
- Do NOT use generic "AHL Funding Account Management" / (949) 415-5000

**AE (Account Executive):**
- Source: AHL Submission Form — each file has an assigned AE
- Do NOT default to generic — read from the submission form

**Underwriter:** Always "TBD" on conditional approvals

**Impounds:** Default to "Included" unless submission specifically says "Excluded"

**DSCR Ratio:** Default to 1.0 when no appraisal/Form 1007 is available

**Broker Info:**
- Company Name: Section 9 of 1003 → `Loan Originator Organization Name`
- NMLS: Section 9 of 1003 → `NMLSR ID` (displayed separately, not as company name)
- LO Name, Phone, Email: Section 9 of 1003
- NEVER use POINT.xml for broker info (always shows "AHL Funding")

---

## Always Show These Fields

**Cash-Out Proceeds:** Cash-out refinance approvals must display the estimated cash amount to borrower

**Reserve Dollar Amount:** Even when cash-out proceeds exceed the reserve requirement, still show the dollar amount. Format: "$X,XXX (6 months PITIA) — Cash-out proceeds exceed reserve requirement"

---

## Condition Generation Rules

**Check folder contents BEFORE generating conditions.** If a required document is present in the submission folder, that condition must be marked CLEARED, not OPEN.

Asking a broker for something already provided destroys credibility and wastes everyone's time.

**When document images aren't readable:** Check for alternative evidence (closing disclosures, title commitment references, tax records showing ownership date)

---

## Minimum DSCR Requirements by Program

| Program | Min DSCR |
|---------|----------|
| Fusion DSCR (1-4 units) | 0.75x |
| Fusion DSCR 5-9 Units | 1.15x |
| Fusion Equity Edge DSCR | 1.00x |

---

## AHL Corporate Info (for template/legal text only)

- Company: AHL Funding d/b/a American Home Loans
- Corporate Phone: (949) 415-5000
- Corporate Email: ops@ahlfunding.com
- Disbursement Address: 4 Park Plaza Suite 730, Irvine CA 92614

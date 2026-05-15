# Condition Engine Rules

The condition engine generates three categories of conditions:
- **PTD** (Prior to Document) — conditions broker must satisfy before docs are drawn
- **PTC** (Prior to Closing) — conditions that must be met before loan closes
- **PTF** (Prior to Funding) — conditions verified by funder before disbursement

## Condition Numbering

| Code Range | Category |
|------------|----------|
| 1.xx | Assets (down payment, closing costs, reserves) |
| 2.xx | Credit (tri-merge, FICO, mortgage history, inquiries) |
| 3.xx | Income/Program (DSCR, bank statements, full doc) |
| 4.xx | Legal/Vesting (1003, LLC docs, business purpose, ID) |
| 5.xx | Property (appraisal, title, insurance, flood) |
| C*.xx | PTC conditions |
| F*.xx | PTF conditions |
| L*.xx | Underwriter tasks |

## Owner Codes

| Code | Role | Responsibility |
|------|------|---------------|
| LP | Loan Party (Broker) | Provide documents and satisfy conditions |
| UW | Underwriter | Review and clear conditions |
| FND | Funder | Final verification before disbursement |

## Auto-Clear Logic

Before setting any condition to OPEN, the engine must check if the relevant document type exists in the submission folder:

| Condition | Document to Check For |
|-----------|-----------------------|
| 5.20 Title/Prelim | Title Commitment PDF |
| 5.21 HOI/Insurance | EOI or evidence of insurance PDF |
| 4.20 Photo ID | Driver's license or government ID PDF |
| 2.00 Credit Report | Tri-merge credit report |
| 3.10 DSCR Lease | Lease agreement |
| 4.00 1003/URLA | 1003 application PDF or XML |

If found → mark CLEARED or note "In File — [pending review action]"
If not found → mark OPEN

## Program-Specific Conditions

### DSCR Program
- DSCR calculation condition (market rent / PITIA)
- Lease verification (existing lease or Form 1007 market rent)
- Form 1007 from appraisal required
- Min DSCR 0.75 (flags "NO RATIO" if < 1.00)

### Bank Statement Programs
- 12-month: Business bank statements, 35% expense factor (LLC)
- 24-month: Personal bank statements, 50% expense factor
- Same account continuity required
- No payment platforms (Cash App, Venmo, Zelle)

### LLC/Entity Vesting
Additional conditions required:
- Articles of Organization
- Operating Agreement
- EIN Letter
- Certificate of Good Standing
- LLC Resolution to Borrow
- Personal Guaranty
- Business Purpose Affidavit

## Document Expiration Tracking

| Document | Expiration |
|----------|-----------|
| Credit Report | 120 days |
| Appraisal | 120 days |
| Title Commitment | 90 days (typical) |

## Reference

Full conditions master list: `conditions/AHL Funding Non-QM Conditions.xlsx`

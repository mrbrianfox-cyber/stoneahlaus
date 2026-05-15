# AHL Funding — Fusion Matrix Lookup Table

**Source PDFs (in guides/):**
- Fusion Matrices 3.20.2026.pdf
- Fusion DSCR 5-9 Unit Residential Matrix 09.22.2025.pdf
- Fusion Equity Edge Matrices 03.20.2026.pdf

---

## STEP 1: ROUTE TO THE CORRECT MATRIX

```
Is this a 2nd mortgage (standalone second)?
  → YES → Use EQUITY EDGE matrix (Section 4 below)
  → NO  → continue

Is this a 5-9 unit residential property?
  → YES → Use FUSION DSCR 5-9 UNITS matrix (Section 3 below)
  → NO  → continue

Is this an Investment property using DSCR income?
  → YES → Use FUSION DSCR INVESTMENT matrix (Section 2 below)
  → NO  → Use FUSION MAIN matrix (Section 1 below)
```

**Fusion Main** covers: Full Doc, Bank Statement (12/24 mo), P&L Only, 1099 Only, Asset Depletion — for Primary, Second Home, and Investment (non-DSCR)
**Fusion DSCR Investment** covers: Investment properties underwritten with DSCR ratio
**Fusion DSCR 5-9 Units** covers: 5-9 unit residential investment properties
**Equity Edge** covers: All standalone 2nd mortgages (including Equity Edge DSCR for investment 2nds)

---

## SECTION 1: FUSION MAIN MATRIX

**Programs:** Full Doc, Bank Statement, P&L Only, 1099, Asset Depletion
**Min FICO:** 660 | **Min Loan:** $200,000 | **Max Loan:** $4,000,000
**Min Reserves:** 3 months (cash-out proceeds may count)
**Derogatory Seasoning:** 24 months (FC, SS, DIL, MOD, BK)
**Mortgage History:** 0x90x12

### 1A. Primary Residence — Full Doc & Alt Doc (Bank Stmt, P&L, 1099)

**$200,000 – $1,500,000**
| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| 720+ | 90% | 85% | 80% |
| 700+ | 90% | 85% | 80% |
| 680+ | 85% | 80% | 80% |
| 660+ | 80% | 80% | 80% |

**$1,500,001 – $2,000,000**
| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| 720+ | 90% | 80% | 80% |
| 700+ | 90% | 80% | 80% |
| 680+ | 85% | 80% | 80% |
| 660+ | 80% | 80% | 80% |

**$2,000,001 – $2,250,000**
| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| ALL  | 80% | 80% | 80% |

**$2,250,001 – $2,500,000**
| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| 720+ | 80% | 80% | 75% |
| 700+ | 80% | 80% | 75% |
| 680+ | 80% | 80% | 65% |
| 660+ | 80% | 80% | 65% |

**$2,500,001 – $3,000,000**
| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| 720+ | 80% | 80% | 70% |
| 700+ | 75% | 75% | 65% |
| 680+ | 75% | 75% | 65% |
| 660+ | 75% | 75% | N/A |

**$3,000,001 – $3,500,000**
| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| 720+ | 70% | 70% | 55% |
| 700+ | 70% | 65% | 55% |

**$3,500,001 – $4,000,000**
| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| 720+ | 70% | 65% | 50% |

### 1B. Second Home & Investment (Non-DSCR) — Full Doc & Alt Doc

**$200,000 – $1,500,000**
| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| 720+ | 85% | 80% | 80% |
| 700+ | 85% | 80% | 80% |
| 680+ | 85% | 80% | 80% |
| 660+ | 80% | 80% | 80% |

**$1,500,001 – $2,000,000**
| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| 720+ | 85% | 80% | 80% |
| 700+ | 85% | 80% | 80% |
| 680+ | 85% | 80% | 80% |
| 660+ | 80% | 80% | 80% |

**$2,000,001 – $2,250,000**
| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| ALL  | 80% | 80% | 80% |

**$2,250,001 – $2,500,000**
| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| 720+ | 80% | 80% | 70% |
| 700+ | 80% | 80% | 65% |
| 680+ | 80% | 80% | 65% |
| 660+ | 80% | 80% | N/A |

**$2,500,001 – $3,000,000**
| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| 720+ | 75% | 75% | 65% |
| 700+ | 75% | 75% | 65% |
| 680+ | 75% | 75% | 65% |
| 660+ | 75% | 75% | N/A |

**$3,000,001+:** Same as Primary Residence grid above.

### 1C. Fusion Main — Property Type LTV Caps

These caps override the grid above if LOWER:

| Property Type | Max Purchase | Max Cash-Out |
|---------------|-------------|-------------|
| SFR, PUD, Townhome | 90% | 80% |
| 2-4 Units | 85% | 80% |
| Warrantable Condo | 85% | 80% |
| Non-Warrantable Condo | 85% | 75% |
| Condotel | 85% | 75% |
| Rural (<=15 acres) | 80% | 70% |
| Miami Condo (Primary/2nd) | 80% purchase | 70% R/T or C/O |
| Miami Condo (Investment) | 75% purchase | 70% R/T or C/O |

### 1D. Fusion Main — Special Rules

- **DTI-based LTV reduction:** 90% LTV requires DTI <=45%; 85% requires <=50%; 80% requires <=55%
- **Asset Depletion:** Max 85% LTV
- **1099 Only:** Max 80% LTV
- **P&L Only:** Allowed (see guidelines)
- **Non-Permanent Resident:** Max 80% LTV, no cash-out
- **Foreign National:** Max 80% LTV, no cash-out
- **First Time Home Buyer:** Allowed (no IO programs)
- **Declining Market:** Reduce max LTV by 5%
- **Interest-Only:** Available (IO 30yr 10/20, IO 40yr 10/30)
- **Prepayment Penalty:** Investment properties only, 5% fixed (1-5 year options)
- **Max Cash-Out at <=65% LTV:** Unlimited
- **Max Cash-Out at 65-70% CLTV:** $1,500,000
- **Max Cash-Out at >70% LTV:** $1,000,000
- **Seller Concessions:** Up to 6%
- **Subordinate Financing:** Max CLTV = grid max LTV (institutional seconds only)

---

## SECTION 2: FUSION DSCR — INVESTMENT PROPERTIES

**Occupancy:** Investment only
**Min FICO:** 660 | **Min Loan:** $200,000 | **Max Loan:** $4,000,000
**Min Reserves:** 3 months
**Min DSCR:** 0.75x (standard >=1.0x)
**Derogatory Seasoning:** 48 months (FC, SS, DIL, MOD, BK)
**Mortgage History:** 0x60x24
**Housing History:** REQUIRED for DSCR
**Subordinate Financing:** NOT allowed
**IO:** Max 80% LTV, min FICO 680

**DSCR Calculation:** Gross Rents / PITIA (amortizing) or Gross Rents / ITIA (IO)
**Lease/Rent:** Lesser of Form 1007 market rent or existing lease. Higher lease allowed with 3 months receipt if >120% of 1007.

### 2A. DSCR >= 1.00

**$200,000 – $1,000,000**
| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| 720+ | 80% | 80% | 75% |
| 700+ | 80% | 80% | 75% |
| 680+ | 80% | 75% | 75% |
| 660+ | 75% | 75% | 75% |

**$1,000,001 – $1,500,000**
| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| 720+ | 80% | 80% | 75% |
| 700+ | 80% | 80% | 75% |
| 680+ | 80% | 80% | 75% |
| 660+ | 75% | 75% | 70% |

**$1,500,001 – $2,000,000**
| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| 720+ | 75% | 75% | 70% |
| 700+ | 75% | 75% | 70% |
| 680+ | 70% | 70% | 65% |
| 660+ | 70% | 70% | 65% |

**$2,000,001 – $2,500,000**
| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| 720+ | 70% | 70% | 65% |
| 700+ | 70% | 70% | 65% |
| 680+ | 70% | 70% | 65% |
| 660+ | 70% | 70% | 65% |

**$2,500,001 – $3,000,000**
| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| 720+ | 70% | 70% | 65% |
| 700+ | 70% | 70% | 65% |
| 680+ | 65% | 65% | 60% |

**$3,000,001 – $3,500,000**
| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| 720+ | 70% | 70% | 55% |
| 700+ | 70% | 70% | 55% |

**$3,500,001 – $4,000,000**
| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| 720+ | 60% | 60% | N/A |

### 2B. DSCR < 1.00 (Min 0.75x)

**$200,000 – $1,000,000**
| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| 720+ | 75% | 70% | 70% |
| 700+ | 75% | 70% | 70% |
| 680+ | 70% | 65% | N/A |
| 660+ | 65% | N/A | N/A |

**$1,000,001 – $1,500,000**
| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| 720+ | 75% | 70% | 70% |
| 700+ | 75% | 70% | 70% |
| 680+ | 70% | 65% | N/A |
| 660+ | 65% | N/A | N/A |

**$1,500,001 – $2,000,000**
| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| 720+ | 70% | 65% | 65% |
| 700+ | 70% | 65% | 65% |
| 680+ | 65% | 60% | N/A |
| 660+ | N/A | N/A | N/A |

**$2,000,001 – $2,500,000**
| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| 720+ | 60% | N/A | N/A |
| 700+ | 60% | N/A | N/A |
| 680+ | 60% | N/A | N/A |

**$2,500,001 – $3,000,000**
| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| 720+ | 60% | N/A | N/A |
| 700+ | 60% | N/A | N/A |
| 680+ | 60% | N/A | N/A |

**$3,000,001+:** N/A for DSCR < 1.00

### 2C. DSCR — Property Type LTV Caps

| Property Type | Max Purchase | Max Cash-Out |
|---------------|-------------|-------------|
| SFR, PUD, Townhome | 80% | 75% |
| 2-4 Units | 80% | 75% |
| Warrantable Condo | 80% | 75% |
| Non-Warrantable Condo | 80% | 75% |
| Condotel | 80% | 75% |
| Rural (<=15 acres) | 70% | 65% |
| Miami Condo | 75% purchase | 70% R/T or C/O |

### 2D. DSCR — Special Rules

- **Max Cash-Out at <=65% LTV:** Unlimited
- **Max Cash-Out at >65% LTV:** $1,000,000
- **Max Cash-Out Loan Size:** $3,500,000
- **Non-Permanent Resident:** Max 75% LTV, no cash-out
- **Foreign National:** Max 75% LTV, no cash-out
- **First Time Investor:** Allowed (12-month investment ownership history NOT required). First-time HOME buyers NOT allowed.
- **Declining Market:** Reduce max LTV by 5%
- **Short Term Rentals:** 12-month Airbnb/VRBO history + 12 months bank statements showing deposits
- **Seller Concessions:** Up to 6%
- **Prepayment Penalty:** 3-year standard, 5% fixed (1-5 year options). Investment business purpose only. Max 80% LTV.

---

## SECTION 3: FUSION DSCR 5-9 UNIT RESIDENTIAL

**Occupancy:** Business Purpose Investment only
**Min FICO:** 680 | **Min Loan:** $350,000 | **Max Loan:** $2,500,000
**Max Cash-Out:** $500,000
**Min DSCR:** 1.15x
**Reserves:** 6 months PITIA
**Derogatory Seasoning:** 84 months (FC, SS, DIL, BK)
**Mortgage History:** 0x30x24
**First-Time Investors:** NOT allowed
**Subordinate Financing:** NOT allowed
**Rural:** INELIGIBLE
**Max Acreage:** 2 acres
**Short-Term Rentals:** NOT eligible

### 3A. LTV Grid — All Loan Amounts <= $2,500,000

| FICO | Purchase | Rate/Term | Cash-Out |
|------|----------|-----------|----------|
| 720+ | 75% | 75% | 70% |
| 700+ | 75% | 75% | 70% |
| 680+ | 70% | 70% | 65% |

### 3B. Special Rules

- **Interest-Only:** Reduce max LTV by 5% from grid
- **Products:** 30Y Fixed, 30Y Fixed IO (10yr IO / 20yr Am / 30yr Term)
- **Vacant Units:** Max 2 vacant. Use 75% of market rents for vacant units in DSCR calc.
- **Leased Units:** Use lower of market rent or lease
- **Unleased Units:** Use 75% of market rents
- **Reduce qualifying rents by management fee on appraisal**
- **Assets:** Sourced or seasoned 60 days
- **Seller Concessions:** Up to 3%
- **Appraisal:** Full appraisal (FHLMC 71A, FNMA 1050) + Commercial BPO required
- **Prepayment:** Stepdown structure (5yr: 5/4/3/2/1% or 3yr: 3/2/1% or 2yr: 2/1% or 1yr: 1%)

---

## SECTION 4: EQUITY EDGE — 2ND MORTGAGES

### 4A. Equity Edge Main (Standalone Second)

**Min FICO:** 660 | **Min Loan:** $200,000 | **Max Loan:** $1,000,000
**Max Cash-Out:** $1,000,000 | **Max DTI:** 50%
**Reserves:** None required
**Derogatory Seasoning:** 48 months | **Mortgage History:** 0x30x12
**Cash-Out Seasoning:** 6 months ownership required
**Products:** 10Y, 15Y, 20Y, 25Y, 30Y Fixed
**Ineligible States:** NY (primary & 2nd home), HI lava zones 1 & 2

**CLTV Grid — Loan <= $500,000**
| FICO | Primary | Second Home | Investment |
|------|---------|-------------|-----------|
| 700+ | 90% | 85% | 80% |
| 680+ | 85% | 80% | 80% |
| 660+ | 80% | 70% | 70% |

**CLTV Grid — Loan <= $750,000**
| FICO | Primary | Second Home | Investment |
|------|---------|-------------|-----------|
| 720+ | 90% | 80% | 70% |
| 700+ | 80% | 80% | 65% |
| 680+ | 75% | 65% | 60% |

**CLTV Grid — Loan <= $1,000,000**
| FICO | Primary | Second Home | Investment |
|------|---------|-------------|-----------|
| 720+ | 65% | N/A | N/A |
| 700+ | 60% | N/A | N/A |

**Income Types:**
- Full Doc: 1 or 2 yr W-2s/tax returns
- Bank Statement: 12 months personal or business
- P&L Only: 5% CLTV reduction, max 80% CLTV, max $750k (primary/2nd), max $500k (investment)

**Property Types:**
- Eligible: SFR, PUD, Townhome, 2-4 Units, Warrantable Condo, Non-Warrantable Condo
- Non-Warrantable Condo: Max 75% CLTV
- Rural: Max 70% CLTV (720+ FICO), 60% (700+ FICO), primary only, $500k max, <=10 acres, SFR/PUD only
- Ineligible: Condotels, Commercial, Leasehold, Land Trusts, Modular, Log Homes

**Interest-Only:** Max 70% CLTV, 700+ FICO, primary only, 1st lien must be fully amortizing

**High Loan Amount Overlay (>$750k):** Primary only, SFR/PUD only, max 43% DTI, Full Doc or Bank Stmt only, fully amortizing only

**State Rules:** TN max 180-month term. TX cash-out primary limited to 80% CLTV.

### 4B. Equity Edge Elite (Standalone Second — Premium)

**Min FICO:** 680 | **Min Loan:** $200,000 | **Max Loan:** $500,000
**Max DTI:** 50% | **Reserves:** None required
**Derogatory Seasoning:** 84 months | **Mortgage History:** 0x30x24
**Cash-Out Seasoning:** 6 months
**Income:** Full Doc only (1 or 2 yr W-2s/tax returns)
**IO:** NOT allowed

**CLTV Grid — Loan <= $500,000**
| FICO | Primary R/T | Primary C/O | Second Home R/T | Second Home C/O |
|------|-------------|-------------|-----------------|-----------------|
| 740+ | 90% | 90% | 75% | 75% |
| 720+ | 90% | 90% | 75% | 75% |
| 700+ | 85% | 85% | 70% | 70% |
| 680+ | 80% | 80% | 65% | 65% |

**Property Types:**
- Eligible: SFR, PUD, Townhome, 2-4 Units, Warrantable Condo
- Ineligible: Non-Warrantable Condo, Rural, Condotel, all others from main list

### 4C. Equity Edge DSCR (Investment 2nd Mortgage)

**Min FICO:** 680 | **Min Loan:** $200,000 | **Max Loan:** $500,000
**Min DSCR:** 1.00x | **Reserves:** None required
**Derogatory Seasoning:** 48 months | **Mortgage History:** 0x30x12
**Ownership Seasoning:** 6 months
**IO:** NOT allowed | **Short-Term Rentals:** NOT allowed

**CLTV Grid — Loan <= $500,000**
| FICO | Rate/Term | Cash-Out |
|------|-----------|----------|
| 720+ | 80% | 80% |
| 700+ | 75% | 75% |
| 680+ | 65% | 65% |

**Property Types:**
- Eligible: SFR, PUD, Townhome, 2-4 Units (2-4 units: 5% CLTV reduction)
- Ineligible: ALL condos, Rural, Condotel, all others

**Lease Required:** Lease in place required for all properties. Max 1 vacant unit on 2+ unit properties.

---

## SECTION 5: HOW TO USE THIS TABLE

**To find the max LTV for any loan:**

1. **Route to correct program** (Step 1 flowchart above)
2. **Find the FICO tier:** Use qualifying FICO (middle of 3, lower of 2)
   - Fusion DSCR: highest representative score from ALL borrowers
   - Equity Edge: mid score of primary wage earner
   - 5-9 Units: lower mid score of all borrowers/guarantors
3. **Find the loan amount tier** in the correct grid
4. **Find the purpose column** (Purchase / R-T / Cash-Out)
5. **Check property type caps** — if the property type cap is LOWER than the grid, use the property type cap
6. **Check special adjustments:**
   - Declining market? → reduce by 5%
   - Interest-only (DSCR)? → max 80%, min 680 FICO
   - Interest-only (5-9 units)? → reduce by 5%
   - Non-warrantable condo? → check specific cap
   - Rural? → check specific cap
   - Foreign national / non-permanent? → check specific cap
   - DSCR < 1.00? → use the DSCR < 1.00 grid instead
7. **Final max LTV = the LOWEST of:** grid value, property type cap, and any applicable adjustment

**If calculated LTV exceeds max → ADJUST loan amount down:**
`max_loan_amount = appraised_value x max_LTV` (round down to nearest $1,000)

Then recalculate: payment, cash-out proceeds, reserves, LTV display.

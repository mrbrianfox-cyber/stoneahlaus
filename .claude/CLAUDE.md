# CLAUDE.md — AHL Funding Non-QM Underwriting Engine

## Project Overview

AHL Funding Non-QM Underwriting Engine — a Python Flask web application that automates loan underwriting and approval document generation for Non-QM (non-qualified mortgage) loans. Users upload borrower documents (PDF, XML, DOCX), the app extracts loan data, generates PTD/PTC/PTF conditions, and produces DOCX + PDF approval letters.

## Repository Structure

```
ahl-underwriting-engine/
├── app/                          # Flask web application
│   ├── app.py                    # Flask routes: /login, /upload, /underwrite, /conditions, /download
│   ├── server.py                 # Alternative pure-Python HTTP server (no Flask dependency)
│   ├── extractor.py              # Parses MISMO 3.x XML and 1003 URLA PDF forms
│   ├── underwriter.py            # Condition engine: generates PTD/PTC/PTF conditions
│   ├── approval_generator.py     # Populates DOCX template, generates PDF via reportlab
│   ├── requirements.txt          # Python dependencies
│   ├── .env.example              # Environment variable template
│   ├── Procfile                  # Render.com process definition
│   ├── render.yaml               # Render.com IaC deployment config
│   ├── DEPLOY.md                 # Deployment instructions
│   ├── START HERE.command        # macOS launcher script
│   ├── templates/                # Flask HTML templates (login.html, index.html)
│   ├── static/                   # CSS (style.css) + JS (app.js)
│   └── template_assets/          # DOCX approval templates (required for generation)
│       ├── AHL_Approval_Template_Fixed.docx
│       └── Underwriting Conditional Approval Template.docx
├── guides/                       # Official AHL guideline & matrix PDFs
│   ├── fusion_main/              # Fusion main program guidelines + LTV matrix
│   ├── fusion_dscr_5_9_units/    # DSCR 5-9 unit program guidelines + matrix
│   ├── fusion_equity_edge/       # Equity Edge (2nd mortgage) guidelines + matrix
│   ├── Appraisal Exclusion List.docx
│   ├── Business Purpose Licensing Matrix.xlsx
│   ├── Underwriting Eligibility Requirements (Fillable) 10.01.2025.pdf
│   ├── Sub Form 12-08-25.pdf     # AHL Submission Form
│   ├── RATE EXCEPTION FORM.pdf
│   └── AHL_AE_Submission_Guide.docx
├── conditions/                   # Condition set master data
│   └── AHL Funding Non-QM Conditions.xlsx
├── rules/                        # Machine-readable engine rules (THE BRAIN)
│   ├── ltv_matrix_lookup.md      # Complete LTV lookup table — ALL programs, ALL tiers
│   ├── underwriting_rules.md     # Business rules, defaults, contacts
│   └── condition_engine_rules.md # Condition numbering, auto-clear logic, program rules
└── .claude/
    └── CLAUDE.md                 # This file
```

## Development Commands

```bash
# Navigate to app directory
cd app/

# Setup
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env

# Run (Flask dev server on port 5000)
python app.py

# Run (alternative pure-Python server on port 5050)
python server.py
```

No test, lint, or build tools configured. No npm/node frontend tooling — the frontend is vanilla HTML/CSS/JS.

## Architecture

**Three-layer monolith with a 3-step wizard UI:**

1. **Upload & Extract** — User uploads documents → `extractor.py:extract_all()` parses them into a loan data dict
2. **Review & Underwrite** — User edits extracted data → `underwriter.py:underwrite()` generates condition sets
3. **Generate & Download** — `approval_generator.py:generate_approval()` populates a DOCX template and renders a PDF

### Core Modules

| Module | Role |
|--------|------|
| `app/app.py` | Flask routes: `/login`, `/upload`, `/underwrite`, `/conditions`, `/download` |
| `app/server.py` | Alternative pure-Python HTTP server (no Flask dependency) |
| `app/extractor.py` | Parses MISMO 3.x XML and 1003 URLA PDF forms; extracts borrower/property/loan data |
| `app/underwriter.py` | Condition engine: generates PTD, PTC, PTF conditions based on program type, occupancy, FICO, LTV, etc. |
| `app/approval_generator.py` | Unzips DOCX template as XML, performs placeholder replacement, injects condition paragraphs, re-packs DOCX, generates PDF via reportlab |

### Key Data Flow

- `extract_all()` returns a flat dict with ~50 keys (borrower info, property, loan terms, FICO scores, etc.). See `_default_data()` in `extractor.py` for the full schema.
- `underwrite()` accepts that dict and returns `{ 'ptd': [...], 'ptc': [...], 'ptf': [...] }` where each condition is `{ code, name, description, owner, is_open }`.
- `generate_approval()` takes loan data + conditions, populates `template_assets/AHL_Approval_Template_Fixed.docx` via XML manipulation, and outputs DOCX + PDF.

### Supported Programs

| Program Key | Display Name |
|-------------|-------------|
| `dscr` | Fusion Series / DSCR Investor |
| `bank_stmt_12` | Fusion Series / 12-Mo Business Bank Statements |
| `bank_stmt_24` | Fusion Series / 24-Mo Personal Bank Statements |
| `full_doc` | Fusion Series / Full Documentation |

### Document Format Support

- **Input**: PDF (1003 URLA), XML (MISMO 3.x from POINT/Encompass), DOCX, XLSX, TXT
- **Output**: DOCX (from template) + PDF (via reportlab)

## Critical Business Rules

**READ `rules/` BEFORE MODIFYING THE ENGINE.** These rules are authoritative.

1. **LTV is MATRIX-DRIVEN** — never hard-code a single LTV cap number. The max LTV varies by program, FICO tier, loan amount tier, purpose, occupancy, and property type. See `rules/ltv_matrix_lookup.md`.
2. **Conditions must auto-clear** — check submission folder for existing documents before leaving conditions OPEN. See `rules/condition_engine_rules.md`.
3. **Approval letter defaults** — Elaine Valdez is the account manager (not generic AHL ops). Underwriter is always "TBD". Impounds default to "Included". See `rules/underwriting_rules.md`.

## Known Issues (from Funk approval review, April 2026)

1. LTV validation not implemented — engine doesn't check matrix limits
2. Broker field shows NMLS instead of company name
3. Account Manager uses generic AHL info instead of Elaine Valdez
4. AE name not populated from submission form
5. Conditions left OPEN for documents already in the folder
6. Cash-out amount and reserve dollar amount not displayed
7. DSCR ratio not defaulted to 1.0 when no appraisal present

These are documented in detail in `rules/underwriting_rules.md` and should be the first fixes a developer makes.

## Domain Glossary

| Term | Definition |
|------|-----------|
| PTD | Prior to Document — conditions broker must satisfy before docs are drawn |
| PTC | Prior to Closing — conditions that must be met before loan closes |
| PTF | Prior to Funding — conditions verified by funder before disbursement |
| LP | Loan Party (broker) — condition owner |
| UW | Underwriter — condition owner |
| FND | Funder — condition owner |
| DSCR | Debt Service Coverage Ratio (Monthly Market Rent / PITIA) |
| MISMO | Mortgage Industry Standards Maintenance Organization (XML format) |
| PITIA | Principal + Interest + Taxes + Insurance + HOA |
| Non-QM | Non-Qualified Mortgage |
| LTV | Loan-to-Value ratio |
| CLTV | Combined Loan-to-Value (includes subordinate liens) |
| 1003/URLA | Uniform Residential Loan Application |
| Form 1007 | Single Family Comparable Rent Schedule (from appraisal) |
| HOI | Homeowners Insurance |
| EOI | Evidence of Insurability |

## Deployment

Currently configured for Render.com. See `app/DEPLOY.md` for full instructions.

```
gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --timeout 120
```

Environment variables required:
- `SECRET_KEY` — Flask session encryption
- `UW_PASSWORD` — Login password for underwriting engine
- `PORT` — Optional override (default 5000)

# AHL Non-QM Underwriting Engine — Deployment Guide

## Local Development

```bash
cd ahl_underwriting_app
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # edit password / secret key
python app.py                     # runs on http://localhost:5000
```

---

## Deploy to Render.com (Free / Starter tier)

### Step 1 — Push to GitHub
```bash
git init
git add .
git commit -m "Initial commit — AHL Underwriting Engine"
# Create a new PRIVATE repo on GitHub, then:
git remote add origin https://github.com/YOUR_USER/ahl-underwriting.git
git push -u origin main
```

### Step 2 — Create Web Service on Render
1. Go to https://dashboard.render.com → **New → Web Service**
2. Connect your GitHub repo
3. Render will detect `render.yaml` automatically, or use these settings:
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --timeout 120`

### Step 3 — Set Environment Variables
In **Environment** tab, add:
| Key | Value |
|-----|-------|
| `UW_PASSWORD` | Your chosen login password |
| `SECRET_KEY` | A long random string (e.g. from `python -c "import secrets; print(secrets.token_hex(32))"`) |

### Step 4 — Deploy
Click **Deploy**. In ~2 minutes your app will be live at:
`https://ahl-underwriting-engine.onrender.com`

---

## Important Notes

- **Template file**: `template_assets/AHL_Approval_Template_Fixed.docx` must be committed to the repo. It is used to generate every approval document.
- **Uploads/Outputs**: These folders are ephemeral on Render's free tier. Generated approvals are available for download immediately after generation. The `render.yaml` includes a 1 GB persistent disk if you upgrade to a paid plan.
- **Password**: Change `UW_PASSWORD` in the Render dashboard. Do not commit the real password to GitHub.
- **HTTPS**: Render provides HTTPS automatically.

---

## File Structure

```
ahl_underwriting_app/
├── app.py                    # Flask application
├── extractor.py              # Document data extractor
├── underwriter.py            # Underwriting engine
├── approval_generator.py     # Approval document generator
├── requirements.txt
├── Procfile
├── render.yaml
├── .env.example
├── .gitignore
├── templates/
│   ├── login.html
│   └── index.html
├── static/
│   ├── style.css
│   └── app.js
├── template_assets/
│   └── AHL_Approval_Template_Fixed.docx   ← REQUIRED
├── uploads/                  # runtime uploads (gitignored)
└── outputs/                  # runtime outputs (gitignored)
```

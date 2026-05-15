"""
AHL Funding Non-QM Underwriting Engine
Flask web application
"""

import os
import uuid
import json
import shutil
from functools import wraps
from flask import (
    Flask, request, jsonify, session, redirect, url_for,
    render_template, send_file, abort
)
from werkzeug.utils import secure_filename

# ── local modules ────────────────────────────────────────────────────────────
from extractor import extract_all
from underwriter import underwrite
from approval_generator import generate_approval

# ── app setup ────────────────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'ahl-dev-secret-change-in-prod')

UPLOAD_ROOT   = os.path.join(os.path.dirname(__file__), 'uploads')
OUTPUT_ROOT   = os.path.join(os.path.dirname(__file__), 'outputs')
UW_PASSWORD   = os.environ.get('UW_PASSWORD', 'AHLfunding2024!')

ALLOWED_EXT   = {'.pdf', '.xml', '.docx', '.xlsx', '.xls', '.txt'}
MAX_MB        = 50
app.config['MAX_CONTENT_LENGTH'] = MAX_MB * 1024 * 1024

os.makedirs(UPLOAD_ROOT, exist_ok=True)
os.makedirs(OUTPUT_ROOT, exist_ok=True)


# ── auth helpers ─────────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('authenticated'):
            return redirect(url_for('login_page'))
        return f(*args, **kwargs)
    return decorated


# ── routes: auth ─────────────────────────────────────────────────────────────
@app.route('/login', methods=['GET'])
def login_page():
    return render_template('login.html')


@app.route('/login', methods=['POST'])
def login():
    data = request.get_json(silent=True) or {}
    password = data.get('password', '')
    if password == UW_PASSWORD:
        session['authenticated'] = True
        return jsonify({'ok': True})
    return jsonify({'ok': False, 'error': 'Invalid password'}), 401


@app.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'ok': True})


# ── routes: main UI ──────────────────────────────────────────────────────────
@app.route('/')
@login_required
def index():
    return render_template('index.html')


# ── routes: upload & extract ─────────────────────────────────────────────────
@app.route('/upload', methods=['POST'])
@login_required
def upload():
    """
    Accept multipart file upload, run extractor, return extracted JSON.
    Creates a unique session folder under UPLOAD_ROOT.
    """
    files = request.files.getlist('files')
    if not files:
        return jsonify({'ok': False, 'error': 'No files received'}), 400

    session_id = str(uuid.uuid4())
    upload_dir = os.path.join(UPLOAD_ROOT, session_id)
    os.makedirs(upload_dir, exist_ok=True)

    saved_paths = []
    for f in files:
        if not f.filename:
            continue
        ext = os.path.splitext(f.filename)[1].lower()
        if ext not in ALLOWED_EXT:
            return jsonify({'ok': False,
                            'error': f'File type {ext} not allowed'}), 400
        filename = secure_filename(f.filename)
        dest = os.path.join(upload_dir, filename)
        f.save(dest)
        saved_paths.append(dest)

    if not saved_paths:
        return jsonify({'ok': False, 'error': 'No valid files saved'}), 400

    try:
        data = extract_all(saved_paths)
    except Exception as e:
        return jsonify({'ok': False, 'error': f'Extraction error: {str(e)}'}), 500

    # persist the upload session id in the user session so /underwrite can find the files
    session['upload_session_id'] = session_id

    return jsonify({'ok': True, 'session_id': session_id, 'data': data})


# ── routes: underwrite & generate ────────────────────────────────────────────
@app.route('/underwrite', methods=['POST'])
@login_required
def run_underwrite():
    """
    Accept reviewed loan data JSON, run underwriting engine,
    generate approval documents, return download links.
    """
    payload = request.get_json(silent=True)
    if not payload:
        return jsonify({'ok': False, 'error': 'No JSON payload'}), 400

    loan_data   = payload.get('data', {})
    session_id  = payload.get('session_id') or session.get('upload_session_id', str(uuid.uuid4()))

    if not loan_data:
        return jsonify({'ok': False, 'error': 'No loan data provided'}), 400

    # run underwriting engine
    try:
        conditions = underwrite(loan_data)
    except Exception as e:
        return jsonify({'ok': False, 'error': f'Underwriting error: {str(e)}'}), 500

    # generate approval documents
    output_dir = os.path.join(OUTPUT_ROOT, session_id)
    os.makedirs(output_dir, exist_ok=True)

    try:
        result = generate_approval(loan_data, conditions, output_dir)
    except Exception as e:
        return jsonify({'ok': False, 'error': f'Document generation error: {str(e)}'}), 500

    # build download URLs
    base = result.get('filename_base', 'Approval')
    docx_name = os.path.basename(result.get('docx', ''))
    pdf_name  = os.path.basename(result.get('pdf', ''))

    return jsonify({
        'ok': True,
        'session_id': session_id,
        'filename_base': base,
        'docx_url': f'/download/{session_id}/{docx_name}' if docx_name else None,
        'pdf_url':  f'/download/{session_id}/{pdf_name}'  if pdf_name  else None,
        'conditions': conditions,
        'summary': _build_summary(loan_data, conditions),
    })


def _build_summary(data, conditions):
    """Build a human-readable summary dict for the UI to display."""
    ptd = conditions.get('ptd', [])
    ptc = conditions.get('ptc', [])
    ptf = conditions.get('ptf', [])
    open_ptd = [c for c in ptd if c.get('is_open')]
    return {
        'borrower': data.get('borrower_name', ''),
        'property': data.get('subject_property_address', ''),
        'loan_amount': data.get('loan_amount', ''),
        'loan_purpose': data.get('loan_purpose', ''),
        'program': data.get('program', ''),
        'ptd_total': len(ptd),
        'ptd_open': len(open_ptd),
        'ptc_total': len(ptc),
        'ptf_total': len(ptf),
    }


# ── routes: download ─────────────────────────────────────────────────────────
@app.route('/download/<session_id>/<filename>')
@login_required
def download(session_id, filename):
    """Serve a generated DOCX or PDF file."""
    # sanitize
    safe_sid  = secure_filename(session_id)
    safe_file = secure_filename(filename)
    file_path = os.path.join(OUTPUT_ROOT, safe_sid, safe_file)

    if not os.path.exists(file_path):
        abort(404)

    mime = ('application/vnd.openxmlformats-officedocument'
            '.wordprocessingml.document'
            if file_path.endswith('.docx') else 'application/pdf')

    return send_file(file_path, mimetype=mime,
                     as_attachment=True, download_name=safe_file)


# ── routes: conditions preview ───────────────────────────────────────────────
@app.route('/conditions', methods=['POST'])
@login_required
def preview_conditions():
    """
    Accept loan data JSON, return conditions WITHOUT generating documents.
    Useful for a quick preview before committing.
    """
    payload = request.get_json(silent=True) or {}
    loan_data = payload.get('data', {})
    if not loan_data:
        return jsonify({'ok': False, 'error': 'No loan data provided'}), 400

    try:
        conditions = underwrite(loan_data)
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 500

    return jsonify({'ok': True, 'conditions': conditions})


# ── entry point ──────────────────────────────────────────────────────────────
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)

"""
Smart College Application Document Verification System
Main Flask Application
"""

import os
import json
import hashlib
import uuid
from functools import wraps
from flask import (
    Flask, render_template, request, redirect, url_for,
    flash, session, jsonify
)
from werkzeug.utils import secure_filename
from config import UPLOAD_FOLDER, SECRET_KEY, MAX_CONTENT_LENGTH, ALLOWED_EXTENSIONS
from verification_engine import verify_application
from ocr_engine import allowed_file
from admission_logic import calculate_course_cutoff, get_eligible_courses, normalize_subject
from marks_extractor import extract_total_mark
from database import init_db, get_db, dict_cursor
from admission_reporting import generate_admission_report, get_categorized_students
from flask import send_from_directory

app = Flask(__name__)
app.secret_key = SECRET_KEY
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

# Ensure upload directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Initialize database on first run
init_db()


# ─── Helpers ─────────────────────────────────────────────

def save_upload(file, subfolder):
    """Save an uploaded file securely and return the file path."""
    if file and file.filename and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        unique_name = f"{uuid.uuid4().hex}_{filename}"
        folder = os.path.join(app.config['UPLOAD_FOLDER'], subfolder)
        os.makedirs(folder, exist_ok=True)
        filepath = os.path.join(folder, unique_name)
        file.save(filepath)
        return filepath
    return None


def login_required(f):
    """Decorator to protect admin routes."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_logged_in' not in session:
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function


# ─── Student Routes ──────────────────────────────────────

@app.route('/')
def index():
    """Landing page."""
    return render_template('index.html')


@app.route('/apply', methods=['GET', 'POST'])
def apply():
    """Student application form."""
    if request.method == 'POST':
        try:
            # Collect form data
            form_data = {
                'full_name': request.form.get('full_name', '').strip(),
                'date_of_birth': request.form.get('date_of_birth', '').strip(),
                'email': request.form.get('email', '').strip(),
                'phone': request.form.get('phone', '').strip(),
                'aadhaar_number': request.form.get('aadhaar_number', '').strip(),
                'address': request.form.get('address', '').strip(),
                'tenth_register_number': request.form.get('tenth_register_number', '').strip(),
                'tenth_total_marks': request.form.get('tenth_total_marks', '').strip(),
                'tenth_out_of': request.form.get('tenth_out_of', '').strip(),
                'tenth_school_name': request.form.get('tenth_school_name', '').strip(),
                'tenth_year_of_passing': request.form.get('tenth_year_of_passing', '').strip(),
                'twelfth_register_number': request.form.get('twelfth_register_number', '').strip(),
                'twelfth_total_marks': request.form.get('twelfth_total_marks', '').strip(),
                'twelfth_out_of': request.form.get('twelfth_out_of', '').strip(),
                'twelfth_school_name': request.form.get('twelfth_school_name', '').strip(),
                'twelfth_year_of_passing': request.form.get('twelfth_year_of_passing', '').strip(),
                'course_applied': request.form.get('course_applied', '').strip(),
                'community': request.form.get('community', '').strip(),
                'caste': request.form.get('caste', '').strip(),
                'community_certificate_number': request.form.get('community_certificate_number', '').strip(),
            }

            # Validate required fields
            for key, value in form_data.items():
                if not value:
                    flash(f'Please fill in all required fields. Missing: {key.replace("_", " ").title()}', 'error')
                    return render_template('apply.html', form_data=form_data)

            # Save uploaded documents
            app_id = uuid.uuid4().hex[:12]
            subfolder = f"app_{app_id}"

            doc_fields = {
                'doc_tenth_marksheet': request.files.get('doc_tenth_marksheet'),
                'doc_twelfth_marksheet': request.files.get('doc_twelfth_marksheet'),
                'doc_aadhaar_card': request.files.get('doc_aadhaar_card'),
                'doc_transfer_certificate': request.files.get('doc_transfer_certificate'),
                'doc_community_certificate': request.files.get('doc_community_certificate'),
                'doc_passport_photo': request.files.get('doc_passport_photo'),
            }

            saved_docs = {}
            for doc_key, doc_file in doc_fields.items():
                filepath = save_upload(doc_file, subfolder)
                saved_docs[doc_key] = filepath

            # Calculate percentages from total marks
            try:
                tenth_pct = round(float(form_data['tenth_total_marks']) / float(form_data['tenth_out_of']) * 100, 2)
            except (ValueError, ZeroDivisionError):
                tenth_pct = 0
            try:
                twelfth_pct = round(float(form_data['twelfth_total_marks']) / float(form_data['twelfth_out_of']) * 100, 2)
            except (ValueError, ZeroDivisionError):
                twelfth_pct = 0
            form_data['tenth_percentage'] = tenth_pct
            form_data['twelfth_percentage'] = twelfth_pct

            # Insert application first to get ID
            db = get_db()
            cursor = db.cursor()
            cursor.execute('''
                INSERT INTO applications (
                    application_id, full_name, date_of_birth, email, phone, aadhaar_number, address,
                    tenth_register_number, tenth_total_marks, tenth_out_of, tenth_percentage, tenth_school_name, tenth_year_of_passing,
                    twelfth_register_number, twelfth_total_marks, twelfth_out_of, twelfth_percentage, twelfth_school_name, twelfth_year_of_passing,
                    course_applied, community, caste, community_certificate_number,
                    doc_tenth_marksheet, doc_twelfth_marksheet, doc_aadhaar_card,
                    doc_transfer_certificate, doc_community_certificate, doc_passport_photo,
                    verification_status, ocr_status, stream
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ''', (
                app_id, form_data['full_name'], form_data['date_of_birth'],
                form_data['email'], form_data['phone'],
                form_data['aadhaar_number'], form_data['address'],
                form_data['tenth_register_number'], form_data['tenth_total_marks'],
                form_data['tenth_out_of'], form_data['tenth_percentage'],
                form_data['tenth_school_name'], form_data['tenth_year_of_passing'],
                form_data['twelfth_register_number'], form_data['twelfth_total_marks'],
                form_data['twelfth_out_of'], form_data['twelfth_percentage'],
                form_data['twelfth_school_name'], form_data['twelfth_year_of_passing'],
                form_data['course_applied'], form_data['community'],
                form_data['caste'], form_data['community_certificate_number'],
                saved_docs.get('doc_tenth_marksheet'),
                saved_docs.get('doc_twelfth_marksheet'),
                saved_docs.get('doc_aadhaar_card'),
                saved_docs.get('doc_transfer_certificate'),
                saved_docs.get('doc_community_certificate'),
                saved_docs.get('doc_passport_photo'),
                'Processing', 'In Progress', request.form.get('stream')
            ))
            db.commit()
            application_id = cursor.lastrowid

            # Capture dynamic manual subject marks
            subject_names = request.form.getlist('subject_name[]')
            subject_marks = request.form.getlist('subject_mark[]')
            subject_maxs = request.form.getlist('subject_max[]')
            
            marks_dict = {}
            for name, mark_val, max_val in zip(subject_names, subject_marks, subject_maxs):
                if name and mark_val and max_val:
                    try:
                        mark = float(mark_val)
                        out_of = float(max_val)
                        norm_name = normalize_subject(name)
                        
                        # Save to subject_marks table
                        cursor.execute(
                            "INSERT INTO subject_marks (application_id, subject, mark, out_of, confidence, is_manual_edit) VALUES (%s, %s, %s, %s, %s, %s)",
                            (application_id, norm_name, mark, out_of, 1.0, True)
                        )
                        
                        marks_dict[norm_name] = mark
                    except ValueError:
                        continue

            # Re-fetch app_data from DB after INSERT (needed for verification engine)
            cursor_dict = dict_cursor(db)
            cursor_dict.execute("SELECT * FROM applications WHERE id = %s", (application_id,))
            app_data = cursor_dict.fetchone()

            # Sanitize Decimal types before passing to verification engine / json
            from decimal import Decimal
            def sanitize_decimals(d):
                return {k: float(v) if isinstance(v, Decimal) else v for k, v in d.items()}
            app_data = sanitize_decimals(app_data)

            overall_status, details, doc_ocr_data = verify_application(app_data, UPLOAD_FOLDER)

            # Calculate Cutoff based on Course
            course_cutoff = calculate_course_cutoff(marks_dict, form_data['course_applied'])
            eligible_courses = get_eligible_courses(marks_dict)

            cursor.execute(
                "UPDATE applications SET verification_status = %s, verification_details = %s, doc_ocr_data = %s, calculated_cutoff = %s, eligible_courses = %s, ocr_status = %s WHERE id = %s",
                (overall_status, json.dumps(details), json.dumps(doc_ocr_data), course_cutoff, ", ".join(eligible_courses), 'Completed', application_id)
            )
            db.commit()
            cursor.close()
            cursor_dict.close()
            db.close()

            return redirect(url_for('status', application_id=application_id))

        except Exception as e:
            import traceback
            flash(f'An error occurred while processing your application. Please try again.', 'error')
            print(f"Application error: {e}")
            traceback.print_exc()
            return render_template('apply.html', form_data={})

    return render_template('apply.html', form_data={})


@app.route('/status/<int:application_id>')
def status(application_id):
    """Show verification status for an application."""
    db = get_db()
    cursor = dict_cursor(db)
    cursor.execute("SELECT * FROM applications WHERE id = %s", (application_id,))
    app_data = cursor.fetchone()
    # Connection remains open for subject_marks fetch below

    if not app_data:
        flash('Application not found.', 'error')
        return redirect(url_for('index'))

    details = json.loads(app_data['verification_details'] or '{}')
    doc_ocr_data = json.loads(app_data.get('doc_ocr_data') or '{}')
    
    # Fetch extracted subject marks
    cursor = dict_cursor(db)
    cursor.execute("SELECT * FROM subject_marks WHERE application_id = %s", (application_id,))
    subject_marks = cursor.fetchall()
    cursor.close()
    db.close()
    
    return render_template('status.html', application=app_data, details=details, doc_ocr_data=doc_ocr_data, subject_marks=subject_marks)


# ─── Admin Routes ────────────────────────────────────────

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    """Admin login page."""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        if not username or not password:
            flash('Please enter both username and password.', 'error')
            return render_template('admin_login.html')

        db = get_db()
        pw_hash = hashlib.sha256(password.encode()).hexdigest()
        cursor = dict_cursor(db)
        cursor.execute(
            "SELECT * FROM admin_users WHERE username = %s AND password_hash = %s",
            (username, pw_hash)
        )
        user = cursor.fetchone()
        cursor.close()
        db.close()

        if user:
            session['admin_logged_in'] = True
            session['admin_username'] = username
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid credentials.', 'error')

    return render_template('admin_login.html')


@app.route('/admin/logout')
def admin_logout():
    """Admin logout."""
    session.clear()
    return redirect(url_for('admin_login'))


@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    """Admin dashboard with statistics and applications list."""
    db = get_db()
    cursor = dict_cursor(db)
    cursor.execute("SELECT * FROM applications ORDER BY submitted_at DESC")
    applications = cursor.fetchall()

    total = len(applications)
    verified = sum(1 for a in applications if a['verification_status'] == 'Verified')
    pending = sum(1 for a in applications if a['verification_status'] in ('Pending', 'Processing'))
    mismatched = sum(1 for a in applications if 'Mismatch' in (a['verification_status'] or ''))

    # Community-wise stats
    community_stats = {}
    for a in applications:
        comm = a['community'] or 'Unknown'
        community_stats[comm] = community_stats.get(comm, 0) + 1

    # Course-wise stats
    course_stats = {}
    for a in applications:
        course = a['course_applied'] or 'Unknown'
        course_stats[course] = course_stats.get(course, 0) + 1

    cursor.close()
    db.close()

    stats = {
        'total': total,
        'verified': verified,
        'pending': pending,
        'mismatched': mismatched,
        'community_stats': community_stats,
        'course_stats': course_stats,
    }

    return render_template('admin_dashboard.html', applications=applications, stats=stats)


@app.route('/admin/application/<int:application_id>')
@login_required
def admin_view_application(application_id):
    """View detailed application with verification results."""
    db = get_db()
    cursor = dict_cursor(db)
    cursor.execute("SELECT * FROM applications WHERE id = %s", (application_id,))
    app_data = cursor.fetchone()
    cursor.close()
    db.close()

    if not app_data:
        flash('Application not found.', 'error')
        return redirect(url_for('admin_dashboard'))

    details = json.loads(app_data['verification_details'] or '{}')
    
    # Fetch extracted subject marks
    db = get_db()
    cursor = dict_cursor(db)
    cursor.execute("SELECT * FROM subject_marks WHERE application_id = %s", (application_id,))
    subject_marks = cursor.fetchall()
    cursor.close()
    
    return render_template('admin_view_application.html', application=app_data, details=details, subject_marks=subject_marks)

@app.route('/admin/edit_marks/<int:application_id>', methods=['POST'])
@login_required
def admin_edit_marks(application_id):
    """Update extracted marks manually."""
    db = get_db()
    cursor = db.cursor()
    
    marks_data = request.form.to_dict()
    # marks_data format: {'mark_12': '95', 'mark_15': '92'} where key is 'mark_<id>'
    
    updated_marks = {}
    for key, value in marks_data.items():
        if key.startswith('mark_'):
            mark_id = key.split('_')[1]
            cursor.execute(
                "UPDATE subject_marks SET mark = %s, is_manual_edit = TRUE WHERE id = %s AND application_id = %s",
                (value, mark_id, application_id)
            )
            
            # Fetch subject name to recalculate cutoff
            cursor.execute("SELECT subject FROM subject_marks WHERE id = %s", (mark_id,))
            subj_res = cursor.fetchone()
            if subj_res:
                updated_marks[subj_res[0]] = float(value)

    # Recalculate cutoff with updated marks
    cursor_dict = dict_cursor(db)
    cursor_dict.execute("SELECT * FROM applications WHERE id = %s", (application_id,))
    app_data = cursor_dict.fetchone()
    
    # Get all current marks
    cursor_dict.execute("SELECT subject, mark FROM subject_marks WHERE application_id = %s", (application_id,))
    all_marks = {row['subject']: row['mark'] for row in cursor_dict.fetchall()}
    
    new_cutoff = calculate_course_cutoff(all_marks, app_data['course_applied'])
    new_eligible = get_eligible_courses(all_marks)
    
    cursor.execute(
        "UPDATE applications SET calculated_cutoff = %s, eligible_courses = %s WHERE id = %s",
        (new_cutoff, ", ".join(new_eligible), application_id)
    )
    
    db.commit()
    cursor.close()
    cursor_dict.close()
    db.close()
    
    flash('Marks updated successfully.', 'success')
    return redirect(url_for('admin_view_application', application_id=application_id))


@app.route('/admin/reverify/<int:application_id>', methods=['POST'])
@login_required
def admin_reverify(application_id):
    """Re-run verification for an application."""
    db = get_db()
    cursor = dict_cursor(db)
    cursor.execute("SELECT * FROM applications WHERE id = %s", (application_id,))
    app_data = cursor.fetchone()

    overall_status, details, doc_ocr_data = verify_application(app_data, UPLOAD_FOLDER)

    cursor.execute(
        "UPDATE applications SET verification_status = %s, verification_details = %s, doc_ocr_data = %s WHERE id = %s",
        (overall_status, json.dumps(details), json.dumps(doc_ocr_data), application_id)
    )
    db.commit()
    cursor.close()
    db.close()

    flash('Verification re-run completed.', 'success')
    return redirect(url_for('admin_view_application', application_id=application_id))


@app.route('/admin/approve/<int:application_id>', methods=['POST'])
@login_required
def admin_approve(application_id):
    """Manually approve an application."""
    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        "UPDATE applications SET verification_status = 'Verified' WHERE id = %s",
        (application_id,)
    )
    db.commit()
    cursor.close()
    db.close()
    flash('Application manually approved.', 'success')
    return redirect(url_for('admin_view_application', application_id=application_id))


@app.route('/admin/reject/<int:application_id>', methods=['POST'])
@login_required
def admin_reject(application_id):
    """Reject an application."""
    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        "UPDATE applications SET verification_status = 'Rejected' WHERE id = %s",
        (application_id,)
    )
    db.commit()
    cursor.close()
    db.close()
    flash('Application rejected.', 'success')
    return redirect(url_for('admin_view_application', application_id=application_id))


@app.route('/admin/reports', methods=['GET', 'POST'])
@login_required
def admin_reports():
    """Admin route to view and download admission reports."""
    db = get_db()
    cursor = dict_cursor(db)
    
    selected_course = request.form.get('course_name') or request.args.get('course_name')
    categorized_students = None
    
    if selected_course:
        categorized_students = get_categorized_students(selected_course)
            
    # Fetch distinct courses to populate the dropdown
    cursor.execute("SELECT DISTINCT course_applied FROM applications WHERE course_applied IS NOT NULL AND course_applied != ''")
    courses = [row['course_applied'] for row in cursor.fetchall()]
    
    cursor.close()
    db.close()
    
    return render_template('admin_reports.html', courses=courses, selected_course=selected_course, categorized_students=categorized_students, tn_categories=['OC', 'BC', 'BCM', 'MBC', 'SC', 'ST'])


@app.route('/admin/generate_report_pdf/<course_name>')
@login_required
def generate_report_pdf(course_name):
    """Generate and download a specific course report."""
    report_folder = os.path.join(app.config['UPLOAD_FOLDER'], 'reports')
    rel_path = generate_admission_report(course_name, report_folder)
    
    base_dir = app.config['UPLOAD_FOLDER']
    filename = os.path.basename(rel_path)
    return send_from_directory(os.path.join(base_dir, 'reports'), filename, as_attachment=True)

@app.route('/admin/download_report/<int:report_id>')
@login_required
def download_report(report_id):
    """Download a generated admission report."""
    db = get_db()
    cursor = dict_cursor(db)
    cursor.execute("SELECT report_path FROM admission_reports WHERE id = %s", (report_id,))
    report = cursor.fetchone()
    cursor.close()
    db.close()
    
    if report:
        base_dir = app.config['UPLOAD_FOLDER']
        filename = os.path.basename(report['report_path'])
        return send_from_directory(os.path.join(base_dir, 'reports'), filename, as_attachment=True)
        
    flash("Report not found.", "error")
    return redirect(url_for('admin_reports'))

# ─── API Endpoint for stats ─────────────────────────────

@app.route('/api/stats')
@login_required
def api_stats():
    """JSON API for dashboard statistics."""
    db = get_db()
    cursor = dict_cursor(db)
    cursor.execute("SELECT * FROM applications")
    applications = cursor.fetchall()
    cursor.close()
    db.close()

    total = len(applications)
    verified = sum(1 for a in applications if a['verification_status'] == 'Verified')
    pending = sum(1 for a in applications if a['verification_status'] in ('Pending', 'Processing'))
    mismatched = sum(1 for a in applications if 'Mismatch' in (a['verification_status'] or ''))

    community_stats = {}
    for a in applications:
        comm = a['community'] or 'Unknown'
        community_stats[comm] = community_stats.get(comm, 0) + 1

    return jsonify({
        'total': total,
        'verified': verified,
        'pending': pending,
        'mismatched': mismatched,
        'community_stats': community_stats
    })


if __name__ == '__main__':
    app.run(debug=True, port=5000)

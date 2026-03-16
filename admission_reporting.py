import os
from fpdf import FPDF
from database import get_db, dict_cursor

# Tamil Nadu Reservation Categories as requested
TN_CATEGORIES = ['OC', 'BC', 'BCM', 'MBC', 'SC', 'ST']

def get_categorized_students(course_name):
    """
    Fetches students for the given course and groups them by TN category, sorted by cutoff.
    """
    db = get_db()
    cursor = dict_cursor(db)
    
    cursor.execute("""
        SELECT application_id, full_name, calculated_cutoff, community 
        FROM applications 
        WHERE course_applied = %s AND verification_status != 'Rejected'
        ORDER BY calculated_cutoff DESC
    """, (course_name,))
    
    students = cursor.fetchall()
    cursor.close()
    db.close()
    
    categorized_students = {cat: [] for cat in TN_CATEGORIES}
    
    for s in students:
        cat = s['community'].strip().upper() if s['community'] else 'OC'
        if cat.startswith('MBC'):
            cat = 'MBC'
            
        if cat in categorized_students:
            categorized_students[cat].append(s)
        else:
            categorized_students['OC'].append(s)
            
    return categorized_students

def generate_admission_report(course_name, report_folder):
    """
    Generates a PDF admission report for a specific course based on TN reservation rules.
    """
    categorized_students = get_categorized_students(course_name)
    
    # Generate PDF
    pdf = FPDF()
    pdf.add_page()
    
    # Professional Header Block (Dark Blue)
    pdf.set_fill_color(15, 52, 96)
    pdf.rect(0, 0, 210, 30, 'F')
    
    pdf.set_font("Arial", 'B', 20)
    pdf.set_text_color(255, 255, 255)
    pdf.set_y(10)
    pdf.cell(0, 10, "OFFICIAL ADMISSION REPORT", 0, 1, 'C')
    pdf.set_font("Arial", 'I', 12)
    pdf.set_text_color(200, 220, 255)
    pdf.cell(0, 8, f"Target Course: {course_name}", 0, 1, 'C')
    pdf.ln(15)
    
    for cat in TN_CATEGORIES:
        if not categorized_students[cat]:
            continue # Skip empty categories
            
        # Category Title Banner
        pdf.set_fill_color(233, 69, 96) # Accent Color
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Arial", 'B', 14)
        pdf.cell(0, 10, f"  {cat} CATEGORY RESERVATION", 0, 1, 'L', fill=True)
        pdf.ln(2)
        
        # Table Header
        pdf.set_fill_color(240, 240, 240)
        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Arial", 'B', 11)
        pdf.cell(40, 10, "App Number", 1, 0, 'C', fill=True)
        pdf.cell(80, 10, "Student Name", 1, 0, 'C', fill=True)
        pdf.cell(40, 10, "Cutoff Mark", 1, 0, 'C', fill=True)
        pdf.cell(30, 10, "Rank", 1, 0, 'C', fill=True)
        pdf.ln()
        
        # Table Row Data (Zebra Striping)
        pdf.set_font("Arial", '', 11)
        rank = 1
        fill = False
        pdf.set_fill_color(249, 249, 249) # Light gray for alternate rows
        
        for s in categorized_students[cat]:
            app_id = str(s.get('application_id', 'N/A'))
            name = str(s.get('full_name', ''))[:25]
            cutoff = f"{s.get('calculated_cutoff') or 0:.2f}"
            
            pdf.cell(40, 8, app_id, 1, 0, 'C', fill=fill)
            pdf.cell(80, 8, f" {name}", 1, 0, 'L', fill=fill)
            pdf.cell(40, 8, cutoff, 1, 0, 'C', fill=fill)
            pdf.cell(30, 8, str(rank), 1, 0, 'C', fill=fill)
            pdf.ln()
            rank += 1
            fill = not fill # Toggle striping
            
        pdf.ln(8)
        
    os.makedirs(report_folder, exist_ok=True)
    filename = f"{course_name.replace(' ', '_')}_Report.pdf"
    filepath = os.path.join(report_folder, filename)
    
    # Save PDF
    pdf.output(filepath)
    
    # Check if report already exists in DB to prevent duplicates
    db = get_db()
    cursor = dict_cursor(db)
    cursor.execute("SELECT id FROM admission_reports WHERE course_name = %s", (course_name,))
    existing = cursor.fetchone()
    
    rel_path = f"reports/{filename}" # Relative to static/upload dir
    
    if not existing:
        cursor.execute("""
            INSERT INTO admission_reports (course_name, report_path) 
            VALUES (%s, %s)
        """, (course_name, rel_path))
        db.commit()
    else:
        # Optional: could update the generated_at timestamp here
        pass
        
    cursor.close()
    db.close()
    
    return rel_path

import mysql.connector
from config import MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE


def get_db():
    """Get a MySQL database connection."""
    conn = mysql.connector.connect(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=MYSQL_DATABASE
    )
    return conn


def dict_cursor(conn):
    """Get a dictionary cursor from a MySQL connection."""
    return conn.cursor(dictionary=True)


def init_db():
    """Initialize the MySQL database and tables."""
    # First connect without database to create it if needed
    conn = mysql.connector.connect(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD
    )
    cursor = conn.cursor()
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{MYSQL_DATABASE}`")
    conn.commit()
    cursor.close()
    conn.close()

    # Now connect to the database and create tables
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS applications (
            id INT AUTO_INCREMENT PRIMARY KEY,
            full_name VARCHAR(255) NOT NULL,
            date_of_birth VARCHAR(50) NOT NULL,
            email VARCHAR(255) NOT NULL,
            phone VARCHAR(20) NOT NULL,
            aadhaar_number VARCHAR(20) NOT NULL,
            address TEXT NOT NULL,

            tenth_register_number VARCHAR(100) NOT NULL,
            tenth_total_marks DECIMAL(10,2) NOT NULL,
            tenth_out_of DECIMAL(10,2) NOT NULL,
            tenth_percentage DECIMAL(10,2) NOT NULL,
            tenth_school_name VARCHAR(255) NOT NULL,
            tenth_year_of_passing VARCHAR(10) NOT NULL,

            twelfth_register_number VARCHAR(100) NOT NULL,
            twelfth_total_marks DECIMAL(10,2) NOT NULL,
            twelfth_out_of DECIMAL(10,2) NOT NULL,
            twelfth_percentage DECIMAL(10,2) NOT NULL,
            twelfth_school_name VARCHAR(255) NOT NULL,
            twelfth_year_of_passing VARCHAR(10) NOT NULL,

            course_applied VARCHAR(255) NOT NULL,
            stream VARCHAR(50),
            twelfth_tamil INT,
            twelfth_english INT,
            twelfth_maths INT,
            twelfth_physics INT,
            twelfth_chemistry INT,
            twelfth_biology INT,
            twelfth_cs INT,
            twelfth_commerce INT,
            twelfth_accountancy INT,
            twelfth_economics INT,
            arts_science_cutoff DECIMAL(5,2),
            engineering_cutoff DECIMAL(5,2),
            calculated_cutoff DECIMAL(5,2),
            eligible_courses TEXT,
            ocr_status VARCHAR(50) DEFAULT 'Not Started',
            community VARCHAR(50) NOT NULL,
            caste VARCHAR(100) NOT NULL,
            community_certificate_number VARCHAR(100) NOT NULL,

            doc_tenth_marksheet VARCHAR(500),
            doc_twelfth_marksheet VARCHAR(500),
            doc_aadhaar_card VARCHAR(500),
            doc_transfer_certificate VARCHAR(500),
            doc_community_certificate VARCHAR(500),
            doc_passport_photo VARCHAR(500),

            verification_status VARCHAR(100) DEFAULT 'Pending',
            verification_details TEXT,
            doc_ocr_data LONGTEXT,
            submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admin_users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(100) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS subject_marks (
            id INT AUTO_INCREMENT PRIMARY KEY,
            application_id INT NOT NULL,
            subject VARCHAR(100) NOT NULL,
            mark DECIMAL(10,2) NOT NULL,
            out_of DECIMAL(10,2) NOT NULL,
            confidence FLOAT DEFAULT 1.0,
            is_manual_edit BOOLEAN DEFAULT FALSE,
            FOREIGN KEY (application_id) REFERENCES applications(id) ON DELETE CASCADE
        )
    ''')
    
    # Retroactively add application_id for unique applicant ID tracking
    try:
        cursor.execute("ALTER TABLE applications ADD COLUMN application_id VARCHAR(50) UNIQUE AFTER id")
    except mysql.connector.Error:
        pass # Column might already exist
        
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admission_reports (
            id INT AUTO_INCREMENT PRIMARY KEY,
            course_name VARCHAR(255) NOT NULL,
            report_path VARCHAR(500) NOT NULL,
            generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Create default admin if not exists
    cursor.execute("SELECT id FROM admin_users WHERE username = %s", ('admin',))
    existing = cursor.fetchone()
    if not existing:
        import hashlib
        pw_hash = hashlib.sha256('admin123'.encode()).hexdigest()
        cursor.execute(
            "INSERT INTO admin_users (username, password_hash) VALUES (%s, %s)",
            ('admin', pw_hash)
        )

    conn.commit()
    cursor.close()
    conn.close()

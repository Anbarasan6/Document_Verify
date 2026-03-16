# Document Verification System

A Python web application that automates the verification of student applications against official documents (10th Marksheet, 12th Marksheet, Aadhaar Card, Community Certificate) using Optical Character Recognition (OCR).

## Features

* **Automated OCR Verification:** Extracts text from uploaded document images/PDFs and intelligently matches it against student-submitted form data.
* **Smart Text Matching:** 
  * Normalizes and fuzzy-matches text to handle minor OCR errors or formatting differences.
  * Specialized handling for ID formats (Aadhaar, Register Numbers, Certificates) by stripping spaces and symbols.
  * Semantic school name matching to understand abbreviations (e.g., `Govt Hr Sec School` matches `Government Higher Secondary School`).
  * Fallback word-matching for numerical fields (e.g., matching `412` against `fouronetwo` on marksheet text).
* **Comprehensive Validation:** Verifies applicant name, dates of birth, register numbers, schools, communities, castes, and total marks percentages.
* **Status Tracking:** Categorizes application fields as `Verified`, `Mismatch`, `Pending`, or `Partially Verified`.
* **Organized Storage System:**
  * Automatically generates a Unique Application ID for every submitted student form.
  * Creates dedicated, ID-named folders to securely store all application documents (10th/12th marksheet, Aadhaar, TC, Community Certificate, passport photo).
* **Robust Data Management:** Saves all personal details, academic marks, community categories, and calculated cutoff marks securely in the database upon submission.
* **Admin Admission Reporting (TN Reservation Rules):**
  * Admin dashboard option to generate course-wise admission reports (e.g., B.Tech Computer Science).
  * Automatically separates and groups students according to Tamil Nadu reservation categories (OC, BC, BCM, MBC, SC, ST).
  * Sorts students by cutoff marks in descending order and assigns a Rank within their respective category.
  * Dynamically generates PDF reports displaying structured tables (Application Number, Student Name, Cutoff Mark, Rank) for each category.
  * Saves generated PDFs to the database with accessible file paths for easy direct admin download.

## Project Structure

* `app.py`: Main web application server (likely Flask based on `templates/`)
* `database.py`: Handles database connections and data models
* `ocr_engine.py`: Encapsulates text extraction logic using OCR libraries
* `verification_engine.py`: Core logic for matching extracted document text against the structured application data
* `templates/apply.html`: The frontend form where students submit their application data and document uploads

## Setup and Installation

1. **Activate Virtual Environment:**
   If you have a `venv` created, activate it:
   * Windows: `.\venv\Scripts\activate`
   * macOS/Linux: `source venv/bin/activate`

2. **Install Dependencies:**
   Install required Python packages (e.g., from `requirements.txt` if available):
   ```bash
   pip install -r requirements.txt
   # OR install manually: pip install flask pytesseract opencv-python ...
   ```

3. **Database Initialization:**
   Initialize and run necessary migrations:
   ```bash
   python database.py
   ```

## Running the Application

Start the development server:
```bash
python app.py
```
The application will typically be accessible at `http://localhost:5000` (check console output for exact URL).

## Usage

1. Navigate to the application portal (`/apply`).
2. Fill out the application form with accurate details (Name, Marks, ID Numbers, etc.).
3. Upload the corresponding clear images or PDFs of the required official documents.
4. Submit the application to trigger the automatic verification process.

"""
OCR Engine: Extracts text from uploaded PDF and image documents
using PyMuPDF (for PDFs) and Tesseract (for images).
"""

import os
import fitz  # PyMuPDF
from PIL import Image
import pytesseract
from config import TESSERACT_CMD, ALLOWED_EXTENSIONS

# Configure Tesseract path
if os.path.exists(TESSERACT_CMD):
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

# Language config: English + Tamil
OCR_LANG = 'eng+tam'


def allowed_file(filename):
    """Check if file extension is allowed."""
    return '.' in filename and \
        filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def extract_text_from_pdf(filepath):
    """Extract text from a PDF file using PyMuPDF."""
    text = ""
    try:
        doc = fitz.open(filepath)
        for page in doc:
            text += page.get_text()
            # If no text found (scanned PDF), try OCR on rendered image
            if not text.strip():
                pix = page.get_pixmap(dpi=300)
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                text += pytesseract.image_to_string(img, lang=OCR_LANG)
        doc.close()
    except Exception as e:
        print(f"Error extracting text from PDF: {e}")
    return text


def extract_text_from_image(filepath):
    """Extract text from an image file using Tesseract OCR."""
    text = ""
    try:
        img = Image.open(filepath)
        text = pytesseract.image_to_string(img, lang=OCR_LANG)
    except Exception as e:
        print(f"Error extracting text from image: {e}")
    return text


def extract_text(filepath):
    """Extract text from any supported document (PDF or image)."""
    if not filepath or not os.path.exists(filepath):
        return ""

    ext = filepath.rsplit('.', 1)[-1].lower()

    if ext == 'pdf':
        return extract_text_from_pdf(filepath)
    elif ext in ('png', 'jpg', 'jpeg'):
        return extract_text_from_image(filepath)

    return ""

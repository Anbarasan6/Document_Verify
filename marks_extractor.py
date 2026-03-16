import re

def extract_total_mark(text):
    """
    Extract the total mark from a marksheet OCR text.
    Modified to look for common patterns in 10th/12th marksheets.
    """
    if not text:
        return None
    
    # Common patterns for Total Mark
    patterns = [
        r"(?:TOTAL|GRAND TOTAL|G\.TOTAL|TOTAL MARKS|MARKS OBTAINED)\s*[:\-\s]*(\d{2,3}(?:\.\d{1})?)",
        r"TOTAL\s+(\d{2,3})",
        r"(\d{2,3})\s*/\s*\d{3}",  # e.g., 450/500
        r"(\d{2,3})\s+OUT OF\s+\d{3}"
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                return float(match.group(1))
            except ValueError:
                continue
                
    return None

def extract_percentage(text):
    """
    Extract percentage from OCR text if explicitly mentioned.
    """
    if not text:
        return None
        
    patterns = [
        r"(?:PERCENTAGE|PERCENT|PCT)\s*[:\-\s]*(\d{1,2}(?:\.\d{1,2})?)\s*%",
        r"(\d{1,2}(?:\.\d{1,2})?)\s*%"
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                return float(match.group(1))
            except ValueError:
                continue
    return None

"""
Verification Engine: Compares OCR-extracted text from documents
against student-submitted form data to verify application accuracy.
Returns extracted text, field values, and matched keywords per document.
"""

import re
import json
from ocr_engine import extract_text


def normalize(text, keep_alphanum_only=True):
    """Normalize text for comparison: lowercase, strip whitespace/punctuation."""
    if not text:
        return ""
    text = str(text).lower().strip()
    if keep_alphanum_only:
        text = re.sub(r'[^a-z0-9\s]', '', text)
    text = re.sub(r'\s+', ' ', text)
    return text


def normalize_number(value):
    """
    Normalize a numeric value for OCR text search.
    Converts 427.0 -> '427', 85.40 -> '85.4', etc.
    Returns both the int-like string and float string for matching.
    """
    try:
        f = float(value)
        if f == int(f):
            return str(int(f))   # 427.0 -> '427'
        return str(round(f, 2))  # 85.40 -> '85.4'
    except (ValueError, TypeError):
        return str(value)


def number_to_digits_words(value):
    """
    Convert a numeric string to continuous digit words.
    e.g., "412" -> "fouronetwo"
    Useful as a fallback for OCR number mismatches.
    """
    digit_map = {
        '0': 'zero', '1': 'one', '2': 'two', '3': 'three', '4': 'four',
        '5': 'five', '6': 'six', '7': 'seven', '8': 'eight', '9': 'nine'
    }
    return "".join(digit_map.get(char, '') for char in str(value) if char.isdigit())


def fuzzy_match_id(value, extracted_text):
    """
    Match an ID (Aadhaar, register number, certificate) by stripping all spaces
    and symbols from both value and OCR text before comparing. Handles cases like:
    stored: '1234-5678-9012'  OCR: '1234 5678 9012'
    stored: 'TN-BC-123456'    OCR: 'TN BC 123456'
    """
    val_stripped = re.sub(r'[^a-zA-Z0-9]', '', str(value)).lower()
    text_stripped = re.sub(r'[^a-zA-Z0-9]', '', str(extracted_text)).lower()
    
    if not val_stripped:
        return False
        
    return val_stripped in text_stripped


def semantic_school_match(value, extracted_text, threshold=0.7):
    """
    Semantic matching for school names. Converts common abbreviations
    to improve OCR fuzzy matching.
    Govt Hr Sec School -> government higher secondary school
    """
    replacements = {
        r'\bgovt\b': 'government',
        r'\bhr\b': 'higher',
        r'\bsec\b': 'secondary',
        r'\bhss\b': 'higher secondary school',
        r'\bss\b': 'secondary school',
        r'\bmatric\b': 'matriculation',
    }
    
    norm_value = normalize(value)
    for k, v in replacements.items():
        norm_value = re.sub(k, v, norm_value)
        
    return fuzzy_match(norm_value, extracted_text, threshold)


def fuzzy_match(value, extracted_text, threshold=0.7):
    """
    Check if a value appears in the extracted text.
    Uses normalized substring matching with tolerance.
    Returns (matched: bool, matched_tokens: list).
    """
    norm_value = normalize(value)
    norm_text = normalize(extracted_text)

    if not norm_value or not norm_text:
        return False, []

    # Exact substring match
    if norm_value in norm_text:
        return True, [str(value).strip()]

    # Token-based match: check if most words from value appear in text
    value_tokens = norm_value.split()
    if not value_tokens:
        return False, []

    matched_tokens = [token for token in value_tokens if token in norm_text]
    ratio = len(matched_tokens) / len(value_tokens)

    return ratio >= threshold, matched_tokens


def verify_tenth_marksheet(application, filepath):
    """Verify 10th marksheet against application data."""
    results = {}
    matched_keywords = []
    text = extract_text(filepath)

    tenth_total_norm = normalize_number(application.get('tenth_total_marks', ''))
    tenth_out_of = normalize_number(application.get('tenth_out_of', ''))
    tenth_pct = application.get('tenth_percentage', 0)
    tenth_pct_str = f"{float(tenth_pct):.2f}%" if tenth_pct else '0.00%'

    fields_checked = {
        'Name': application.get('full_name', ''),
        'Register Number': application.get('tenth_register_number', ''),
        'Total Marks': tenth_total_norm,
        'Out Of': tenth_out_of,
        'Percentage': tenth_pct_str,
        'School Name': application.get('tenth_school_name', ''),
        'Year of Passing': application.get('tenth_year_of_passing', ''),
    }

    if not text.strip():
        empty = {'status': 'unverified', 'reason': 'Could not extract text from document'}
        return {
            'tenth_name': empty, 'tenth_register_number': empty,
            'tenth_percentage': empty, 'tenth_school': empty,
        }, text, fields_checked, []

    matched, tokens = fuzzy_match(application.get('full_name', ''), text)
    if matched:
        results['tenth_name'] = {'status': 'verified', 'reason': 'Name found in 10th marksheet'}
        matched_keywords.append({'field': 'Name', 'value': application.get('full_name', ''), 'found': True})
    else:
        results['tenth_name'] = {'status': 'mismatch', 'reason': 'Name not found in 10th marksheet'}
        matched_keywords.append({'field': 'Name', 'value': application.get('full_name', ''), 'found': False})

    # Use fuzzy_match_id to handle spaces in OCR (e.g., register numbers)
    reg_match = fuzzy_match_id(application.get('tenth_register_number', ''), text)
    if reg_match:
        results['tenth_register_number'] = {'status': 'verified', 'reason': 'Register number matched'}
        matched_keywords.append({'field': 'Register Number', 'value': application.get('tenth_register_number', ''), 'found': True})
    else:
        results['tenth_register_number'] = {'status': 'mismatch', 'reason': 'Register number not found'}
        matched_keywords.append({'field': 'Register Number', 'value': application.get('tenth_register_number', ''), 'found': False})

    # Use normalize_number so 427.0 matches '427' in OCR text
    marks_match = fuzzy_match_id(tenth_total_norm, text) if tenth_total_norm else False
    if not marks_match and tenth_total_norm:
        # Fallback to character word matching: 412 -> "fouronetwo"
        marks_words = number_to_digits_words(tenth_total_norm)
        if marks_words and marks_words in re.sub(r'[^a-z0-9]', '', text.lower()):
            marks_match = True

    if marks_match:
        results['tenth_percentage'] = {'status': 'verified', 'reason': f'Total marks ({tenth_total_norm}) found - Percentage: {tenth_pct_str}'}
        matched_keywords.append({'field': 'Total Marks', 'value': tenth_total_norm, 'found': True})
    else:
        results['tenth_percentage'] = {'status': 'mismatch', 'reason': f'Total marks ({tenth_total_norm}) not found in marksheet'}
        matched_keywords.append({'field': 'Total Marks', 'value': tenth_total_norm, 'found': False})

    matched, tokens = semantic_school_match(application.get('tenth_school_name', ''), text)
    if matched:
        results['tenth_school'] = {'status': 'verified', 'reason': 'School name matched'}
        matched_keywords.append({'field': 'School Name', 'value': application.get('tenth_school_name', ''), 'found': True})
    else:
        results['tenth_school'] = {'status': 'mismatch', 'reason': 'School name not found'}
        matched_keywords.append({'field': 'School Name', 'value': application.get('tenth_school_name', ''), 'found': False})

    return results, text, fields_checked, matched_keywords


def verify_twelfth_marksheet(application, filepath):
    """Verify 12th marksheet against application data."""
    results = {}
    matched_keywords = []
    text = extract_text(filepath)

    twelfth_total_norm = normalize_number(application.get('twelfth_total_marks', ''))
    twelfth_out_of = normalize_number(application.get('twelfth_out_of', ''))
    twelfth_pct = application.get('twelfth_percentage', 0)
    twelfth_pct_str = f"{float(twelfth_pct):.2f}%" if twelfth_pct else '0.00%'

    fields_checked = {
        'Name': application.get('full_name', ''),
        'Register Number': application.get('twelfth_register_number', ''),
        'Total Marks': twelfth_total_norm,
        'Out Of': twelfth_out_of,
        'Percentage': twelfth_pct_str,
        'School Name': application.get('twelfth_school_name', ''),
    }

    if not text.strip():
        empty = {'status': 'unverified', 'reason': 'No text extracted'}
        return {
            'twelfth_name': empty, 'twelfth_register_number': empty,
            'twelfth_percentage': empty, 'twelfth_school': empty,
        }, text, fields_checked, []

    matched, tokens = fuzzy_match(application.get('full_name', ''), text)
    if matched:
        results['twelfth_name'] = {'status': 'verified', 'reason': 'Name found in 12th marksheet'}
        matched_keywords.append({'field': 'Name', 'value': application.get('full_name', ''), 'found': True})
    else:
        results['twelfth_name'] = {'status': 'mismatch', 'reason': 'Name not found in 12th marksheet'}
        matched_keywords.append({'field': 'Name', 'value': application.get('full_name', ''), 'found': False})

    # Use fuzzy_match_id for space-tolerant register number matching
    reg_match = fuzzy_match_id(application.get('twelfth_register_number', ''), text)
    if reg_match:
        results['twelfth_register_number'] = {'status': 'verified', 'reason': 'Register number matched'}
        matched_keywords.append({'field': 'Register Number', 'value': application.get('twelfth_register_number', ''), 'found': True})
    else:
        results['twelfth_register_number'] = {'status': 'mismatch', 'reason': 'Register number not found'}
        matched_keywords.append({'field': 'Register Number', 'value': application.get('twelfth_register_number', ''), 'found': False})

    # Use normalize_number: 520.0 matches '520' in OCR text
    marks_match = fuzzy_match_id(twelfth_total_norm, text) if twelfth_total_norm else False
    if not marks_match and twelfth_total_norm:
        # Fallback to character word matching: 412 -> "fouronetwo"
        marks_words = number_to_digits_words(twelfth_total_norm)
        if marks_words and marks_words in re.sub(r'[^a-z0-9]', '', text.lower()):
            marks_match = True

    if marks_match:
        results['twelfth_percentage'] = {'status': 'verified', 'reason': f'Total marks ({twelfth_total_norm}) found - Percentage: {twelfth_pct_str}'}
        matched_keywords.append({'field': 'Total Marks', 'value': twelfth_total_norm, 'found': True})
    else:
        results['twelfth_percentage'] = {'status': 'mismatch', 'reason': f'Total marks ({twelfth_total_norm}) not found in marksheet'}
        matched_keywords.append({'field': 'Total Marks', 'value': twelfth_total_norm, 'found': False})

    matched, tokens = semantic_school_match(application.get('twelfth_school_name', ''), text)
    if matched:
        results['twelfth_school'] = {'status': 'verified', 'reason': 'School name matched'}
        matched_keywords.append({'field': 'School Name', 'value': application.get('twelfth_school_name', ''), 'found': True})
    else:
        results['twelfth_school'] = {'status': 'mismatch', 'reason': 'School name mismatch'}
        matched_keywords.append({'field': 'School Name', 'value': application.get('twelfth_school_name', ''), 'found': False})

    return results, text, fields_checked, matched_keywords


def verify_aadhaar_card(application, filepath):
    """Verify Aadhaar card against application data."""
    results = {}
    matched_keywords = []
    text = extract_text(filepath)

    fields_checked = {
        'Aadhaar Name': application.get('full_name', ''),
        'Aadhaar Number': application.get('aadhaar_number', ''),
        'Aadhaar Dob': application.get('date_of_birth', ''),
    }

    if not text.strip():
        empty = {'status': 'unverified', 'reason': 'No text extracted'}
        return {
            'aadhaar_name': empty, 'aadhaar_number': empty, 'aadhaar_dob': empty
        }, text, fields_checked, []

    # Aadhaar Name
    matched, tokens = fuzzy_match(application.get('full_name', ''), text)
    if matched:
        results['aadhaar_name'] = {'status': 'verified', 'reason': 'Name found in Aadhaar'}
        matched_keywords.append({'field': 'Aadhaar Name', 'value': application['full_name'], 'found': True})
    else:
        results['aadhaar_name'] = {'status': 'mismatch', 'reason': 'Name not found in Aadhaar'}
        matched_keywords.append({'field': 'Aadhaar Name', 'value': application['full_name'], 'found': False})

    # Aadhaar Number — use fuzzy_match_id to handle spaces in OCR
    # e.g. stored: '973121219694', OCR: '9731 2121 9694'
    aadhaar_num = application.get('aadhaar_number', '')
    matched = fuzzy_match_id(aadhaar_num, text)
    if matched:
        results['aadhaar_number'] = {'status': 'verified', 'reason': 'Aadhaar number matched'}
        matched_keywords.append({'field': 'Aadhaar Number', 'value': aadhaar_num, 'found': True})
    else:
        results['aadhaar_number'] = {'status': 'mismatch', 'reason': 'Aadhaar number not found'}
        matched_keywords.append({'field': 'Aadhaar Number', 'value': aadhaar_num, 'found': False})

    # Aadhaar DOB (Handle different formats if needed)
    dob = application.get('date_of_birth', '') # Assuming YYYY-MM-DD
    # Normalize DOB for searching (e.g., DD/MM/YYYY)
    if dob:
        parts = dob.split('-')
        if len(parts) == 3:
            formatted_dob = f"{parts[2]}/{parts[1]}/{parts[0]}"
            matched, tokens = fuzzy_match(formatted_dob, text)
            if matched:
                results['aadhaar_dob'] = {'status': 'verified', 'reason': f'Date of birth matched ({formatted_dob})'}
                matched_keywords.append({'field': 'Aadhaar Dob', 'value': formatted_dob, 'found': True})
            else:
                results['aadhaar_dob'] = {'status': 'mismatch', 'reason': 'Date of birth mismatch'}
                matched_keywords.append({'field': 'Aadhaar Dob', 'value': formatted_dob, 'found': False})
        else:
            results['aadhaar_dob'] = {'status': 'unverified', 'reason': 'Invalid DOB format in application'}
    else:
        results['aadhaar_dob'] = {'status': 'unverified', 'reason': 'DOB missing'}

    return results, text, fields_checked, matched_keywords


def verify_community_certificate(application, filepath):
    """Verify community certificate against application data."""
    results = {}
    matched_keywords = []
    text = extract_text(filepath)

    fields_checked = {
        'Community': application.get('community', ''),
        'Caste': application.get('caste', ''),
        'Certificate Number': application.get('community_certificate_number', ''),
        'Name': application.get('full_name', ''),
    }

    if not text.strip():
        empty = {'status': 'unverified', 'reason': 'No text extracted'}
        return {
            'community': empty, 'caste': empty, 'community_cert_number': empty,
        }, text, fields_checked, []

    matched, tokens = fuzzy_match(application['community'], text)
    if matched:
        results['community'] = {'status': 'verified', 'reason': 'Community matched'}
        matched_keywords.append({'field': 'Community', 'value': application['community'], 'found': True})
    else:
        results['community'] = {'status': 'mismatch', 'reason': 'Community not found'}
        matched_keywords.append({'field': 'Community', 'value': application['community'], 'found': False})

    matched, tokens = fuzzy_match(application['caste'], text)
    if matched:
        results['caste'] = {'status': 'verified', 'reason': 'Caste matched'}
        matched_keywords.append({'field': 'Caste', 'value': application['caste'], 'found': True})
    else:
        results['caste'] = {'status': 'mismatch', 'reason': 'Caste not found'}
        matched_keywords.append({'field': 'Caste', 'value': application['caste'], 'found': False})

    cert_num = application.get('community_certificate_number', '').strip()
    if not cert_num:
        results['community_cert_number'] = {'status': 'unverified', 'reason': 'Certificate number missing'}
        return results, text, fields_checked, matched_keywords
        
    matched = fuzzy_match_id(cert_num, text)
    if matched:
        results['community_cert_number'] = {'status': 'verified', 'reason': 'Certificate number matched'}
        matched_keywords.append({'field': 'Certificate Number', 'value': cert_num, 'found': True})
    else:
        results['community_cert_number'] = {'status': 'mismatch', 'reason': f'Certificate number ({cert_num}) not found'}
        matched_keywords.append({'field': 'Certificate Number', 'value': cert_num, 'found': False})

    return results, text, fields_checked, matched_keywords


def verify_application(application, upload_folder):
    """
    Run full verification of an application against all uploaded documents.
    Returns overall status, detailed verification results, and per-document OCR data.
    """
    all_results = {}
    doc_ocr_data = {}

    # Initializing with 'unverified' status for all required checks
    ordered_keys = [
        'tenth_name', 'tenth_register_number', 'tenth_percentage', 'tenth_school',
        'twelfth_name', 'twelfth_register_number', 'twelfth_percentage', 'twelfth_school',
        'aadhaar_name', 'aadhaar_number', 'aadhaar_dob',
        'community', 'caste', 'community_cert_number'
    ]
    
    for key in ordered_keys:
        all_results[key] = {'status': 'unverified', 'reason': 'Document not uploaded or check skipped'}

    # Verify 10th marksheet
    if application.get('doc_tenth_marksheet'):
        filepath = application['doc_tenth_marksheet']
        results, ocr_text, fields, keywords = verify_tenth_marksheet(application, filepath)
        all_results.update(results)
        doc_ocr_data['10th Marksheet'] = {
            'extracted_text': ocr_text, 'fields_checked': fields,
            'matched_keywords': keywords, 'filepath': filepath,
        }

    # Verify 12th marksheet
    if application.get('doc_twelfth_marksheet'):
        filepath = application['doc_twelfth_marksheet']
        results, ocr_text, fields, keywords = verify_twelfth_marksheet(application, filepath)
        all_results.update(results)
        doc_ocr_data['12th Marksheet'] = {
            'extracted_text': ocr_text, 'fields_checked': fields,
            'matched_keywords': keywords, 'filepath': filepath,
        }

    # Verify Aadhaar card
    if application.get('doc_aadhaar_card'):
        filepath = application['doc_aadhaar_card']
        results, ocr_text, fields, keywords = verify_aadhaar_card(application, filepath)
        all_results.update(results)
        doc_ocr_data['Aadhaar Card'] = {
            'extracted_text': ocr_text, 'fields_checked': fields,
            'matched_keywords': keywords, 'filepath': filepath,
        }

    # Verify community certificate
    if application.get('doc_community_certificate'):
        filepath = application['doc_community_certificate']
        results, ocr_text, fields, keywords = verify_community_certificate(application, filepath)
        all_results.update(results)
        doc_ocr_data['Community Certificate'] = {
            'extracted_text': ocr_text, 'fields_checked': fields,
            'matched_keywords': keywords, 'filepath': filepath,
        }

    # Filter all_results to only include ordered keys in the correct order
    final_ordered_results = {k: all_results[k] for k in ordered_keys if k in all_results}

    # Determine overall status
    statuses = [v['status'] for v in final_ordered_results.values()]

    if not statuses:
        overall = 'Pending'
    elif all(s == 'verified' for s in statuses):
        overall = 'Verified'
    elif any(s == 'mismatch' for s in statuses):
        overall = 'Mismatch'
    else:
        overall = 'Partially Verified'

    return overall, final_ordered_results, doc_ocr_data

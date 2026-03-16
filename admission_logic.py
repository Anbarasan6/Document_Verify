def normalize_subject(name):
    """
    Map typed subject names to standard keys used for cutoff calculation.
    """
    name = name.lower().strip()
    if any(k in name for k in ['math', 'mathematics']): return 'maths'
    if any(k in name for k in ['physic', 'phy']): return 'physics'
    if any(k in name for k in ['chemist', 'che']): return 'chemistry'
    if any(k in name for k in ['biology', 'bio', 'botany', 'zoology']): return 'biology'
    if any(k in name for k in ['computer', 'cs']): return 'cs'
    if any(k in name for k in ['tamil']): return 'tamil'
    if any(k in name for k in ['english']): return 'english'
    if any(k in name for k in ['commerce']): return 'commerce'
    if any(k in name for k in ['account', 'acc']): return 'accountancy'
    if any(k in name for k in ['economic', 'eco']): return 'economics'
    return name

def calculate_course_cutoff(marks, course):
    """
    Calculate cut-off based on the selected course.
    marks: dict of {subject_key: mark_value}
    """
    # Ensure marks are floats
    m = {k: float(v or 0) for k, v in marks.items()}
    
    if "Engineering" in course or "B.Tech" in course:
        # TNEA: Maths + (Physics/2) + (Chemistry/2) - Max 200
        return m.get('maths', 0) + (m.get('physics', 0) / 2) + (m.get('chemistry', 0) / 2)
    
    if "B.Sc Computer Science" in course or "BCA" in course:
        # Maths + Physics + Chemistry + CS - Max 400
        return m.get('maths', 0) + m.get('physics', 0) + m.get('chemistry', 0) + m.get('cs', 0)
    
    if "B.Sc Mathematics" in course:
        # Top 4 including Maths
        return m.get('maths', 0) + m.get('physics', 0) + m.get('chemistry', 0) + m.get('biology', 0)
        
    if "B.Sc Physics" in course:
        # Maths + Physics + Chemistry
        return m.get('maths', 0) + m.get('physics', 0) + m.get('chemistry', 0)

    if "B.Com" in course or "BBA" in course:
        # Commerce + Accountancy + Economics + CS/English
        return m.get('commerce', 0) + m.get('accountancy', 0) + m.get('economics', 0) + max(m.get('cs', 0), m.get('english', 0))

    # Default fallback: Top 4 main
    main_marks = [v for k, v in m.items() if k not in ['tamil', 'english']]
    main_marks.sort(reverse=True)
    return sum(main_marks[:4])

def get_eligible_courses(marks):
    """
    Determine potential eligible courses based on available marks.
    """
    eligible = []
    m = {k: float(v or 0) for k, v in marks.items()}
    
    if m.get('maths', 0) > 0:
        eligible.append("BSc Maths")
        eligible.append("Engineering (TNEA)")
        
    if m.get('maths', 0) > 0 and m.get('physics', 0) > 0:
        eligible.append("BSc Physics")
        
    if m.get('chemistry', 0) > 0:
        eligible.append("BSc Chemistry")
        
    if m.get('maths', 0) > 0 or m.get('cs', 0) > 0:
        eligible.append("BSc Computer Science")
        eligible.append("BCA")
        
    if m.get('biology', 0) > 0:
        eligible.append("BSc Zoology")
        
    if m.get('english', 0) > 0:
        eligible.append("BA English")
        
    if m.get('commerce', 0) > 0 or m.get('accountancy', 0) > 0:
        eligible.append("BCom")
        eligible.append("BBA")
        
    return eligible

import os
import csv

def load_fallback_careers():
    """Reads dataset/careers.csv as fallback when MySQL connection is unavailable."""
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    csv_path = os.path.join(base_dir, 'dataset', 'careers.csv')
    req_path = os.path.join(base_dir, 'dataset', 'career_skills.csv')

    careers = []
    if os.path.exists(csv_path):
        req_counts = {}
        pref_counts = {}
        if os.path.exists(req_path):
            with open(req_path, 'r', encoding='utf-8') as rf:
                r_reader = csv.DictReader(rf)
                for r in r_reader:
                    cname = r['career_name'].strip()
                    is_req = int(r.get('is_required', 1))
                    if is_req:
                        req_counts[cname] = req_counts.get(cname, 0) + 1
                    else:
                        pref_counts[cname] = pref_counts.get(cname, 0) + 1

        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                cname = row['career_name'].strip()
                try:
                    min_sal = float(row.get('min_salary', 60000))
                except (ValueError, TypeError):
                    min_sal = 60000.0

                try:
                    max_sal = float(row.get('max_salary', 120000))
                except (ValueError, TypeError):
                    max_sal = 120000.0

                try:
                    c_id = int(row.get('id', len(careers) + 1))
                except (ValueError, TypeError):
                    c_id = len(careers) + 1

                careers.append({
                    'id': c_id,
                    'career_name': cname,
                    'category': row['category'].strip(),
                    'short_description': row['short_description'].strip(),
                    'detailed_description': row['detailed_description'].strip(),
                    'education_requirement': row.get('education_requirement', '').strip(),
                    'experience_requirement': row.get('experience_requirement', '').strip(),
                    'min_salary': min_sal,
                    'max_salary': max_sal,
                    'demand_level': row.get('demand_level', 'High').strip(),
                    'growth_level': row.get('growth_level', 'Fast').strip(),
                    'is_active': 1,
                    'required_skill_count': req_counts.get(cname, 5),
                    'preferred_skill_count': pref_counts.get(cname, 0),
                    'total_skill_count': req_counts.get(cname, 5) + pref_counts.get(cname, 0)
                })
    return careers

def load_fallback_career_by_id(career_id):
    """Retrieves a single career record by ID from dataset/careers.csv."""
    all_c = load_fallback_careers()
    return next((c for c in all_c if c['id'] == int(career_id)), None)

def load_fallback_career_by_name(career_name):
    """Retrieves a single career record by name from dataset/careers.csv."""
    if not career_name:
        return None
    name_clean = career_name.strip().lower()
    all_c = load_fallback_careers()
    return next((c for c in all_c if c['career_name'].strip().lower() == name_clean), None)

def load_fallback_career_skills(career_name, requirement_type=None):
    """Reads dataset/career_skills.csv for specific career as fallback.
    
    Args:
        career_name: Target career role title.
        requirement_type: Optional filter: 'Required' (is_required=1), 'Preferred' (is_required=0), or None (all).
    """
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    req_path = os.path.join(base_dir, 'dataset', 'career_skills.csv')
    skills = []
    if os.path.exists(req_path):
        with open(req_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for idx, r in enumerate(reader, 1):
                if r['career_name'].strip().lower() == career_name.lower():
                    try:
                        imp = int(r.get('importance', 3))
                    except (ValueError, TypeError):
                        imp = 3
                    try:
                        yrs = int(r.get('recommended_years', 1))
                    except (ValueError, TypeError):
                        yrs = 1
                    try:
                        is_req = int(r.get('is_required', 1))
                    except (ValueError, TypeError):
                        is_req = 1

                    if requirement_type == 'Required' and is_req != 1:
                        continue
                    if requirement_type == 'Preferred' and is_req != 0:
                        continue

                    skills.append({
                        'id': idx,
                        'skill_id': idx,
                        'skill_name': r['skill_name'].strip(),
                        'skill_category': 'Technical',
                        'importance': imp,
                        'minimum_level': r.get('minimum_level', 'Intermediate').strip(),
                        'recommended_years': yrs,
                        'skill_type': r.get('skill_type', 'Technical').strip(),
                        'is_required': is_req,
                        'requirement_type': 'Required' if is_req else 'Preferred'
                    })
    return skills

"""
Recommendation Explanation Engine Module.
Generates personalized, data-driven qualitative explanations for career recommendations,
highlighting matched skill strengths, priority missing gaps, and presentation match labels.
"""

def get_match_label(score):
    """
    Returns presentation UI match label based on score (0.0 to 1.0).
    Note: These are UI labels only for candidate guidance.
    """
    if score >= 0.80:
        return "Excellent Match"
    elif score >= 0.65:
        return "Strong Match"
    elif score >= 0.50:
        return "Moderate Match"
    else:
        return "Developing Match"

def generate_recommendation_explanation(career_name, matched_skills, missing_skills, score):
    """
    Generates structured qualitative explanation dictionary from actual candidate skill data.
    """
    match_pct = round(score * 100.0, 1)
    label = get_match_label(score)

    matched_names = [s['skill_name'] if isinstance(s, dict) else str(s) for s in matched_skills]
    missing_names = [s['skill_name'] if isinstance(s, dict) else str(s) for s in missing_skills]

    # Sort missing skills by importance if available
    high_priority_gaps = []
    for s in missing_skills:
        if isinstance(s, dict):
            if s.get('importance', 3) >= 4:
                high_priority_gaps.append(s['skill_name'])
        else:
            high_priority_gaps.append(str(s))

    if not high_priority_gaps and missing_names:
        high_priority_gaps = missing_names[:3]

    # 1. Why this career matches
    if matched_names:
        top_str = ", ".join(matched_names[:4])
        why_text = f"{career_name} is a {label.lower()} ({match_pct}%) because your profile demonstrates key proficiency in {top_str}."
    else:
        why_text = f"{career_name} is a target career path ({match_pct}%), but requires building foundational skills."

    # 2. Matched Strengths
    strengths_text = ", ".join(matched_names) if matched_names else "No matching prerequisite skills found yet."

    # 3. Missing Gaps
    if high_priority_gaps:
        gaps_text = f"Priority skills to acquire: {', '.join(high_priority_gaps[:3])}."
    elif missing_names:
        gaps_text = f"Additional skills to develop: {', '.join(missing_names[:3])}."
    else:
        gaps_text = "100% skill coverage achieved! You meet all core prerequisites for this role."

    # 4. Next Step
    if high_priority_gaps:
        next_step_text = f"Focus on building proficiency in {high_priority_gaps[0]} through structured learning modules."
    elif missing_names:
        next_step_text = f"Explore learning resources for {missing_names[0]} to maximize your match alignment."
    else:
        next_step_text = "Review career role details and prepare for practical project applications."

    return {
        'match_label': label,
        'why': why_text,
        'strengths': matched_names,
        'strengths_summary': strengths_text,
        'gaps': missing_names,
        'priority_gaps': high_priority_gaps[:3],
        'gaps_summary': gaps_text,
        'next_step': next_step_text
    }

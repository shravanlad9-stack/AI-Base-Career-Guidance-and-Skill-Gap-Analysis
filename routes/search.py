from flask import Blueprint, render_template, request
from database.db import Database
from utils.career_fallback import load_fallback_careers
from utils.profile import get_all_available_skills

search_bp = Blueprint('search', __name__)

@search_bp.route('/search', methods=['GET'])
def global_search():
    """
    Global career taxonomy and skills search endpoint for navigation bar.
    """
    query = request.args.get('q', '').strip().lower()

    if not query:
        return render_template('search_results.html', query='', careers=[], skills=[])

    if Database.check_connection():
        careers = Database.get_all_careers(active_only=True, search=query)
    else:
        all_c = load_fallback_careers()
        careers = [
            c for c in all_c
            if query in c['career_name'].lower() or query in c['category'].lower() or query in c['short_description'].lower()
        ]

    all_skills = get_all_available_skills()
    matched_skills = [
        s for s in all_skills
        if query in s.get('skill_name', '').lower() or query in s.get('category', '').lower()
    ]

    return render_template(
        'search_results.html',
        query=request.args.get('q', '').strip(),
        careers=careers,
        skills=matched_skills
    )

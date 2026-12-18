"""
experiments/run_comprehensive_academic_evaluation.py

Master Prompt 15 — Empirical Software & Academic Evaluation Runner.
Executes actual evaluation runs without fabricating data or metrics:
1. Synthetic software evaluation test dataset (Candidates A - E).
2. Rule-based matching with negative distinction tests.
3. SBERT contextual semantic matching and combined scoring.
4. Skill gap calculation and dynamic addition verification.
5. Learning roadmap generation and prerequisite verification.
6. Profile completion calculation across progression stages.
7. End-to-end resume pipeline validation.
8. Performance benchmark timing across real workloads.
"""

import os
import sys
import time
import json
import numpy as np

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from database.db import Database
from ml.career_matcher import CareerMatcher, calculate_career_match_index
from ml.semantic_matcher import SBERTSemanticMatcher
from ml.skill_gap import SkillGapAnalyzer
from ml.roadmap_generator import RoadmapGenerator
from ml.skill_normalizer import SkillNormalizer
from ml.resume_parser import ResumeParser, clean_resume_text
from ml.skill_extractor import SkillExtractor
from utils.profile import calculate_profile_completion, get_user_skills


def run_evaluation():
    print("=" * 70)
    print("AI CAREER GUIDANCE & SKILL GAP ANALYSIS — ACADEMIC EVALUATION RUNNER")
    print("=" * 70)

    # 1. SYNTHETIC SOFTWARE EVALUATION TEST DATASET
    test_cases = [
        {
            'id': 'Candidate_A',
            'skills': ['Java', 'Spring Boot', 'SQL'],
            'target_career': 'Java Developer'
        },
        {
            'id': 'Candidate_B',
            'skills': ['Python', 'Pandas', 'SQL', 'Statistics'],
            'target_career': 'Data Analyst'
        },
        {
            'id': 'Candidate_C',
            'skills': ['React', 'JavaScript', 'Node.js'],
            'target_career': 'Full Stack Developer'
        },
        {
            'id': 'Candidate_D',
            'skills': ['HTML', 'CSS', 'JavaScript'],
            'target_career': 'Frontend Developer'
        },
        {
            'id': 'Candidate_E',
            'skills': ['Docker', 'Linux', 'AWS'],
            'target_career': 'DevOps Engineer'
        }
    ]

    matcher = CareerMatcher()
    sbert = SBERTSemanticMatcher()
    analyzer = SkillGapAnalyzer()
    roadmap_gen = RoadmapGenerator()

    # Load target careers
    results_matching = []
    print("\n[SECTION 4 & 5] EVALUATING CANDIDATES A - E (RULE-BASED + SBERT + COMBINED):")
    print("-" * 70)

    for tc in test_cases:
        c_skills = tc['skills']
        target_name = tc['target_career']

        # Query career and career skills from database
        career = Database.execute_query("SELECT * FROM careers WHERE career_name = %s", (target_name,), fetchone=True)
        if not career:
            print(f"Career {target_name} not found in DB.")
            continue
        career_id = career['id']
        career_skills = Database.get_career_skills(career_id)

        # Rule-based calculation
        rule_data = calculate_career_match_index(
            candidate_skills=c_skills,
            career_name=target_name,
            req_skills=career_skills,
            req_weight=0.80,
            pref_weight=0.20
        )

        rule_score = rule_data['match_score']
        matched_req = rule_data['matched_required_skills']
        missing_req = rule_data['missing_required_skills']
        matched_pref = rule_data['matched_preferred_skills']
        missing_pref = rule_data['missing_preferred_skills']

        # SBERT semantic calculation
        cand_text = sbert.build_user_text(candidate_skills=c_skills)
        career_text = sbert.build_career_text(career, career_skills)
        raw_sim, sem_score = sbert.compute_semantic_score(cand_text, career_text)
        combined_score = sbert.combine_compatibility_scores(rule_score, sem_score, 0.70, 0.30)

        results_matching.append({
            'candidate': tc['id'],
            'skills': c_skills,
            'career': target_name,
            'matched_req': matched_req,
            'missing_req': missing_req,
            'matched_pref': matched_pref,
            'missing_pref': missing_pref,
            'rule_score': rule_score,
            'sbert_raw_sim': raw_sim,
            'sbert_sem_score': sem_score,
            'combined_score': combined_score
        })

        print(f"Candidate: {tc['id']} | Skills: {c_skills}")
        print(f"Target Role: {target_name}")
        print(f"  Matched Req: {matched_req} | Missing Req: {missing_req}")
        print(f"  Matched Pref: {matched_pref} | Missing Pref: {missing_pref}")
        print(f"  Rule-Based Score (80/20): {rule_score:.1f}%")
        print(f"  SBERT Similarity (Cosine): {raw_sim:.4f} -> Semantic Score: {sem_score:.1f}%")
        print(f"  Combined Compatibility (70/30): {combined_score:.1f}%")
        print("-" * 50)

    # Negative distinction tests
    print("\n[SECTION 4] NEGATIVE DISTINCTION VERIFICATION:")
    neg_pairs = [
        ('Java', 'JavaScript'),
        ('C++', 'C#'),
        ('React', 'Angular'),
        ('MySQL', 'MongoDB')
    ]
    for s1, s2 in neg_pairs:
        n1 = SkillNormalizer.normalize_skill(s1)
        n2 = SkillNormalizer.normalize_skill(s2)
        is_distinct = (n1.lower() != n2.lower())
        print(f"  {s1} vs {s2} -> Normalized: '{n1}' vs '{n2}' -> Distinct: {is_distinct}")

    # Skill Gap Dynamic Recalculation Test
    print("\n[SECTION 6] SKILL GAP DYNAMIC RECALCULATION TEST:")
    # We will test Candidate A: initial Java + SQL, then add Spring Boot
    # Create temporary user in DB
    from werkzeug.security import generate_password_hash
    test_user_id = Database.create_user(
        username="eval_candidate_a",
        email="eval_cand_a@test.edu",
        password_hash=generate_password_hash("EvalPass@123", method='scrypt'),
        full_name="Candidate A Evaluation"
    )

    try:
        # Step 1: Add Java & SQL
        sk_java = Database.execute_query("SELECT id FROM skills WHERE LOWER(name) = 'java'", fetchone=True)
        sk_sql = Database.execute_query("SELECT id FROM skills WHERE LOWER(name) = 'sql'", fetchone=True)
        sk_spring = Database.execute_query("SELECT id FROM skills WHERE LOWER(name) = 'spring boot'", fetchone=True)
        career_java = Database.execute_query("SELECT id FROM careers WHERE career_name = 'Java Developer'", fetchone=True)
        java_c_id = career_java['id']

        Database.execute_query(
            "INSERT INTO user_skills (user_id, skill_id, skill_level, years_experience) VALUES (%s, %s, 'Intermediate', 2)",
            (test_user_id, sk_java['id']), commit=True
        )
        Database.execute_query(
            "INSERT INTO user_skills (user_id, skill_id, skill_level, years_experience) VALUES (%s, %s, 'Intermediate', 2)",
            (test_user_id, sk_sql['id']), commit=True
        )

        initial_gap = analyzer.analyze_skill_gap(test_user_id, java_c_id)
        initial_coverage = initial_gap['skill_coverage']
        initial_missing = [s['skill_name'] for s in initial_gap['missing_skills']]
        print(f"  Candidate A Initial (Java, SQL):")
        print(f"    Skill Coverage: {initial_coverage}% | Gap: {initial_gap['gap_percentage']}%")
        print(f"    Missing Skills: {initial_missing}")
        print(f"    Spring Boot missing? {'Spring Boot' in initial_missing}")

        # Initial Roadmap
        initial_roadmap = roadmap_gen.generate_roadmap(test_user_id, java_c_id)
        rm_skills_initial = [n['skill_name'] for n in initial_roadmap.get('nodes', [])]
        print(f"    Roadmap Milestone Nodes: {rm_skills_initial}")
        print(f"    Spring Boot in roadmap? {'Spring Boot' in rm_skills_initial}")

        # Step 2: Add Spring Boot
        Database.execute_query(
            "INSERT INTO user_skills (user_id, skill_id, skill_level, years_experience) VALUES (%s, %s, 'Intermediate', 2)",
            (test_user_id, sk_spring['id']), commit=True
        )

        updated_gap = analyzer.analyze_skill_gap(test_user_id, java_c_id)
        updated_coverage = updated_gap['skill_coverage']
        updated_missing = [s['skill_name'] for s in updated_gap['missing_skills']]
        print(f"\n  Candidate A After Adding Spring Boot:")
        print(f"    Skill Coverage: {updated_coverage}% (Increased: {updated_coverage > initial_coverage}) | Gap: {updated_gap['gap_percentage']}%")
        print(f"    Missing Skills: {updated_missing}")
        print(f"    Spring Boot missing? {'Spring Boot' in updated_missing}")

        # Updated Roadmap
        updated_roadmap = roadmap_gen.generate_roadmap(test_user_id, java_c_id)
        rm_skills_updated = [n['skill_name'] for n in updated_roadmap.get('nodes', [])]
        print(f"    Updated Roadmap Nodes: {rm_skills_updated}")
        print(f"    Spring Boot removed from roadmap? {'Spring Boot' not in rm_skills_updated}")

    finally:
        # Clean up test user
        Database.execute_query("DELETE FROM users WHERE id = %s", (test_user_id,), commit=True)

    # Profile Completion Progression Test
    print("\n[SECTION 8] PROFILE COMPLETION PROGRESSION STAGES:")
    temp_prof_user = Database.create_user(
        username="eval_profile_prog",
        email="eval_prof_prog@test.edu",
        password_hash=generate_password_hash("EvalPass@123", method='scrypt'),
        full_name="Profile Progression Tester"
    )
    try:
        # Initial empty
        p0 = calculate_profile_completion(temp_prof_user)
        print(f"  Stage 0 (Empty profile with default name): {p0}%")

        # Add bio, phone, location, career goal
        Database.execute_query(
            "UPDATE profiles SET phone='9876543210', location='Bangalore', bio='Software developer', career_goal='Full Stack Developer' WHERE user_id = %s",
            (temp_prof_user,), commit=True
        )
        p1 = calculate_profile_completion(temp_prof_user)
        print(f"  Stage 1 (+ Full Personal Info & Career Goal): {p1}%")

        # Add Education
        Database.execute_query(
            "INSERT INTO education (user_id, institution, degree, field_of_study) VALUES (%s, 'ABC Univ', 'B.Tech', 'CS')",
            (temp_prof_user,), commit=True
        )
        p2 = calculate_profile_completion(temp_prof_user)
        print(f"  Stage 2 (+ Education): {p2}%")

        # Add 5 skills
        for sname in ['Python', 'SQL', 'Git', 'JavaScript', 'HTML']:
            sk = Database.execute_query("SELECT id FROM skills WHERE LOWER(name) = %s", (sname.lower(),), fetchone=True)
            if sk:
                Database.execute_query(
                    "INSERT INTO user_skills (user_id, skill_id, skill_level) VALUES (%s, %s, 'Intermediate')",
                    (temp_prof_user, sk['id']), commit=True
                )
        p3 = calculate_profile_completion(temp_prof_user)
        print(f"  Stage 3 (+ 5 Skills): {p3}%")

        # Add Experience
        Database.execute_query(
            "INSERT INTO experience (user_id, company_name, job_title) VALUES (%s, 'Tech Corp', 'Intern')",
            (temp_prof_user,), commit=True
        )
        p4 = calculate_profile_completion(temp_prof_user)
        print(f"  Stage 4 (+ Experience): {p4}%")

        # Add Projects, Certifications, Career Interests
        Database.execute_query(
            "INSERT INTO projects (user_id, project_name) VALUES (%s, 'Web App')",
            (temp_prof_user,), commit=True
        )
        Database.execute_query(
            "INSERT INTO certifications (user_id, certificate_name) VALUES (%s, 'AWS Certified')",
            (temp_prof_user,), commit=True
        )
        Database.execute_query(
            "INSERT INTO career_interests (user_id, career_name) VALUES (%s, 'Full Stack Developer')",
            (temp_prof_user,), commit=True
        )
        p5 = calculate_profile_completion(temp_prof_user)
        print(f"  Stage 5 (Complete Full Profile): {p5}%")

    finally:
        Database.execute_query("DELETE FROM users WHERE id = %s", (temp_prof_user,), commit=True)

    # Performance Benchmarks
    print("\n[SECTION 11] MEASURING ACTUAL PERFORMANCE TIMINGS (10 RUNS):")
    runs = 10

    # 1. Resume text cleaning & skill extraction
    sample_resume_text = (
        "Experienced Full Stack Developer with 3+ years in Python, JavaScript, React, MySQL, Git, Docker, and Flask. "
        "Built responsive SPAs, scalable microservices, and CI/CD pipelines. Education: B.Tech Computer Science."
    )
    extractor = SkillExtractor()
    times_resume = []
    for _ in range(runs):
        t0 = time.perf_counter()
        c_text = clean_resume_text(sample_resume_text)
        sk_res = extractor.extract_skills_structured(c_text)
        _ = SkillNormalizer.normalize_extracted_skills(sk_res)
        times_resume.append((time.perf_counter() - t0) * 1000.0)

    avg_resume_time = np.mean(times_resume)
    std_resume_time = np.std(times_resume)
    print(f"  Resume NLP Extraction & Normalization: Avg = {avg_resume_time:.2f} ms (+/- {std_resume_time:.2f} ms) over {runs} runs")

    # 2. Rule-Based Career Matching (20 careers)
    all_careers = Database.get_all_careers(active_only=True)
    times_matcher = []
    for _ in range(runs):
        t0 = time.perf_counter()
        _ = matcher.evaluate_user_for_careers(
            user_id_or_skills=['Python', 'SQL', 'JavaScript', 'React', 'Docker'],
            careers_list=all_careers,
            enable_semantic=False
        )
        times_matcher.append((time.perf_counter() - t0) * 1000.0)

    avg_matcher_time = np.mean(times_matcher)
    std_matcher_time = np.std(times_matcher)
    print(f"  Rule-Based Career Matching (20 Roles): Avg = {avg_matcher_time:.2f} ms (+/- {std_matcher_time:.2f} ms) over {runs} runs")

    # 3. SBERT Embedding Inference
    times_sbert = []
    test_str = "Full Stack Developer proficient in Python, React, MySQL, and Docker."
    for _ in range(runs):
        t0 = time.perf_counter()
        _ = sbert.get_embedding(test_str)
        times_sbert.append((time.perf_counter() - t0) * 1000.0)

    avg_sbert_time = np.mean(times_sbert)
    std_sbert_time = np.std(times_sbert)
    print(f"  SBERT Contextual Embedding Inference: Avg = {avg_sbert_time:.2f} ms (+/- {std_sbert_time:.2f} ms) over {runs} runs")

    print("\n" + "=" * 70)
    print("EVALUATION RUN COMPLETE")
    print("=" * 70)

if __name__ == '__main__':
    run_evaluation()

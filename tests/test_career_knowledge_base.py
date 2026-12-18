import unittest
import os
import sys
import json

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import app
from database.db import Database
from ml.skills_data import TECHNICAL_SKILLS, PROFESSIONAL_SKILLS, get_all_skills_flat
from ml.skill_normalizer import SkillNormalizer
from utils.career_fallback import (
    load_fallback_careers, load_fallback_career_by_id,
    load_fallback_career_by_name, load_fallback_career_skills
)

class TestCareerKnowledgeBase(unittest.TestCase):
    """
    Test suite for Master Prompt 6 — Career Knowledge Base & Career Profile System.
    Validates structured career profiles, canonical skill references, required vs preferred
    skill partitioning, search/filtering, duplicate prevention, and admin CRUD compatibility.
    """

    def setUp(self):
        self.app = app
        self.app.config['TESTING'] = True
        self.app.config['WTF_CSRF_ENABLED'] = False
        self.client = self.app.test_client()

    # TEST 1: Load all careers
    def test_01_load_all_careers(self):
        """Verify all careers load successfully from backend and return structured fields."""
        if Database.check_connection():
            careers = Database.get_all_careers(active_only=True)
        else:
            careers = load_fallback_careers()

        self.assertIsInstance(careers, list)
        self.assertGreaterEqual(len(careers), 15, "Knowledge base must contain at least 15 core career profiles.")

        # Check required schema fields on every career record
        for c in careers:
            self.assertIn('id', c)
            self.assertIn('career_name', c)
            self.assertIn('category', c)
            self.assertIn('short_description', c)
            self.assertIn('demand_level', c)
            self.assertIn('growth_level', c)
            self.assertGreater(len(c['career_name'].strip()), 0)
            self.assertGreater(len(c['category'].strip()), 0)

        # Verify via web endpoint
        response = self.client.get('/careers')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Explore IT & Engineering Career Paths', response.data)

        # Verify via JSON API endpoint
        api_res = self.client.get('/api/careers')
        self.assertEqual(api_res.status_code, 200)
        data = json.loads(api_res.data)
        self.assertTrue(data['success'])
        self.assertGreaterEqual(data['count'], 15)

    # TEST 2: Open one career
    def test_02_open_single_career_details(self):
        """Verify single career details and structured skills load correctly."""
        if Database.check_connection():
            all_c = Database.get_all_careers(active_only=True)
            target = all_c[0]
            career_id = target['id']
            skills = Database.get_career_skills(career_id)
        else:
            all_c = load_fallback_careers()
            target = all_c[0]
            career_id = target['id']
            skills = load_fallback_career_skills(target['career_name'])

        self.assertIsNotNone(target)
        self.assertIsInstance(skills, list)
        self.assertGreater(len(skills), 0, "Career profile must have assigned skill requirements.")

        # Verify HTML view
        response = self.client.get(f'/career/{career_id}')
        self.assertEqual(response.status_code, 200)
        self.assertIn(target['career_name'].encode('utf-8'), response.data)
        self.assertIn(b'Required Skills', response.data)

        # Verify JSON API endpoint
        api_res = self.client.get(f'/api/careers/{career_id}')
        self.assertEqual(api_res.status_code, 200)
        data = json.loads(api_res.data)
        self.assertTrue(data['success'])
        self.assertEqual(data['career']['id'], career_id)
        self.assertIn('required_skills', data)
        self.assertIn('preferred_skills', data)

    # TEST 3: Verify all required skills exist in canonical skill knowledge base
    def test_03_required_skills_exist_in_canonical_ontology(self):
        """Verify every required skill in the career knowledge base is canonical and normalized."""
        all_canonical_skills = set(get_all_skills_flat())
        
        if Database.check_connection():
            careers = Database.get_all_careers(active_only=True)
            for c in careers:
                req_skills = Database.get_career_required_skills(c['id'])
                for s in req_skills:
                    sname = s['skill_name']
                    norm_item = SkillNormalizer.normalize_skill_item(sname)
                    self.assertTrue(
                        sname in all_canonical_skills or norm_item.get('is_known'),
                        f"Required skill '{sname}' for career '{c['career_name']}' is not in canonical ontology."
                    )
        else:
            all_careers = load_fallback_careers()
            for c in all_careers:
                req_skills = load_fallback_career_skills(c['career_name'], requirement_type='Required')
                for s in req_skills:
                    sname = s['skill_name']
                    norm_item = SkillNormalizer.normalize_skill_item(sname)
                    self.assertTrue(
                        sname in all_canonical_skills or norm_item.get('is_known'),
                        f"Required skill '{sname}' for career '{c['career_name']}' is not in canonical ontology."
                    )

    # TEST 4: Verify preferred skills exist in canonical skill knowledge base
    def test_04_preferred_skills_exist_in_canonical_ontology(self):
        """Verify every preferred skill in the career knowledge base is canonical and normalized."""
        all_canonical_skills = set(get_all_skills_flat())
        
        if Database.check_connection():
            careers = Database.get_all_careers(active_only=True)
            for c in careers:
                pref_skills = Database.get_career_preferred_skills(c['id'])
                for s in pref_skills:
                    sname = s['skill_name']
                    norm_item = SkillNormalizer.normalize_skill_item(sname)
                    self.assertTrue(
                        sname in all_canonical_skills or norm_item.get('is_known'),
                        f"Preferred skill '{sname}' for career '{c['career_name']}' is not in canonical ontology."
                    )
        else:
            all_careers = load_fallback_careers()
            for c in all_careers:
                pref_skills = load_fallback_career_skills(c['career_name'], requirement_type='Preferred')
                for s in pref_skills:
                    sname = s['skill_name']
                    norm_item = SkillNormalizer.normalize_skill_item(sname)
                    self.assertTrue(
                        sname in all_canonical_skills or norm_item.get('is_known'),
                        f"Preferred skill '{sname}' for career '{c['career_name']}' is not in canonical ontology."
                    )

    # TEST 5: Search for "Java"
    def test_05_search_by_keyword_java(self):
        """Verify searching for 'Java' returns Java Developer and relevant software engineering roles."""
        response = self.client.get('/careers?q=Java')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Java Developer', response.data)

        # Verify via API search
        api_res = self.client.get('/api/careers?q=Java')
        self.assertEqual(api_res.status_code, 200)
        data = json.loads(api_res.data)
        self.assertTrue(data['success'])
        matched_names = [c['career_name'] for c in data['careers']]
        self.assertIn('Java Developer', matched_names)

    # TEST 6: Search by category
    def test_06_search_by_category(self):
        """Verify category filtering isolates roles matching the selected domain."""
        target_cat = 'Software Development'
        response = self.client.get(f'/careers?category={target_cat}')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Python Developer', response.data)

        # Verify via API category filter
        api_res = self.client.get(f'/api/careers?category={target_cat}')
        self.assertEqual(api_res.status_code, 200)
        data = json.loads(api_res.data)
        self.assertTrue(data['success'])
        for c in data['careers']:
            self.assertEqual(c['category'], target_cat)

    # TEST 7: Attempt to create a duplicate career
    def test_07_prevent_duplicate_career_creation(self):
        """Verify system safely prevents duplicate careers with case-insensitive collision detection."""
        if Database.check_connection():
            # 'Java Developer' exists; check that duplicate creation is rejected
            dup_id = Database.create_career(
                career_name="java developer",  # lowercase duplicate
                category="Software Development",
                short_description="Duplicate test role."
            )
            self.assertIsNone(dup_id, "Database.create_career must reject duplicate career names.")

            # Same for mixed case
            dup_id2 = Database.create_career(
                career_name="JAVA DEVELOPER",
                category="Software Development",
                short_description="Duplicate test role."
            )
            self.assertIsNone(dup_id2, "Database.create_career must reject duplicate career names.")
        else:
            existing = load_fallback_career_by_name("java developer")
            self.assertIsNotNone(existing)
            self.assertEqual(existing['career_name'], 'Java Developer')

    # TEST 8: Refresh career page / repeated queries
    def test_08_career_data_persists_across_queries(self):
        """Verify career knowledge base remains persistent and deterministic across repeated requests."""
        res1 = self.client.get('/api/careers')
        res2 = self.client.get('/api/careers')
        self.assertEqual(res1.status_code, 200)
        self.assertEqual(res2.status_code, 200)
        data1 = json.loads(res1.data)
        data2 = json.loads(res2.data)
        self.assertEqual(data1['count'], data2['count'])
        self.assertEqual([c['id'] for c in data1['careers']], [c['id'] for c in data2['careers']])

    # TEST 9: Cross-user accessibility
    def test_09_cross_user_knowledge_base_access(self):
        """Verify public career knowledge base is accessible to unauthenticated guests and standard students."""
        # Unauthenticated access to catalog
        res_guest = self.client.get('/careers')
        self.assertEqual(res_guest.status_code, 200)
        self.assertIn(b'Explore IT & Engineering Career Paths', res_guest.data)

        # Authenticated student access
        with self.client.session_transaction() as sess:
            sess['user_id'] = 1
            sess['username'] = 'teststudent'
            sess['user_role'] = 'student'

        res_student = self.client.get('/careers')
        self.assertEqual(res_student.status_code, 200)
        self.assertIn(b'Explore IT & Engineering Career Paths', res_student.data)

        # Student attempting to access admin career management must be blocked (403 Forbidden)
        res_admin_manage = self.client.get('/admin/careers')
        self.assertEqual(res_admin_manage.status_code, 403)

    # TEST 10: Admin career CRUD operations
    def test_10_admin_career_crud_operations(self):
        """Verify admin CRUD operations function without modifying user profile data."""
        with self.client.session_transaction() as sess:
            sess['user_id'] = 999
            sess['username'] = 'admin_tester'
            sess['user_role'] = 'admin'

        # Admin can access career management
        res = self.client.get('/admin/careers')
        self.assertEqual(res.status_code, 200)

        # Admin duplicate submission rejected
        res_dup = self.client.post('/admin/careers/add', data={
            'career_name': 'Java Developer',
            'category': 'Software Development',
            'short_description': 'Duplicate test'
        }, follow_redirects=True)
        self.assertIn(b'already exists', res_dup.data)

        # Admin skill assignment route accessible
        if Database.check_connection():
            career = Database.get_career_by_name('Python Developer')
            if career:
                res_skills = self.client.get(f'/admin/careers/{career["id"]}/skills')
                self.assertEqual(res_skills.status_code, 200)


if __name__ == '__main__':
    unittest.main()

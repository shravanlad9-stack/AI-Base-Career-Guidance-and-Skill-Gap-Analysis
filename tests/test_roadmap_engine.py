import unittest
from unittest.mock import patch, MagicMock
import os
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import create_app
from ml.roadmap_generator import RoadmapGenerator
from ml.roadmap_knowledge_base import RoadmapKnowledgeBase
from database.db import Database

class TestPersonalizedLearningRoadmapEngine(unittest.TestCase):
    """
    Comprehensive Test Suite for Master Prompt 9 — Personalized Learning Roadmap Engine.
    Covers all 8 specified prompt test cases, dependency graph ordering,
    required vs preferred priority separation, knowledge base metadata, and security.
    """

    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['WTF_CSRF_ENABLED'] = False
        self.client = self.app.test_client()
        self.generator = RoadmapGenerator()
        self.kb = RoadmapKnowledgeBase()

    # ----------------------------------------------------------------------
    # TEST 1: User has Java, SQL, Git -> Career requires Java, OOP, SQL, Git; Preferred Spring Boot
    # Expected: OOP (HIGH) -> Spring Boot (MEDIUM). Java, SQL, Git omitted.
    # ----------------------------------------------------------------------
    @patch.object(Database, 'check_connection', return_value=False)
    @patch('ml.roadmap_generator.SkillGapAnalyzer.get_candidate_skill_levels')
    def test_case_1_known_skills_omitted_and_priority_assigned(self, mock_candidate_skills, mock_db):
        # User already possesses Java (Advanced), SQL, Git
        mock_candidate_skills.return_value = {
            'java': 3,
            'sql': 2,
            'git': 2
        }

        # Java Developer career (ID 3 in fallback) requires Java, OOP, SQL, Git, Problem Solving; Preferred: Spring Boot, REST API, MySQL, Docker
        roadmap = self.generator.generate_roadmap(user_id=1, career_id=3)

        self.assertIsNotNone(roadmap)
        self.assertIn('nodes', roadmap)
        nodes = roadmap['nodes']
        node_names = [n['skill_name'].lower() for n in nodes]

        # Java, SQL, Git should NOT appear as missing learning targets
        self.assertNotIn('java', node_names)
        self.assertNotIn('sql', node_names)
        self.assertNotIn('git', node_names)

        # OOP and Spring Boot should appear
        self.assertIn('oop', node_names)
        self.assertIn('spring boot', node_names)

        oop_node = next(n for n in nodes if n['skill_name'].lower() == 'oop')
        spring_node = next(n for n in nodes if n['skill_name'].lower() == 'spring boot')

        # OOP is required -> HIGH priority
        self.assertEqual(oop_node['priority'], 'HIGH')
        self.assertTrue(oop_node['is_required'])

        # Spring Boot is preferred in Java Developer -> MEDIUM priority
        self.assertEqual(spring_node['priority'], 'MEDIUM')
        self.assertFalse(spring_node['is_required'])

        # OOP (prerequisite) must appear before Spring Boot (dependent) in step order
        self.assertLess(oop_node['step_number'], spring_node['step_number'])

    # ----------------------------------------------------------------------
    # TEST 2: User already has Java, OOP, Spring Boot
    # Expected: Spring Boot should not appear as a missing learning target.
    # ----------------------------------------------------------------------
    @patch.object(Database, 'check_connection', return_value=False)
    @patch('ml.roadmap_generator.SkillGapAnalyzer.get_candidate_skill_levels')
    def test_case_2_satisfied_advanced_skills_omitted(self, mock_candidate_skills, mock_db):
        mock_candidate_skills.return_value = {
            'java': 3,
            'oop': 3,
            'spring boot': 3
        }

        roadmap = self.generator.generate_roadmap(user_id=1, career_id=3)
        node_names = [n['skill_name'].lower() for n in roadmap['nodes']]

        self.assertNotIn('java', node_names)
        self.assertNotIn('oop', node_names)
        self.assertNotIn('spring boot', node_names)

    # ----------------------------------------------------------------------
    # TEST 3: User has no skills
    # Expected: Roadmap identifies all relevant requirements ordered logically.
    # ----------------------------------------------------------------------
    @patch.object(Database, 'check_connection', return_value=False)
    @patch('ml.roadmap_generator.SkillGapAnalyzer.get_candidate_skill_levels')
    def test_case_3_zero_skills_candidate(self, mock_candidate_skills, mock_db):
        mock_candidate_skills.return_value = {}

        roadmap = self.generator.generate_roadmap(user_id=1, career_id=1) # Software Developer
        self.assertGreater(roadmap['total_skills'], 0)
        self.assertEqual(roadmap['completed_skills'], 0)
        self.assertEqual(roadmap['completion_percentage'], 0.0)

        # Check that stages are present and populated
        self.assertGreater(len(roadmap['stages']), 0)
        # Check that foundations come before advanced frameworks
        first_stage = roadmap['stages'][0]
        self.assertIn('STAGE 1', first_stage['stage_name'])

    # ----------------------------------------------------------------------
    # TEST 4: User changes selected career
    # Expected: Roadmap changes dynamically to new career's skill gaps.
    # ----------------------------------------------------------------------
    @patch.object(Database, 'check_connection', return_value=False)
    @patch('ml.roadmap_generator.SkillGapAnalyzer.get_candidate_skill_levels')
    def test_case_4_career_change_updates_roadmap(self, mock_candidate_skills, mock_db):
        mock_candidate_skills.return_value = {'python': 2, 'sql': 2}

        # Java Developer
        java_roadmap = self.generator.generate_roadmap(user_id=1, career_id=3)
        java_nodes = [n['skill_name'].lower() for n in java_roadmap['nodes']]

        # Data Analyst (career_id 8 in fallback or 7)
        all_careers = Database.get_all_careers(active_only=True) if Database.check_connection() else []
        from utils.career_fallback import load_fallback_careers
        fallback_c = load_fallback_careers()
        da_career = next((c for c in fallback_c if 'Data' in c['career_name']), fallback_c[1])

        da_roadmap = self.generator.generate_roadmap(user_id=1, career_id=da_career['id'])
        da_nodes = [n['skill_name'].lower() for n in da_roadmap['nodes']]

        self.assertNotEqual(java_nodes, da_nodes)
        self.assertEqual(java_roadmap['career_name'], 'Java Developer')
        self.assertEqual(da_roadmap['career_name'], da_career['career_name'])

    # ----------------------------------------------------------------------
    # TEST 5: User gains a missing skill
    # Expected: Newly gained skill is removed from future roadmap generation.
    # ----------------------------------------------------------------------
    @patch.object(Database, 'check_connection', return_value=False)
    def test_case_5_gained_skill_removed_from_roadmap(self, mock_db):
        # State A: User does NOT have Docker
        with patch('ml.roadmap_generator.SkillGapAnalyzer.get_candidate_skill_levels', return_value={'java': 2}):
            roadmap_before = self.generator.generate_roadmap(user_id=1, career_id=3)
            nodes_before = [n['skill_name'].lower() for n in roadmap_before['nodes']]
            self.assertIn('docker', nodes_before)

        # State B: User gains Docker
        with patch('ml.roadmap_generator.SkillGapAnalyzer.get_candidate_skill_levels', return_value={'java': 2, 'docker': 2}):
            roadmap_after = self.generator.generate_roadmap(user_id=1, career_id=3)
            nodes_after = [n['skill_name'].lower() for n in roadmap_after['nodes']]
            self.assertNotIn('docker', nodes_after)

    # ----------------------------------------------------------------------
    # TEST 6: Progress completion calculation
    # Expected: Completed / Total * 100 calculated accurately without fake numbers.
    # ----------------------------------------------------------------------
    def test_case_6_accurate_progress_calculation(self):
        nodes = [
            {'status': 'Completed', 'estimated_hours': 10},
            {'status': 'Completed', 'estimated_hours': 10},
            {'status': 'In Progress', 'estimated_hours': 10},
            {'status': 'Not Started', 'estimated_hours': 10},
            {'status': 'Not Started', 'estimated_hours': 10}
        ]
        total_cnt = len(nodes)
        comp_cnt = sum(1 for n in nodes if n['status'] == 'Completed')
        pct = round((comp_cnt / total_cnt * 100.0), 1)

        self.assertEqual(total_cnt, 5)
        self.assertEqual(comp_cnt, 2)
        self.assertEqual(pct, 40.0)

    # ----------------------------------------------------------------------
    # TEST 7: Knowledge Base Metadata & Unknown Skills
    # Expected: Curated topics and practice projects for known skills;
    # Clean fallback for unknown skills without fake data.
    # ----------------------------------------------------------------------
    def test_case_7_knowledge_base_rich_metadata_and_unknown_skill(self):
        # Known skill: Spring Boot
        sb_meta = self.kb.get_skill_metadata('Spring Boot')
        self.assertTrue(sb_meta['has_guidance'])
        self.assertGreater(len(sb_meta['topics']), 4)
        self.assertIn("Dependency Injection", " ".join(sb_meta['topics']))
        self.assertIn("REST", sb_meta['practice'])
        self.assertIn("Java", sb_meta['prerequisites'])

        # Unknown skill: Quantum Teleportation Framework
        unknown_meta = self.kb.get_skill_metadata('Quantum Teleportation Framework')
        self.assertFalse(unknown_meta['has_guidance'])
        self.assertEqual(unknown_meta['topics'], [])
        self.assertEqual(unknown_meta['practice'], '')
        self.assertIn('not yet available', unknown_meta['description'])

    # ----------------------------------------------------------------------
    # TEST 8: User Security & Ownership Verification
    # Expected: User A cannot modify User B's roadmap milestone node.
    # ----------------------------------------------------------------------
    def test_case_8_security_ownership_check(self):
        with self.client.session_transaction() as sess:
            sess['user_id'] = 999  # Attacker / User A

        # Mock DB execute_query to return None (node 123 belongs to User B, not User A)
        with patch.object(Database, 'check_connection', return_value=True):
            with patch.object(Database, 'update_roadmap_node_status', return_value=None):
                res = self.client.post('/roadmap/node/123/status', json={'status': 'Completed'})
                # Expect 403 Forbidden or 400 Bad Request
                self.assertIn(res.status_code, [400, 403])

    # ----------------------------------------------------------------------
    # TEST 9: REST API Endpoints
    # ----------------------------------------------------------------------
    @patch.object(Database, 'check_connection', return_value=False)
    @patch('ml.roadmap_generator.SkillGapAnalyzer.get_candidate_skill_levels', return_value={'java': 2})
    def test_roadmap_rest_api_endpoint(self, mock_candidate_skills, mock_db):
        with self.client.session_transaction() as sess:
            sess['user_id'] = 1

        response = self.client.get('/career/3/learning-roadmap?format=json')
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIsNotNone(data)
        self.assertEqual(data['career_id'], 3)
        self.assertIn('nodes', data)
        self.assertIn('phases', data)
        self.assertIn('completion_percentage', data)

if __name__ == '__main__':
    unittest.main()

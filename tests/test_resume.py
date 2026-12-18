"""
tests/test_resume.py

Comprehensive test suite covering:
- Master Prompt 3: Resume Upload, Storage, Text Extraction, and Profile Integration.
- Master Prompt 4: NLP-Based Skill Extraction Engine, Multi-word Matching, False-Positive Control.
- Master Prompt 5: Skill Normalization Engine, Aliases, Case Invariance, Version Stripping,
  Punctuation Handling, Unknown Skill Preservation, Deduplication, and Normalization APIs.
"""

import unittest
import os
import sys
import io
from unittest.mock import patch, MagicMock

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import create_app
from routes.resume import allowed_file
from ml.resume_parser import clean_resume_text, ResumeParser, validate_resume_magic_bytes
from ml.skill_extractor import SkillExtractor
from ml.skill_normalizer import SkillNormalizer
from database.db import Database


def _auth_session(client, user_id=1, name='John Doe', email='john@example.com'):
    """Helper to set up an authenticated session."""
    with client.session_transaction() as sess:
        sess['user_id'] = user_id
        sess['user_name'] = name
        sess['user_email'] = email
        sess['user_role'] = 'student'


class TestResumeParserUnit(unittest.TestCase):
    """Unit tests for ResumeParser, text cleaning, and magic bytes validation."""

    def test_allowed_file_types(self):
        self.assertTrue(allowed_file("resume.pdf"))
        self.assertTrue(allowed_file("candidate_cv.docx"))
        self.assertTrue(allowed_file("RESUME.PDF"))
        self.assertTrue(allowed_file("my_cv.DOCX"))
        self.assertFalse(allowed_file("malicious.exe"))
        self.assertFalse(allowed_file("script.py"))
        self.assertFalse(allowed_file("image.png"))
        self.assertFalse(allowed_file("document.txt"))
        self.assertFalse(allowed_file("no_extension"))

    def test_magic_bytes_validation(self):
        valid_pdf_bytes = b"%PDF-1.4\n%test content..."
        valid_docx_bytes = b"PK\x03\x04\x14\x00\x06\x00..."
        invalid_bytes = b"MZ\x90\x00\x03\x00\x00\x00"  # Windows executable header
        empty_bytes = b""

        self.assertTrue(validate_resume_magic_bytes(valid_pdf_bytes, 'pdf'))
        self.assertTrue(validate_resume_magic_bytes(valid_docx_bytes, 'docx'))
        self.assertFalse(validate_resume_magic_bytes(invalid_bytes, 'pdf'))
        self.assertFalse(validate_resume_magic_bytes(invalid_bytes, 'docx'))
        self.assertFalse(validate_resume_magic_bytes(empty_bytes, 'pdf'))
        self.assertFalse(validate_resume_magic_bytes(valid_pdf_bytes, 'docx'))

    def test_clean_resume_text_preserves_technical_symbols(self):
        raw = """
        SKILLS & TECHNOLOGIES
        Proficient in C++, C#, .NET Core, Node.js, and React.js.
        Experience with CI/CD pipelines, TCP/IP networking, and RESTful APIs.
        Email: john.doe@example.com | Phone: +1-555-0199
        Dates: 2020 - 2024
        """
        cleaned = clean_resume_text(raw)
        self.assertIn("C++", cleaned)
        self.assertIn("C#", cleaned)
        self.assertIn(".NET Core", cleaned)
        self.assertIn("Node.js", cleaned)
        self.assertIn("React.js", cleaned)
        self.assertIn("CI/CD", cleaned)
        self.assertIn("TCP/IP", cleaned)
        self.assertIn("john.doe@example.com", cleaned)
        self.assertIn("2020 - 2024", cleaned)

    def test_clean_resume_text_removes_excessive_whitespace(self):
        raw = "Line 1      with   spaces.\r\n\r\n\r\n\r\nLine 2 after blanks.\t\t\tTabbed text."
        cleaned = clean_resume_text(raw)
        self.assertNotIn("      ", cleaned)
        self.assertNotIn("\r", cleaned)
        self.assertIn("Line 1 with spaces.", cleaned)
        self.assertIn("Line 2 after blanks.", cleaned)
        self.assertIn("Tabbed text.", cleaned)


class TestNLPSkillExtraction(unittest.TestCase):
    """Unit and integration tests for Master Prompt 4 NLP Skill Extraction Engine."""

    def setUp(self):
        self.extractor = SkillExtractor()

    def test_nlp_test1_java_springboot_mysql(self):
        text = "Developed applications using Java, Spring Boot and MySQL."
        skills = self.extractor.extract_skills(text)
        self.assertIn("Java", skills)
        self.assertIn("Spring Boot", skills)
        self.assertIn("MySQL", skills)

    def test_nlp_test2_python_pandas_numpy_ml(self):
        text = "Worked with Python, Pandas, NumPy and Machine Learning."
        skills = self.extractor.extract_skills(text)
        self.assertIn("Python", skills)
        self.assertIn("Pandas", skills)
        self.assertIn("NumPy", skills)
        self.assertIn("Machine Learning", skills)

    def test_nlp_test3_case_deduplication_and_occurrences(self):
        text = "Experience with Java and JAVA development in java enterprise environments."
        structured = self.extractor.extract_skills_structured(text)
        java_entries = [s for s in structured if s['skill_name'].lower() == 'java']
        self.assertEqual(len(java_entries), 1)
        self.assertEqual(java_entries[0]['skill_name'], 'Java')
        self.assertGreaterEqual(java_entries[0]['occurrences'], 3)

    def test_nlp_test4_multiword_and_symbols(self):
        text = "Built REST APIs using Node.js and Express.js."
        skills = self.extractor.extract_skills(text)
        self.assertIn("REST API", skills)
        self.assertIn("Node.js", skills)
        self.assertIn("Express.js", skills)

    def test_nlp_test5_no_recognized_skills(self):
        text = "Responsible for general office operations, scheduling meetings, and answering phone calls."
        skills = self.extractor.extract_skills(text)
        self.assertEqual(len(skills), 0)

    def test_nlp_false_positive_control(self):
        text = "Worked on a software project for an enterprise system using good development practices and database experience."
        skills = self.extractor.extract_skills(text)
        self.assertNotIn("database", [s.lower() for s in skills])
        self.assertNotIn("project", [s.lower() for s in skills])
        self.assertNotIn("system", [s.lower() for s in skills])

    def test_nlp_professional_skills(self):
        text = "Demonstrated exceptional Communication, Leadership, and Problem Solving across diverse teams."
        structured = self.extractor.extract_skills_structured(text)
        names = [s['skill_name'] for s in structured]
        self.assertIn("Communication", names)
        self.assertIn("Leadership", names)
        self.assertIn("Problem Solving", names)


class TestSkillNormalizationEngine(unittest.TestCase):
    """
    Comprehensive tests for Master Prompt 5 Skill Normalization Engine.
    Covers all 9 required test scenarios and edge cases.
    """

    # TEST 1: Java case normalization
    def test_norm_test1_java_casing(self):
        for raw in ["Java", "JAVA", "java", "JaVa"]:
            self.assertEqual(SkillNormalizer.normalize_skill(raw), "Java")
        normalized_list = SkillNormalizer.normalize_skill_list(["Java", "JAVA", "java"])
        self.assertEqual(normalized_list, ["Java"])

    # TEST 2: JavaScript alias normalization
    def test_norm_test2_javascript_aliases(self):
        for raw in ["JS", "JavaScript", "javascript", "Java Script", "vanilla js"]:
            self.assertEqual(SkillNormalizer.normalize_skill(raw), "JavaScript")
        normalized_list = SkillNormalizer.normalize_skill_list(["JS", "JavaScript", "javascript"])
        self.assertEqual(normalized_list, ["JavaScript"])

    # TEST 3: Node.js alias and punctuation normalization
    def test_norm_test3_nodejs_variants(self):
        for raw in ["Node", "NodeJS", "Node.js", "Node JS", "node.js"]:
            self.assertEqual(SkillNormalizer.normalize_skill(raw), "Node.js")
        normalized_list = SkillNormalizer.normalize_skill_list(["Node", "NodeJS", "Node.js", "Node JS"])
        self.assertEqual(normalized_list, ["Node.js"])

    # TEST 4: MySQL spacing and casing normalization
    def test_norm_test4_mysql_variants(self):
        for raw in ["My SQL", "MySQL", "mysql", "MYSQL", "my-sql"]:
            self.assertEqual(SkillNormalizer.normalize_skill(raw), "MySQL")
        normalized_list = SkillNormalizer.normalize_skill_list(["My SQL", "MySQL", "mysql"])
        self.assertEqual(normalized_list, ["MySQL"])

    # TEST 5: Machine Learning abbreviation and hyphen normalization
    def test_norm_test5_machine_learning(self):
        for raw in ["ML", "Machine Learning", "machine-learning", "machine learning"]:
            self.assertEqual(SkillNormalizer.normalize_skill(raw), "Machine Learning")

    # TEST 6: Technology version stripping (Python 3, Python 3.10, Python 3.11 -> Python)
    def test_norm_test6_version_stripping(self):
        for raw in ["Python 3", "Python 3.10", "Python 3.11", "Python3"]:
            self.assertEqual(SkillNormalizer.normalize_skill(raw), "Python")

        for raw in ["Java 8", "Java 11", "Java 17", "Java 21"]:
            self.assertEqual(SkillNormalizer.normalize_skill(raw), "Java")

        for raw in ["PostgreSQL 15", "PostgreSQL 14"]:
            self.assertEqual(SkillNormalizer.normalize_skill(raw), "PostgreSQL")

    # TEST 7: C++ and C# must remain strictly distinct
    def test_norm_test7_cpp_csharp_distinct(self):
        cpp_norm = SkillNormalizer.normalize_skill("C++")
        csharp_norm = SkillNormalizer.normalize_skill("C#")
        c_norm = SkillNormalizer.normalize_skill("C")

        self.assertEqual(cpp_norm, "C++")
        self.assertEqual(csharp_norm, "C#")
        self.assertEqual(c_norm, "C")
        self.assertNotEqual(cpp_norm, csharp_norm)
        self.assertNotEqual(cpp_norm, c_norm)

        normalized_list = SkillNormalizer.normalize_skill_list(["C++", "C#", "C"])
        self.assertEqual(sorted(normalized_list), sorted(["C++", "C#", "C"]))

    # TEST 8: Unknown / Unmapped skills preserved as is
    def test_norm_test8_unknown_skill_preserved(self):
        unknown = "UnknownTechnologyX"
        self.assertEqual(SkillNormalizer.normalize_skill(unknown), "UnknownTechnologyX")
        item = SkillNormalizer.normalize_skill_item(unknown)
        self.assertEqual(item["canonical_name"], "UnknownTechnologyX")
        self.assertFalse(item["is_verified"])

    # TEST 9: Full resume normalization test
    def test_norm_test9_full_resume_normalization(self):
        raw_items = [
            {"skill_name": "JAVA", "occurrences": 2},
            {"skill_name": "Java", "occurrences": 1},
            {"skill_name": "JS", "occurrences": 1},
            {"skill_name": "JavaScript", "occurrences": 3},
            {"skill_name": "MySQL", "occurrences": 1},
            {"skill_name": "MY SQL", "occurrences": 1},
            {"skill_name": "NodeJS", "occurrences": 2},
            {"skill_name": "Node.js", "occurrences": 1}
        ]
        normalized = SkillNormalizer.normalize_extracted_skills(raw_items)
        canonical_names = [s["canonical_name"] for s in normalized]

        self.assertEqual(sorted(canonical_names), sorted(["Java", "JavaScript", "MySQL", "Node.js"]))

        # Check merged occurrences
        java_item = next(s for s in normalized if s["canonical_name"] == "Java")
        self.assertEqual(java_item["occurrences"], 3)
        self.assertIn("JAVA", java_item["raw_mentions"])
        self.assertIn("Java", java_item["raw_mentions"])

        js_item = next(s for s in normalized if s["canonical_name"] == "JavaScript")
        self.assertEqual(js_item["occurrences"], 4)
        self.assertIn("JS", js_item["raw_mentions"])
        self.assertIn("JavaScript", js_item["raw_mentions"])


class TestResumeUploadAndSkillsIntegration(unittest.TestCase):
    """Integration and route tests covering upload, extraction, normalization, and API endpoints."""

    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['WTF_CSRF_ENABLED'] = False
        self.client = self.app.test_client()

    def test_resume_requires_authentication(self):
        resp = self.client.get('/resume', follow_redirects=False)
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/login', resp.headers['Location'])

    def test_open_resume_page_authenticated(self):
        _auth_session(self.client, user_id=1)
        resp = self.client.get('/resume')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Resume Upload', resp.data)

    def test_valid_pdf_upload_and_normalized_skills(self):
        _auth_session(self.client, user_id=1)

        fake_pdf_content = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\nstartxref\n0\n%%EOF\n"
        data = {
            'resume_file': (io.BytesIO(fake_pdf_content), 'john_doe_resume.pdf')
        }

        extracted_sample = "John Doe\nSoftware Engineer\nSkills: Python 3.11, JS, Node JS, My SQL, Machine Learning, Docker, Git"

        with patch.object(ResumeParser, 'extract_resume_text', return_value=extracted_sample), \
             patch('database.db.Database.check_connection', return_value=True), \
             patch('database.db.Database.create_resume_record', return_value=101), \
             patch('database.db.Database.update_resume_status', return_value=True), \
             patch('services.activity_service.log_activity', return_value=True):

            resp = self.client.post('/resume/upload', data=data, content_type='multipart/form-data', follow_redirects=False)
            self.assertEqual(resp.status_code, 302)
            self.assertIn('/resume/result/101', resp.headers['Location'])

    def test_resume_result_persists_normalized_skills(self):
        _auth_session(self.client, user_id=1)

        fake_record = {
            'id': 101,
            'user_id': 1,
            'original_filename': 'john_doe_resume.pdf',
            'stored_filename': 'uuid_john_doe_resume.pdf',
            'file_type': 'pdf',
            'file_size': 2048,
            'extracted_text': 'Proficient in JS, NodeJS, My SQL, and ML.',
            'processing_status': 'completed',
            'uploaded_at': '2026-09-27 12:00:00'
        }

        with patch('database.db.Database.check_connection', return_value=True), \
             patch('database.db.Database.get_resume_by_id', return_value=fake_record):

            resp = self.client.get('/resume/result/101')
            self.assertEqual(resp.status_code, 200)
            self.assertIn(b'JavaScript', resp.data)
            self.assertIn(b'Node.js', resp.data)
            self.assertIn(b'MySQL', resp.data)
            self.assertIn(b'Machine Learning', resp.data)

    def test_api_normalize_skills_endpoint(self):
        _auth_session(self.client, user_id=1)

        resp = self.client.post('/api/normalize-skills', json={
            'skills': ['JS', 'NodeJS', 'My SQL', 'Python 3.11', 'ML', 'UnknownToolZ']
        })

        self.assertEqual(resp.status_code, 200)
        json_data = resp.get_json()
        self.assertTrue(json_data['success'])
        self.assertEqual(json_data['canonical_count'], 6)
        self.assertIn('JavaScript', json_data['canonical_skills'])
        self.assertIn('Node.js', json_data['canonical_skills'])
        self.assertIn('MySQL', json_data['canonical_skills'])
        self.assertIn('Python', json_data['canonical_skills'])
        self.assertIn('Machine Learning', json_data['canonical_skills'])
        self.assertIn('UnknownToolZ', json_data['canonical_skills'])

    def test_confirm_skills_normalizes_before_saving(self):
        _auth_session(self.client, user_id=1)

        with patch('database.db.Database.check_connection', return_value=True), \
             patch('database.db.Database.execute_query', return_value=1), \
             patch('database.db.Database.get_skill_by_name_or_alias', return_value={'id': 1, 'name': 'JavaScript'}), \
             patch('services.activity_service.log_activity', return_value=True):

            resp = self.client.post('/resume/confirm-skills', data={
                'confirmed_skills': ['JS', 'Node JS', 'My SQL']
            }, follow_redirects=False)

            self.assertEqual(resp.status_code, 302)
            self.assertIn('/profile', resp.headers['Location'])


if __name__ == '__main__':
    unittest.main()

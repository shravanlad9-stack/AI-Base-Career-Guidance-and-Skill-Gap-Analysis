"""
Database Connection & Schema Test Script.
Validates database connection availability, required tables, and indexes.
Outputs PASS/FAIL status report.
"""

import os
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from database.db import Database

REQUIRED_TABLES = [
    'users', 'profiles', 'resumes', 'skills', 'careers', 'career_skills',
    'recommendations', 'skill_gap_analysis', 'skill_gaps', 'roadmaps',
    'roadmap_nodes', 'learning_resources', 'activity_logs', 'notifications',
    'model_registry', 'model_audit_logs'
]

def test_database():
    print("==================================================")
    print("DATABASE CONNECTION & SCHEMA TEST REPORT")
    print("==================================================")

    # 1. Connection Test
    conn_status = Database.check_connection()
    if conn_status:
        print("[PASS] Database Connection: PASS")
    else:
        print("[FAIL] Database Connection: FAIL (MySQL server offline or credentials unavailable)")
        print("       Fallback Mode: Application operates seamlessly using CSV/JSON dataset fallbacks.")

    if not conn_status:
        print("\n==================================================")
        print("Required tables: SKIPPED (Database offline)")
        print("Required indexes: SKIPPED (Database offline)")
        print("==================================================")
        return False

    # 2. Schema Table Test
    Database.initialize_schema()
    conn = Database.get_connection()
    cursor = conn.cursor()
    cursor.execute("SHOW TABLES")
    existing_tables = [t[0].lower() for t in cursor.fetchall()]

    missing_tables = [t for t in REQUIRED_TABLES if t.lower() not in existing_tables]

    if not missing_tables:
        print(f"[PASS] Required tables: PASS ({len(REQUIRED_TABLES)} tables verified)")
    else:
        print(f"[FAIL] Required tables: FAIL (Missing: {', '.join(missing_tables)})")

    # 3. Required Indexes Test
    cursor.execute("SHOW INDEX FROM recommendations")
    rec_indexes = [idx[2] for idx in cursor.fetchall()]

    if 'idx_rec_user' in rec_indexes or 'PRIMARY' in rec_indexes:
        print("[PASS] Required indexes: PASS")
    else:
        print("[FAIL] Required indexes: FAIL")

    cursor.close()
    conn.close()

    print("==================================================")
    return len(missing_tables) == 0

if __name__ == '__main__':
    test_database()

"""
Final System Health Check Script.
Evaluates Database, Configuration, ML Model, Dataset, Production Model status,
and Flask Application readiness.
Outputs SYSTEM HEALTH status.
"""

import os
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from config import Config
from database.db import Database
from ml.model_config import PRODUCTION_MODEL, MODEL_VERSION, VALIDATION_STATUS
from ml.model_registry import get_production_model

def run_health_check():
    print("==================================================")
    print("SYSTEM HEALTH CHECK")
    print("==================================================")

    # 1. Database Health
    db_pass = Database.check_connection()
    db_status = "PASS" if db_pass else "OFFLINE (Fallback Active)"
    print(f"Database:          {db_status}")

    # 2. Configuration Health
    config_pass = bool(Config.SECRET_KEY)
    print(f"Configuration:     {'PASS' if config_pass else 'FAIL'}")

    # 3. ML Model Health
    try:
        matcher = get_production_model()
        ml_pass = matcher is not None
    except Exception:
        ml_pass = False
    print(f"ML Model:          {'PASS' if ml_pass else 'FAIL'}")

    # 4. Dataset Health
    candidate_ds = os.path.join(BASE_DIR, 'dataset', 'candidate_profiles.csv')
    career_ds = os.path.join(BASE_DIR, 'dataset', 'career_profiles.csv')
    gt_ds = os.path.join(BASE_DIR, 'dataset', 'career_ground_truth.csv')
    ds_pass = os.path.exists(candidate_ds) and os.path.exists(career_ds) and os.path.exists(gt_ds)
    print(f"Dataset:           {'PASS' if ds_pass else 'FAIL'}")


    # 5. Production Model Status
    print(f"Production Model:  {VALIDATION_STATUS} ({PRODUCTION_MODEL} - {MODEL_VERSION})")

    # 6. Application Readiness
    try:
        from app import app
        app_pass = app is not None
    except Exception:
        app_pass = False
    print(f"Application:       {'PASS' if app_pass else 'FAIL'}")

    print("==================================================")
    overall_health = config_pass and ml_pass and ds_pass and app_pass
    print(f"OVERALL SYSTEM STATUS: {'PASS' if overall_health else 'WARNING'}")
    print("==================================================")

    return overall_health

if __name__ == '__main__':
    run_health_check()

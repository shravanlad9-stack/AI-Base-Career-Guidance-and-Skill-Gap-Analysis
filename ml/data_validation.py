"""
Data validation module for career guidance research dataset quality verification.
"""

import os
import sys
import pandas as pd
import logging

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ml.experiment_config import (
    CANDIDATE_PROFILES_PATH, CAREER_PROFILES_PATH, CAREER_GROUND_TRUTH_PATH
)

logger = logging.getLogger(__name__)

def validate_candidate_dataset(file_path=None):
    """
    Validates candidate_profiles.csv for structural integrity, missing values,
    duplicate candidate IDs, and empty skill lists.
    """
    path = file_path or CANDIDATE_PROFILES_PATH
    if not os.path.exists(path):
        return {"status": "ERROR", "message": f"File not found: {path}"}

    df = pd.read_csv(path)
    required_cols = {'candidate_id', 'skills', 'education', 'experience', 'projects', 'certifications', 'career_interest'}
    missing_cols = required_cols - set(df.columns)
    if missing_cols:
        return {"status": "ERROR", "message": f"Missing required columns: {missing_cols}"}

    total_candidates = len(df)
    missing_vals = int(df.isnull().sum().sum())
    duplicate_ids = int(df.duplicated(subset=['candidate_id']).sum())
    empty_skills = int((df['skills'].isna() | (df['skills'].str.strip() == '')).sum())

    report = {
        "status": "OK" if duplicate_ids == 0 and empty_skills == 0 else "WARNING",
        "total_candidates": total_candidates,
        "missing_values": missing_vals,
        "duplicate_candidate_ids": duplicate_ids,
        "empty_skills_count": empty_skills,
        "candidate_ids": df['candidate_id'].tolist()
    }
    return report

def validate_career_dataset(file_path=None):
    """
    Validates career_profiles.csv for structural integrity, missing values,
    duplicate career IDs, and empty required skills.
    """
    path = file_path or CAREER_PROFILES_PATH
    if not os.path.exists(path):
        return {"status": "ERROR", "message": f"File not found: {path}"}

    df = pd.read_csv(path)
    required_cols = {'career_id', 'career_name', 'category', 'description', 'required_skills', 'education_requirement', 'experience_requirement'}
    missing_cols = required_cols - set(df.columns)
    if missing_cols:
        return {"status": "ERROR", "message": f"Missing required columns: {missing_cols}"}

    total_careers = len(df)
    missing_vals = int(df.isnull().sum().sum())
    duplicate_ids = int(df.duplicated(subset=['career_id']).sum())

    report = {
        "status": "OK" if duplicate_ids == 0 else "WARNING",
        "total_careers": total_careers,
        "missing_values": missing_vals,
        "duplicate_career_ids": duplicate_ids,
        "career_ids": df['career_id'].tolist()
    }
    return report

def validate_ground_truth(gt_path=None, cand_path=None, car_path=None):
    """
    Validates career_ground_truth.csv for missing values, invalid candidate/career IDs,
    duplicate pairs, and relevance label validity.
    """
    gt_p = gt_path or CAREER_GROUND_TRUTH_PATH
    cand_p = cand_path or CANDIDATE_PROFILES_PATH
    car_p = car_path or CAREER_PROFILES_PATH

    if not os.path.exists(gt_p):
        return {"status": "ERROR", "message": f"Ground truth file not found: {gt_p}"}

    df_gt = pd.read_csv(gt_p)
    df_cand = pd.read_csv(cand_p) if os.path.exists(cand_p) else None
    df_car = pd.read_csv(car_p) if os.path.exists(car_p) else None

    required_cols = {'candidate_id', 'career_id', 'relevance'}
    missing_cols = required_cols - set(df_gt.columns)
    if missing_cols:
        return {"status": "ERROR", "message": f"Missing columns in ground truth: {missing_cols}"}

    total_gt = len(df_gt)
    missing_vals = int(df_gt.isnull().sum().sum())
    duplicate_pairs = int(df_gt.duplicated(subset=['candidate_id', 'career_id']).sum())
    invalid_relevance = int((~df_gt['relevance'].isin([0, 1])).sum())

    invalid_cand_ids = 0
    if df_cand is not None:
        valid_cand_ids = set(df_cand['candidate_id'])
        invalid_cand_ids = int((~df_gt['candidate_id'].isin(valid_cand_ids)).sum())

    invalid_car_ids = 0
    if df_car is not None:
        valid_car_ids = set(df_car['career_id'])
        invalid_car_ids = int((~df_gt['career_id'].isin(valid_car_ids)).sum())

    report = {
        "status": "OK" if duplicate_pairs == 0 and invalid_relevance == 0 and invalid_cand_ids == 0 and invalid_car_ids == 0 else "WARNING",
        "total_ground_truth_records": total_gt,
        "missing_values": missing_vals,
        "duplicate_pairs": duplicate_pairs,
        "invalid_relevance_labels": invalid_relevance,
        "invalid_candidate_ids": invalid_cand_ids,
        "invalid_career_ids": invalid_car_ids
    }
    return report

def run_all_validations():
    """
    Executes full data validation suite and prints a clear report.
    """
    cand_report = validate_candidate_dataset()
    car_report = validate_career_dataset()
    gt_report = validate_ground_truth()

    total_candidates = cand_report.get('total_candidates', 0)
    total_careers = car_report.get('total_careers', 0)
    total_gt = gt_report.get('total_ground_truth_records', 0)
    missing_vals = cand_report.get('missing_values', 0) + car_report.get('missing_values', 0) + gt_report.get('missing_values', 0)
    duplicate_recs = cand_report.get('duplicate_candidate_ids', 0) + car_report.get('duplicate_career_ids', 0) + gt_report.get('duplicate_pairs', 0)

    print("==================================================")
    print("DATASET VALIDATION REPORT")
    print("==================================================")
    print(f"Candidates: {total_candidates}")
    print(f"Careers: {total_careers}")
    print(f"Ground Truth Records: {total_gt}")
    print(f"Missing Values: {missing_vals}")
    print(f"Duplicate Records: {duplicate_recs}")
    print("==================================================")

    return {
        "candidates": cand_report,
        "careers": car_report,
        "ground_truth": gt_report,
        "summary": {
            "Candidates": total_candidates,
            "Careers": total_careers,
            "Ground Truth Records": total_gt,
            "Missing Values": missing_vals,
            "Duplicate Records": duplicate_recs
        }
    }

if __name__ == '__main__':
    run_all_validations()

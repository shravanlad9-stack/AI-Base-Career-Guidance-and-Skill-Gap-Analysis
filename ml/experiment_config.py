"""
Central experiment configuration module for career matching machine learning models.
"""

import os

# Base paths
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DATASET_DIR = os.path.join(BASE_DIR, 'dataset')
RESULTS_DIR = os.path.join(BASE_DIR, 'results')

# Reproducibility
RANDOM_STATE = 42

# Top-K evaluation parameter
TOP_K = 5

# SBERT Configuration
SBERT_MODEL_NAME = "all-MiniLM-L6-v2"

# TF-IDF Vectorizer Parameters
TFIDF_NGRAM_RANGE = (1, 2)
TFIDF_MIN_DF = 1

# Hybrid Model Composite Weights (Must total 1.00)
# Final: 0.20 * TF-IDF + 0.45 * SBERT + 0.35 * Skill Match
HYBRID_WEIGHT_TFIDF = 0.20
HYBRID_WEIGHT_SBERT = 0.45
HYBRID_WEIGHT_SKILL_MATCH = 0.35

# Dataset file paths
CANDIDATE_PROFILES_PATH = os.path.join(DATASET_DIR, 'candidate_profiles.csv')
CAREER_PROFILES_PATH = os.path.join(DATASET_DIR, 'career_profiles.csv')
CAREER_GROUND_TRUTH_PATH = os.path.join(DATASET_DIR, 'career_ground_truth.csv')
VERSION_FILE_PATH = os.path.join(DATASET_DIR, 'VERSION.txt')

# Results file paths
PREDICTIONS_PATH = os.path.join(RESULTS_DIR, 'predictions.csv')
MODEL_COMPARISON_CSV_PATH = os.path.join(RESULTS_DIR, 'model_comparison.csv')
MODEL_COMPARISON_TABLE_CSV_PATH = os.path.join(RESULTS_DIR, 'model_comparison_table.csv')
MODEL_COMPARISON_TABLE_TEX_PATH = os.path.join(RESULTS_DIR, 'model_comparison_table.tex')
MODEL_COMPARISON_PNG_PATH = os.path.join(RESULTS_DIR, 'model_comparison.png')
EXPERIMENT_CONFIG_JSON_PATH = os.path.join(RESULTS_DIR, 'experiment_config.json')
EXPERIMENT_LOG_JSON_PATH = os.path.join(RESULTS_DIR, 'experiment_log.json')
EXPERIMENT_REPORT_MD_PATH = os.path.join(RESULTS_DIR, 'experiment_report.md')

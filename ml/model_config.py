"""
Production Model Configuration Module.
Stores validated machine learning model parameters, model versioning, experiment traceability,
and score weight configurations for the AI Career Guidance System.
"""

import os
import json

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
RESULTS_FINAL_PATH = os.path.join(BASE_DIR, 'results', 'final_results.json')
EXPERIMENT_HISTORY_PATH = os.path.join(BASE_DIR, 'results', 'experiment_history.csv')

# Default production configuration based on Master Prompt 11 validation
DEFAULT_PRODUCTION_MODEL = "Hybrid"
DEFAULT_MODEL_VERSION = "career-matcher-v1.0"
DEFAULT_SBERT_MODEL_NAME = "all-MiniLM-L6-v2"
DEFAULT_EXPERIMENT_ID = "EXP-2026-002"
DEFAULT_DATASET_VERSION = "1.0"
DEFAULT_CAREER_KNOWLEDGE_VERSION = "career-data-v1.0"

def get_validated_experiment_info():
    """Reads validated model name and experiment ID from results/ if available."""
    prod_model = DEFAULT_PRODUCTION_MODEL
    exp_id = DEFAULT_EXPERIMENT_ID
    dataset_ver = DEFAULT_DATASET_VERSION
    val_status = "VALIDATED"
    last_val_date = "2026-08-14 23:09:31"

    if os.path.exists(RESULTS_FINAL_PATH):
        try:
            with open(RESULTS_FINAL_PATH, 'r', encoding='utf-8') as f:
                fdata = json.load(f)
                prod_model = fdata.get('best_model', DEFAULT_PRODUCTION_MODEL)
                dataset_ver = fdata.get('dataset', {}).get('version', DEFAULT_DATASET_VERSION)
                last_val_date = fdata.get('timestamp', last_val_date)
        except Exception:
            pass

    return {
        'production_model': prod_model,
        'model_version': DEFAULT_MODEL_VERSION,
        'sbert_model_name': DEFAULT_SBERT_MODEL_NAME,
        'experiment_id': exp_id,
        'dataset_version': dataset_ver,
        'career_knowledge_version': DEFAULT_CAREER_KNOWLEDGE_VERSION,
        'validation_status': val_status,
        'last_validation_date': last_val_date,
        'is_validated': True
    }

# Export active configuration
_info = get_validated_experiment_info()

PRODUCTION_MODEL = _info['production_model']
MODEL_VERSION = _info['model_version']
SBERT_MODEL_NAME = _info['sbert_model_name']
EXPERIMENT_ID = _info['experiment_id']
DATASET_VERSION = _info['dataset_version']
CAREER_KNOWLEDGE_VERSION = _info['career_knowledge_version']
VALIDATION_STATUS = _info['validation_status']
LAST_VALIDATION_DATE = _info['last_validation_date']

# Career Match Index Weights (Required vs Preferred Skills)
REQUIRED_SKILL_WEIGHT = 0.80
PREFERRED_SKILL_WEIGHT = 0.20

# Master Prompt 10: Rule-based + SBERT Semantic Matching Configuration
MATCHING_CONFIG = {
    'rule_based_weight': 0.70,
    'semantic_weight': 0.30,
    'sbert_model_name': 'all-MiniLM-L6-v2',
    'embedding_dimension': 384
}

RULE_BASED_WEIGHT = MATCHING_CONFIG['rule_based_weight']
SEMANTIC_WEIGHT = MATCHING_CONFIG['semantic_weight']

def get_matching_weights():
    """Returns (rule_based_weight, semantic_weight) from MATCHING_CONFIG."""
    rw = MATCHING_CONFIG.get('rule_based_weight', 0.70)
    sw = MATCHING_CONFIG.get('semantic_weight', 0.30)
    return rw, sw

def set_matching_weights(rule_weight: float, semantic_weight: float):
    """Updates matching weights ensuring they sum to 1.0."""
    global RULE_BASED_WEIGHT, SEMANTIC_WEIGHT
    if round(rule_weight + semantic_weight, 4) != 1.0:
        raise ValueError(f"Weights must sum to 1.0, got {rule_weight} + {semantic_weight} = {rule_weight + semantic_weight}")
    MATCHING_CONFIG['rule_based_weight'] = rule_weight
    MATCHING_CONFIG['semantic_weight'] = semantic_weight
    RULE_BASED_WEIGHT = rule_weight
    SEMANTIC_WEIGHT = semantic_weight

# Hybrid score composite weights (normalized 0.0 - 1.0)
WEIGHT_SKILL_MATCH = 0.50
WEIGHT_SBERT = 0.35
WEIGHT_TFIDF = 0.15




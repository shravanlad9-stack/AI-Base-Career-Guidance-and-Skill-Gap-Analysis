# Comparative Model Error Analysis
**Project:** AI-Based Career Guidance and Skill Gap Analysis System

## 1. Case Analysis Overview
- **TF-IDF Success / SBERT Misses:** 39 candidate-career instances.
- **SBERT Success / TF-IDF Misses:** 15 candidate-career instances.
- **Hybrid Success Over Baselines:** 33 candidate-career instances.

## 2. Key Findings & Failure Modes
### A. Exact Keyword Match vs. Semantic Context
TF-IDF excels when candidate profiles feature exact skill keyword tokens (e.g. `Python`, `SQL`, `AWS`) matching career skill specifications. Conversely, SBERT captures subtle semantic relationships (e.g. mapping `ETL Data Pipeline` to `Data Engineer`), but occasionally dilutes exact technical keyword weights when generic phrasing is present.

### B. Proposed Hybrid Model Synergy
The Proposed Hybrid Model successfully reconciles both paradigms by combining **Weighted Skill Coverage (35%)** for strict technical prerequisites with **SBERT Embeddings (45%)** for contextual intent and **TF-IDF (20%)** for baseline vector overlap. This multi-layered scoring mitigates false positives and boosts ranking accuracy (NDCG@5 = 0.9613).

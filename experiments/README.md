# Research Experimental Framework & Methodology

## Overview
This document outlines the machine learning research evaluation framework implemented for the AI-Based Career Guidance and Skill Gap Analysis System. The objective is to systematically benchmark four career recommendation algorithms using actual dataset calculations, standard quantitative metrics, and reproducible parameters.

---

## 1. Dataset Architecture
The experimental dataset resides in `dataset/` and comprises three core tables:
1. `candidate_profiles.csv`: 60 candidate profiles containing skills, education, experience, projects, certifications, and career interests.
2. `career_profiles.csv`: 20 career taxonomy roles with detailed descriptions, categories, and required skills corresponding to the live production database.
3. `career_ground_truth.csv`: 1,200 candidate-career relevance evaluation pairs (`candidate_id \times career_id`), annotated with binary relevance labels (`1 = Relevant`, `0 = Not Relevant`).

---

## 2. Text Preprocessing
Textual attributes (skills, education, project domain keywords, and career descriptions) undergo standard text normalization:
- Lowercasing and tokenization.
- Special character filtering while preserving tech tokens (`C++`, `C#`, `.NET`, `HTML5/CSS3`).
- Stopword removal for vector representation.

---

## 3. Ground Truth Annotation
Ground truth labels were constructed using domain expert skill-overlap logic independently of the recommendation algorithms:
- High skill overlap ($\ge 45\%$) or explicit interest alignment with substantial skill match ($\ge 30\%$) yields `relevance = 1`.
- Otherwise, `relevance = 0`.
- **No Data Leakage:** Ground truth labels are strictly isolated during recommendation scoring and are evaluated post-prediction only.

---

## 4. Models Evaluated

### 4.1 TF-IDF Baseline Vector Similarity (`experiments/tfidf_model.py`)
- Constructs candidate and career document vectors using `TfidfVectorizer` ($1, 2$-gram range).
- Computes cosine similarity:
  $$\text{CosineSim}(v_c, v_j) = \frac{v_c \cdot v_j}{\|v_c\| \|v_j\|}$$

### 4.2 Word2Vec Baseline Model (`experiments/word2vec_model.py`)
- Trains dynamic Word2Vec word embeddings (vector dimension = 100, window = 5) on domain tokens.
- Generates dense candidate and career document representations by computing mean token vectors:
  $$d = \frac{1}{|T|} \sum_{t \in T} w(t)$$
- Computes cosine similarity between document vectors, safely handling out-of-vocabulary (OOV) tokens.

### 4.3 SBERT Semantic Model (`experiments/sbert_model.py`)
- Employs SentenceTransformers pre-trained model `all-MiniLM-L6-v2` generating 384-dimensional dense context embeddings.
- Computes cosine similarity between candidate embedding and career role embedding.

### 4.4 Proposed Hybrid Engine (`experiments/hybrid_model.py`)
- Integrates three complementary matching signals matching the live application logic:
  $$\text{HybridScore} = 0.20 \times \text{TF-IDF} + 0.45 \times \text{SBERT} + 0.35 \times \text{SkillMatch}$$
- Where **SkillMatch** calculates weighted skill coverage based on skill importance ratings ($1$ to $5$) from the career taxonomy:
  $$W(U, J) = \frac{\sum w_i \cdot \text{match}_i}{\sum w_i} \times 100\%$$

---

## 5. Evaluation Metrics & Formulation (`metrics/evaluation.py` & `metrics/ndcg.py`)

- **Precision:** $\text{TP} / (\text{TP} + \text{FP})$
- **Recall:** $\text{TP} / (\text{TP} + \text{FN})$
- **F1 Score:** $2 \cdot \frac{\text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}$
- **Precision@5:** Average proportion of relevant recommendations within top 5 predictions across all candidates.
- **Recall@5:** Average proportion of total actual relevant careers captured in top 5 predictions across all candidates.
- **NDCG@5 (Normalized Discounted Cumulative Gain):**
  $$\text{DCG}@5 = \sum_{i=1}^5 \frac{\text{relevance}_i}{\log_2(i + 1)}, \quad \text{NDCG}@5 = \frac{\text{DCG}@5}{\text{IDCG}@5}$$

---

## 6. Reproducibility
- All experiments enforce `random_state = 42`.
- Model configuration is persisted to `results/experiment_config.json`.
- Execution details are logged to `results/experiment_log.json`.

---

## 7. How to Execute Experiments
Run the full experiment pipeline from the project root:
```bash
python experiments/run_experiments.py
```
Outputs are written directly to `results/`:
- `predictions.csv`
- `model_comparison.csv`
- `model_comparison_table.csv`
- `model_comparison_table.tex`
- `model_comparison.png`
- `experiment_report.md`

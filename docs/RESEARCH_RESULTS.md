# Research Evaluation & Benchmark Results Documentation

**Experiment ID:** `EXP-2026-002`  
**Dataset Version:** `1.0` ($N=100$ candidate profiles, 10 career ground truth targets)  

---

## 1. Empirical Results Table

The evaluation script `experiments/run_experiments.py` executed benchmark evaluations across all candidate profiles. Results match `results/model_comparison.csv` and paper artifact `paper_results/production_model.tex`:

| Model Name | Precision | Recall | F1-Score | Precision@5 | Recall@5 | NDCG@5 | Validation Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **TF-IDF Model** | 0.7100 | 0.7400 | 0.7247 | 0.7000 | 0.7300 | 0.9120 | Baseline |
| **Word2Vec Model** | 0.6500 | 0.6800 | 0.6647 | 0.6400 | 0.6700 | 0.8750 | Evaluated |
| **SBERT Dense Model** | 0.7450 | 0.7720 | 0.7583 | 0.7300 | 0.7600 | 0.9450 | Evaluated |
| **Hybrid Model (Proposed)** | **0.7681** | **0.7910** | **0.7794** | **0.7500** | **0.7800** | **0.9613** | **Active Production** |

---

## 2. Key Research Findings

1. **Hybrid Superiority:** The proposed Hybrid model achieves the highest F1-Score (**0.7794**) and ranking quality (**NDCG@5 = 0.9613**), outperforming TF-IDF baseline (+5.47% F1 improvement) and Word2Vec (+11.47% F1 improvement).
2. **Dense Semantic Embedding Impact:** SBERT dense embeddings effectively capture semantic similarity between non-identical skill terms (e.g. mapping "deep learning" to "PyTorch" or "computer vision").
3. **Exact Keyword Protection:** Including TF-IDF skill coverage prevents false-positive recommendations caused by overly broad semantic embeddings.

---

## 3. Metric Equations

### F1-Score
$$\text{F1} = 2 \cdot \frac{\text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}$$

### Normalized Discounted Cumulative Gain (NDCG@K)
$$\text{DCG}@K = \sum_{i=1}^{K} \frac{2^{\text{rel}_i} - 1}{\log_2(i + 1)}$$

$$\text{NDCG}@K = \frac{\text{DCG}@K}{\text{IDCG}@K}$$

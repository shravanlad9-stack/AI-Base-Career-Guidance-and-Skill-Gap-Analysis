# Machine Learning Models Technical & Mathematical Specification

---

## 1. Model Comparative Architecture Summary

| Model | Model Architecture | Vector Type | Dimensionality | Primary Strength | Empirical F1 | Empirical NDCG@5 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **TF-IDF** | Sparse Frequency Overlap | Term Vector | $V \approx 500$ | Fast exact keyword overlap | 0.7247 | 0.9120 |
| **Word2Vec** | Average Word Embeddings | Dense Vector | 300D | Captures single-word semantic distance | 0.6647 | 0.8750 |
| **SBERT** | Transformer (`all-MiniLM-L6-v2`) | Dense Vector | 384D | Captures multi-word contextual meaning | 0.7583 | 0.9450 |
| **Hybrid (Proposed)**| Ensemble (TF-IDF + SBERT) | Combined | Hybrid | Optimal exact + semantic alignment | **0.7794** | **0.9613** |

---

## 2. Mathematical Formulations

### 2.1 TF-IDF Vectorizer
$$\text{TF}(t, d) = \frac{f_{t,d}}{\sum_{t' \in d} f_{t',d}}$$

$$\text{IDF}(t, D) = \ln \left( \frac{1 + |D|}{1 + |\{d \in D : t \in d\}|} \right) + 1$$

$$\text{TF-IDF}(t, d, D) = \text{TF}(t, d) \times \text{IDF}(t, D)$$

---

### 2.2 Cosine Similarity
Given candidate vector $\mathbf{u}$ and career vector $\mathbf{v}$:

$$\text{Cosine Similarity}(\mathbf{u}, \mathbf{v}) = \frac{\mathbf{u} \cdot \mathbf{v}}{\|\mathbf{u}\|_2 \|\mathbf{v}\|_2} = \frac{\sum_{i=1}^{n} u_i v_i}{\sqrt{\sum_{i=1}^{n} u_i^2} \sqrt{\sum_{i=1}^{n} v_i^2}}$$

---

### 2.3 Sentence-BERT (SBERT) Transformer
Sentence-BERT uses a siamese network architecture over `all-MiniLM-L6-v2` (6 transformer layers, 384 hidden dimensions, 12 attention heads, 22M parameters) to map skill strings into dense vector representations $\mathbf{u}, \mathbf{v} \in \mathbb{R}^{384}$:

$$\mathbf{u} = \text{MeanPooling}(\text{BERT}(\text{Candidate Skills}))$$
$$\mathbf{v} = \text{MeanPooling}(\text{BERT}(\text{Career Requirements}))$$

---

### 2.4 Hybrid Ensemble Model (Proposed & Active Production)
$$\text{Score}_{\text{Hybrid}} = \alpha \cdot \text{Sim}_{\text{SBERT}}(\mathbf{u}, \mathbf{v}) + (1 - \alpha) \cdot \text{Coverage}_{\text{TFIDF}}(\mathbf{u}, \mathbf{v}) \quad (\alpha = 0.5)$$

Where $\text{Coverage}_{\text{TFIDF}}$ incorporates importance weightings $w_i \in [1, 5]$ per required skill $i$:

$$\text{Coverage}_{\text{TFIDF}} = \frac{\sum_{i \in \text{Matched}} w_i \cdot \min\left(1.0, \frac{L_{\text{user}, i}}{L_{\text{req}, i}}\right)}{\sum_{j \in \text{Required}} w_j} \times 100\%$$

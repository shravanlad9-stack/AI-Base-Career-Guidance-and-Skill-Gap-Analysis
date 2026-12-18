# AI & NLP Processing Pipeline Documentation

---

## 1. Overview
The AI Pipeline processes unstructured resume text and structured user profiles, transforms skills into normalized vector representations, executes multi-model semantic similarity scoring, computes skill gap priority indices, and builds milestone learning roadmaps.

---

## 2. Step-by-Step Pipeline Workflow

```
[Resume PDF / Profile Form]
           │
           ▼
1. PDF Text Extraction (PyPDF2)
           │
           ▼
2. Text Cleaning & Noise Reduction (Regex + NLTK)
           │
           ▼
3. NLP Entity & Token Parsing (spaCy en_core_web_sm)
           │
           ▼
4. Skill Normalization & Mapping (SkillNormalizer Taxonomy)
           │
           ▼
5. Candidate Skill Vector Construction (Proficiency Level Encoding)
           │
           ▼
6. Career Vector Construction (Importance Weighting 1–5)
           │
           ▼
7. Semantic Similarity Computation (SBERT + TF-IDF Cosine Similarity)
           │
           ▼
8. Career Matching & Ranking (Hybrid Ensemble Model)
           │
           ▼
9. Skill Gap Priority Index Calculation (SGI)
           │
           ▼
10. Milestone Learning Roadmap Generation (RoadmapGenerator Graph)
```

---

## 3. Detailed Component Explanations

### Step 1–3: NLP Extraction Engine ([`ml/skill_extractor.py`](file:///d:/Project/ml/skill_extractor.py))
- Extracts plain text from PDF resumes using `PyPDF2.PdfReader`.
- Cleans whitespace, lowercases text, removes special characters and common stop words.
- Uses `spaCy` tokenization and noun chunking to detect multi-word technical skills (e.g. "Natural Language Processing", "Machine Learning", "Scikit-Learn").

### Step 4: Skill Normalizer ([`ml/skill_normalizer.py`](file:///d:/Project/ml/skill_normalizer.py))
- Maps raw extracted strings to a standardized canonical taxonomy dictionary.
- Examples:
  - `"python3"`, `"py"`, `"python 3.x"` ➔ `"Python"`
  - `"postgres"`, `"postgresql"`, `"psql"` ➔ `"PostgreSQL"`
  - `"sklearn"`, `"scikit"`, `"scikit-learn"` ➔ `"Scikit-Learn"`

### Step 5–7: Hybrid Matching Engine ([`ml/career_matcher.py`](file:///d:/Project/ml/career_matcher.py))
- **TF-IDF Sparse Matching:** Computes term frequency-inverse document frequency overlap over normalized skill strings.
- **SBERT Dense Matching:** Loads Sentence-Transformers (`sentence-transformers/all-MiniLM-L6-v2`) to encode skill lists into 384-dimensional dense semantic vectors and computes Cosine Similarity:
  $$\text{Sim}(A, B) = \frac{A \cdot B}{\|A\| \|B\|}$$
- **Weighted Skill Coverage:** Multiplies skill match scores by career requirement importance weights ($w_i \in [1, 5]$).
- **Hybrid Score Calculation:**
  $$\text{Score}_{\text{Hybrid}} = \alpha \cdot \text{Sim}_{\text{SBERT}} + (1 - \alpha) \cdot \text{Coverage}_{\text{TFIDF}} \quad (\alpha = 0.5)$$

### Step 8–10: Skill Gap & Roadmap Generation ([`ml/skill_gap.py`](file:///d:/Project/ml/skill_gap.py), [`ml/roadmap_generator.py`](file:///d:/Project/ml/roadmap_generator.py))
- Evaluates Candidate Level ($L_{\text{cand}} \in [0, 4]$) against Required Level ($L_{\text{req}} \in [1, 4]$).
- Computes Priority Severity Score:
  $$\text{Priority Score} = (\text{Proficiency Gap}) \times (\text{Severity Multiplier})$$
- Builds 3-phase milestone graph respecting prerequisite dependencies (e.g. `Python` ➔ `Pandas` ➔ `Machine Learning` ➔ `Deep Learning`).

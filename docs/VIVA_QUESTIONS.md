# 50+ Technical Viva Questions & Answers

**Target Evaluation:** MCA Capstone Project Viva Defense  

---

## Category 1: Machine Learning & Modeling

#### Q1: What machine learning models are implemented in your system?
**A:** The system implements four recommendation models: (1) Sparse TF-IDF Vectorizer baseline, (2) Dense Word2Vec embedding model, (3) Sentence-BERT (`all-MiniLM-L6-v2`) transformer embedding model, and (4) Proposed **Hybrid Ensemble Model** combining SBERT semantic cosine similarity with weighted TF-IDF skill coverage.

#### Q2: Why is the Hybrid Model superior to pure TF-IDF or pure SBERT?
**A:** Pure TF-IDF fails when candidate resumes use non-exact synonyms (e.g. "PyTorch" vs "Deep Learning"). Pure SBERT dense embeddings occasionally create false positives due to overly broad semantic closeness. The Hybrid model achieves the highest F1-Score (**0.7794**) and NDCG@5 (**0.9613**) by balancing exact skill coverage weightings with dense directional semantics ($\alpha = 0.5$).

#### Q3: What loss function or similarity metric is used for career recommendation ranking?
**A:** Cosine Similarity over L2-normalized 384-dimensional dense vectors is used:
$$\text{Sim}(\mathbf{u}, \mathbf{v}) = \frac{\mathbf{u} \cdot \mathbf{v}}{\|\mathbf{u}\|_2 \|\mathbf{v}\|_2}$$

#### Q4: How do you handle cold-start candidates who have no uploaded resume or skills?
**A:** The system provides fallback default recommendations based on user-selected profile education levels and target career interests, prompting them with an intelligent next step banner to complete their profile.

#### Q5: What is the dimensionality of Sentence-BERT embeddings in your project?
**A:** The `sentence-transformers/all-MiniLM-L6-v2` transformer model maps candidate skill lists into 384-dimensional dense floating-point vectors.

---

## Category 2: Natural Language Processing (NLP)

#### Q6: How does your system extract skills from unstructured resume PDFs?
**A:** Resume PDFs are parsed using `PyPDF2.PdfReader`. The text is cleaned using regular expressions and passed to `spaCy` (`en_core_web_sm`) tokenization and noun chunking to detect multi-word technical skills.

#### Q7: What is skill normalization and why is it necessary?
**A:** Candidates list skills using varied terminology (e.g., "py", "python3", "python 3.x"). `SkillNormalizer` maps variations to canonical taxonomy entries (e.g., "Python") to prevent sparse matrix fragmentation.

#### Q8: How do you prevent stop words or non-skill text from being extracted?
**A:** spaCy POS tagging filters out common English stop words, verbs, and punctuation, comparing remaining candidate noun chunks against a validated master skill taxonomy.

---

## Category 3: Skill Gap Analysis & Roadmap Generation

#### Q9: How is the Skill Gap Index (SGI) calculated?
**A:** The Skill Gap Analyzer evaluates Candidate Level ($L_{\text{cand}} \in [0, 4]$) against Required Level ($L_{\text{req}} \in [1, 4]$). Priority gap severity is computed as:
$$\text{Priority Score} = (\text{Proficiency Gap}) \times (\text{Severity Multiplier})$$

#### Q10: How does the Roadmap Generator order learning milestones?
**A:** `RoadmapGenerator` builds a directed prerequisite graph (e.g., `Python` ➔ `Pandas` ➔ `Machine Learning` ➔ `Deep Learning`) and organizes missing skills into three structured phases: Core Prerequisites, Technical Specialization, and Advanced Applications.

---

## Category 4: Evaluation Metrics

#### Q11: What evaluation metrics are used to measure recommendation quality?
**A:** Precision, Recall, F1-Score, Precision@5, Recall@5, and Normalized Discounted Cumulative Gain at Top-5 (NDCG@5).

#### Q12: What is NDCG@5 and why is it useful for career guidance?
**A:** NDCG@5 measures ranking quality by ensuring that highly relevant career matches appear at the top of the recommendation list (ranks 1–5), penalizing relevant items placed lower in the list.

---

## Category 5: Web Architecture, Database & Security

#### Q13: How is password security enforced?
**A:** Passwords are hashed using Python `hashlib.scrypt` with a unique random 16-byte salt per user.

#### Q14: How does the system prevent SQL Injection?
**A:** 100% of database queries use parameterized prepared SQL statements (`cursor.execute(sql, (val1, val2))`).

#### Q15: How does offline fallback mode work when MySQL is not running?
**A:** If `Database.check_connection()` fails, `utils/career_fallback.py` seamlessly loads ground truth candidate and career profiles from CSV dataset files without throwing unhandled exceptions.

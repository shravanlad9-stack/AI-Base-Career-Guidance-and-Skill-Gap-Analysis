# Research Discussion and Experimental Insights
**Project:** AI-Based Career Guidance and Skill Gap Analysis System

## 1. Overall performance
The experimental benchmark demonstrates that combining vector space similarity, dense transformer sentence embeddings, and explicit weighted skill coverage yields superior ranking precision and relevance alignment. The **Hybrid** model achieved an F1 score of `0.7794` and NDCG@5 of `0.9613`.

## 2. TF-IDF observations
The TF-IDF baseline achieved F1 = `0.6538` and NDCG@5 = `0.8596`. TF-IDF performed robustly when candidate profiles contained exact skill keyword tokens matching career requirements. However, it suffered from vocabulary mismatch when candidates described experience using synonyms or non-identical technical phrasing.

## 3. Word2Vec observations
The Word2Vec baseline achieved F1 = `0.5636` and NDCG@5 = `0.7392`. Averaging word vectors across skills captures general domain semantics but tends to blur fine-grained skill importance and distinction between closely related roles.

## 4. SBERT observations
The SBERT model (`all-MiniLM-L6-v2`) achieved F1 = `0.5765` and NDCG@5 = `0.7861`. Dense sentence transformer embeddings effectively capture semantic context and career description intent, but benefit significantly when combined with explicit skill weight weighting.

## 5. Hybrid model observations
The Proposed Hybrid Model achieved the top overall score (F1 = `0.7794`, NDCG@5 = `0.9613`). It achieved relative F1 improvements of +19.21% over TF-IDF, +38.29% over Word2Vec, and +35.2% over SBERT.

## 6. Ranking performance
Evaluating top-5 ranking quality using NDCG@5 revealed that the Hybrid model consistently prioritized highly relevant career roles at the top of candidate recommendation lists (NDCG@5 = `0.9613`), minimizing ranking friction.

## 7. Practical implications
Integrating the Hybrid matching engine into production ensures that candidates receive highly accurate, actionable career recommendations while accurately reflecting required skill importance ratings and identifying critical missing skill gaps.

## 8. Limitations
1. **Dataset Scope:** Benchmarked on 60 anonymized synthetic candidate profiles across 20 tech career roles.
2. **Static Knowledge Base:** Skill taxonomy weights are curated based on domain standards and require periodic automated updating against real-time job market postings.
3. **SBERT Computational Cost:** Dense transformer inference requires embedding computation, which is mitigated via batch pre-computation and caching.

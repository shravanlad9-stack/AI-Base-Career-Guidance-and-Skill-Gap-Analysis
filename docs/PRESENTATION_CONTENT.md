# 20-Slide MCA Capstone Presentation Deck Content

---

## Slide Outline

- **Slide 1: Title Slide**  
  *Title:* AI-Based Career Guidance and Skill Gap Analysis System Using Machine Learning  
  *Degree:* Master of Computer Applications (MCA) Capstone Presentation  

- **Slide 2: Introduction**  
  Overview of career advisory needs in the software industry and evolving candidate skill requirements.

- **Slide 3: Problem Statement**  
  Limitations of static keyword matching and subjective manual career counseling.

- **Slide 4: Key Project Objectives**  
  Automated NLP skill extraction, hybrid semantic matching, quantitative skill gap indices, and milestone roadmaps.

- **Slide 5: Existing vs. Proposed System**  
  Comparison matrix highlighting data-driven AI recommendation advantages over manual methods.

- **Slide 6: High-Level System Architecture**  
  Visual flow diagram from User Profile/Resume to NLP Extractor, AI Matcher, Skill Gap Engine, and Roadmap.

- **Slide 7: Technology Stack**  
  Python 3.11, Flask 3.0, Scikit-Learn, spaCy NLP, Sentence-BERT (`all-MiniLM-L6-v2`), MySQL 8.0, Chart.js.

- **Slide 8: Resume PDF NLP Extraction Engine**  
  PyPDF2 text extraction, text cleaning regex, spaCy noun chunking, and SkillNormalizer taxonomy mapping.

- **Slide 9: Career Matching Engine & Algorithms**  
  TF-IDF sparse similarity, Sentence-BERT 384D dense embeddings, and weighted skill coverage.

- **Slide 10: Proposed Hybrid Ensemble Model**  
  Ensemble formulation balancing directional semantic closeness with exact skill proficiency coverage.

- **Slide 11: Quantitative Skill Gap Analysis Index (SGI)**  
  Proficiency level matrix, gap percentage calculation, and priority gap severity scoring.

- **Slide 12: Milestone Learning Roadmap Generator**  
  Prerequisite dependency graph and 3-phase milestone learning paths.

- **Slide 13: Experimental Setup & Dataset Specifications**  
  Candidate dataset ($N=100$) and ground truth career target matrix.

- **Slide 14: Empirical Benchmark Results**  
  Comparative performance table showcasing Hybrid model F1 (**0.7794**) and NDCG@5 (**0.9613**).

- **Slide 15: Software Security & IDOR Protection**  
  `scrypt` password hashing, parameterized SQL queries, RBAC authorization, and user ownership isolation.

- **Slide 16: Live System Walkthrough Screenshots**  
  Screenshots of Command Center Dashboard, AI Matches, Skill Gap Doughnut, and Milestone Roadmap.

- **Slide 17: Academic Presentation & Viva Portal (`/presentation`)**  
  Demonstration of live presentation mode built into the Flask web application.

- **Slide 18: System Advantages & Key Innovations**  
  Seamless offline fallback provider, SHA-256 profile caching, qualitative match explanations, and dynamic roadmaps.

- **Slide 19: Limitations & Future Research Directions**  
  CPU transformer inference optimization, live job market web scraping, and multilingual NLP parsing.

- **Slide 20: Conclusion & Q&A**  
  Summary of research contributions and opening floor for external examiner questions.

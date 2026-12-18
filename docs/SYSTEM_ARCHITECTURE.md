# System Architecture Document

**Project:** AI-Based Career Guidance and Skill Gap Analysis System  
**Academic Degree:** Master of Computer Applications (MCA)  

---

## 1. High-Level Architecture Diagram

```
┌────────────────────────────────────────────────────────────────────────┐
│                          PRESENTATION LAYER                            │
│  User Interface (HTML5, Vanilla CSS Design System, ES6 JavaScript)      │
│  • Command Center Dashboard   • Career Recommendations                 │
│  • Skill Gap Analyzer         • Milestone Learning Roadmap             │
│  • Visual Analytics (Chart.js)• Academic Presentation Mode (/presentation) │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ HTTP / REST APIs
┌───────────────────────────────────▼────────────────────────────────────┐
│                           APPLICATION LAYER                            │
│  Flask 3.0 WSGI Server Controller & Routing Subsystems                 │
│  • Auth Blueprint (/auth)         • Profile Blueprint (/profile)       │
│  • Resume Blueprint (/resume)     • Career Blueprint (/career)         │
│  • Skill Gap Blueprint (/gap)     • Roadmap Blueprint (/roadmap)       │
│  • Analytics Blueprint (/analytics)• Admin Blueprint (/admin)          │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ Service Invocation
┌───────────────────────────────────▼────────────────────────────────────┐
│                             SERVICE LAYER                              │
│  Business Logic & Orchestration Engines                                │
│  • Dashboard Service              • Recommendation Service             │
│  • Notification Service           • Activity Audit Service             │
│  • Explanation Engine             • Model Registry Manager             │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ ML & Data Processing
┌───────────────────────────────────▼────────────────────────────────────┐
│                           MACHINE LEARNING LAYER                       │
│  NLP & AI Recommendation Engine                                        │
│  • spaCy Text Parser & Normalizer • TF-IDF Sparse Similarity Vectorizer│
│  • SBERT Transformer (all-MiniLM-L6-v2) • Hybrid Ensemble Matcher      │
│  • Skill Gap Priority Severity Index • Roadmap Generator Graph         │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ Persistence & Data Query
┌───────────────────────────────────▼────────────────────────────────────┐
│                            DATA STORAGE LAYER                          │
│  • Primary Store: MySQL 8.0 Relational Database                        │
│  • Fallback Store: Offline CSV Dataset Provider (Ground Truth Dataset)  │
│  • Cache Store: SHA-256 Profile Embeddings Hash Store                   │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Subsystem Interaction Flow

### 2.1 Candidate Skill Extraction Subsystem
1. Candidate uploads resume PDF via `/resume/upload`.
2. PyPDF2 extracts raw plain text content.
3. spaCy NLP Pipeline removes noise, standardizes tokens, and matches extracted terms against the master skill taxonomy (`SkillNormalizer`).
4. Extracted skills are stored in candidate's `user_skills` inventory.

### 2.2 Career Recommendation Subsystem
1. Candidate requests recommendations via `/career/recommendations`.
2. SHA-256 hash of candidate's skills inventory is calculated.
3. If profile hash matches active cached recommendation, cached result is returned instantly.
4. If hash is new/stale, `HybridMatcher` computes cosine similarity over SBERT dense embeddings combined with weighted TF-IDF skill coverage.
5. Qualitative match explanations are generated per career.

### 2.3 Skill Gap & Roadmap Subsystem
1. Candidate selects target career via `/skill_gap/analyze/<career_id>`.
2. `SkillGapAnalyzer` compares candidate proficiency levels against career importance weights (1–5).
3. `RoadmapGenerator` builds a 3-phase milestone learning path (`Phase 1: Core Prerequisites`, `Phase 2: Technical Specialization`, `Phase 3: Advanced Applications`).
4. Curated learning resources are assigned per skill node.

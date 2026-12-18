# Research Dataset Annotation Guidelines

## Overview
This document outlines the annotation standards and relevance labeling methodology for the AI-Based Career Guidance and Skill Gap Analysis System dataset. The ground truth labels serve as the baseline for evaluating machine learning models (TF-IDF, Word2Vec, SBERT, and Hybrid models) against candidate profiles.

## Relevance Scale
For the primary experimental framework, a **binary relevance scale** (`relevance \in \{0, 1\}`) is used:

- **1 (Relevant / Strongly Suitable)**:
  The candidate profile demonstrates significant skill overlap, educational alignment, project work, or domain experience directly relevant to the career role. The candidate possesses at least 60% of core required skills or key foundational competencies required for entry/mid-level performance in the role.

- **0 (Not Relevant / Not Suitable)**:
  The candidate profile does not possess the requisite core technical or domain skills required for the career role, or their primary domain expertise is non-overlapping (e.g., a purely UI/UX candidate evaluated against a Database Administrator role without database skills).

## Ground Truth Construction Methodology
1. **Domain Expertise Alignment**: Each candidate profile is reviewed against the required skills, minimum education, and recommended experience of all 20 active career roles in the system.
2. **Skill Overlap Rule**: A candidate with key required technical skills for a specific role (e.g., Python, SQL, Pandas, Scikit-learn for Data Scientist) receives `relevance = 1` for that role.
3. **Cross-Role Similarity**: Candidates with multi-disciplinary skills (e.g., Python + Web frameworks + SQL) may be suitable for multiple related roles (e.g., Python Developer, Backend Developer, Software Developer).
4. **No Algorithm Data Leakage**: Ground truth labels are assigned independently based on human-curated domain rules and are strictly isolated from the matching algorithms being evaluated.

## Dataset Fields
- `candidate_id`: Unique integer identifier for candidate profile.
- `career_id`: Unique integer identifier corresponding to `career_profiles.csv`.
- `relevance`: Binary integer label (`0` or `1`).

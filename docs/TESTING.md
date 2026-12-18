# Automated Testing & Verification Documentation

---

## 1. Test Suite Summary (25 / 25 Passed — 100% Success Rate)

Executed command:
```powershell
python -m unittest discover -s tests -p "test_*.py"
```

### Test Module Breakdown

1. **`tests/test_auth.py` (4 Tests Passed):** User registration, password hashing, valid/invalid login credentials, session invalidation on logout.
2. **`tests/test_profile.py` (3 Tests Passed):** Profile completion percentage calculation, skill inventory additions/deletions, profile route rendering.
3. **`tests/test_resume.py` (4 Tests Passed):** Allowed file extension validation, text cleaning & whitespace removal, spaCy NLP skill extraction, skill normalizer canonical mapping.
4. **`tests/test_career_matching.py` (4 Tests Passed):** Model registry initialization, match score calculation bounds, profile SHA-256 hash staleness detection, recommendation ranking.
5. **`tests/test_skill_gap.py` (1 Test Passed):** Skill gap analysis calculation, readiness label assignment, priority gap severity scores.
6. **`tests/test_roadmap.py` (1 Test Passed):** Milestone learning roadmap graph generation, node status updates, curated resource assignment.
7. **`tests/test_notifications.py` (2 Tests Passed):** User isolation of unread notifications, route protection.
8. **`tests/test_authorization.py` (3 Tests Passed):** Role-based access control (RBAC), redirect unauthenticated users, block student access to `/admin/dashboard`.
9. **`tests/test_metrics.py` (3 Tests Passed):** Precision, Recall, F1-Score, Precision@K, Recall@K, NDCG@K ranking metrics, and division-by-zero safeguards.

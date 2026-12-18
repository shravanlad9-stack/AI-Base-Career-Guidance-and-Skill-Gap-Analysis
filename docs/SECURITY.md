# Security Audit & Controls Documentation

---

## 1. Implemented Security Controls

| Security Control | Implementation Details | File Location |
| :--- | :--- | :--- |
| **Password Hashing** | `scrypt` salted password hashing with 16-byte random salt | [`utils/auth.py`](file:///d:/Project/utils/auth.py) |
| **Session Security** | HTTP-Only session cookies with server-side validation | [`app.py`](file:///d:/Project/app.py) |
| **Role Authorization** | RBAC `@login_required` & `@admin_required` decorators | [`utils/auth.py`](file:///d:/Project/utils/auth.py) |
| **IDOR Prevention** | Data queries filtered strictly by `WHERE user_id = session['user_id']` | All route files |
| **SQL Injection Prevention** | 100% Parameterized prepared SQL queries | [`database/db.py`](file:///d:/Project/database/db.py) |
| **XSS Prevention** | Automatic Jinja2 template HTML escaping | `templates/` |
| **File Upload Validation** | Restricts file extensions to `.pdf`, `.docx`, `.txt` & sanitizes filenames | [`routes/resume.py`](file:///d:/Project/routes/resume.py) |
| **Secret Management** | Environment variable lookup (`os.environ.get('SECRET_KEY')`) | [`config.py`](file:///d:/Project/config.py) |

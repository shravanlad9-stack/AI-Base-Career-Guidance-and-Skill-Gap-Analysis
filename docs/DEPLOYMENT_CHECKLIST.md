# Production Deployment Checklist

---

## Pre-Deployment Verification

- [x] Set `FLASK_ENV=production` and `DEBUG=False` in environment configuration.
- [x] Generate random 32-byte secret key for `SECRET_KEY`.
- [x] Configure MySQL production database host, username, password, and port.
- [x] Run database schema migrations (`python scripts/test_database.py`).
- [x] Verify offline dataset fallback files exist in `dataset/`.
- [x] Verify all 25 automated unit & integration tests pass (`python -m unittest discover -s tests -p "test_*.py"`).
- [x] Run system health check (`python scripts/system_health_check.py`).
- [x] Verify WSGI server compatibility (e.g., Waitress on Windows or Gunicorn on Linux).
- [x] Confirm no hardcoded secrets or passwords exist in repository files.
- [x] Verify static assets (`design-system.css`, `style.css`, `script.js`) load properly.

"""
Dependency Verification Script.
Inspects requirements.txt against active Python environment dependencies.
Reports Installed, Missing, and Version details.
"""

import sys
import importlib

REQUIRED_MODULES = [
    ('flask', 'Flask'),
    ('mysql.connector', 'mysql-connector-python'),
    ('dotenv', 'python-dotenv'),
    ('werkzeug', 'Werkzeug'),
    ('pandas', 'pandas'),
    ('numpy', 'numpy'),
    ('sklearn', 'scikit-learn'),
    ('sentence_transformers', 'sentence-transformers'),
    ('PyPDF2', 'PyPDF2'),
    ('docx', 'python-docx'),
    ('matplotlib', 'matplotlib')
]

def check_dependencies():
    print("==================================================")
    print("DEPENDENCY VERIFICATION REPORT")
    print("==================================================")

    installed_count = 0
    missing_count = 0

    for mod_name, pkg_label in REQUIRED_MODULES:
        try:
            mod = importlib.import_module(mod_name)
            version = getattr(mod, '__version__', 'Installed (Version unknown)')
            print(f"[INSTALLED] {pkg_label:<25} Version: {version}")
            installed_count += 1
        except ImportError:
            print(f"[MISSING]   {pkg_label:<25} NOT INSTALLED")
            missing_count += 1

    print("==================================================")
    print(f"Summary: {installed_count} Installed, {missing_count} Missing.")
    print("==================================================")

    return missing_count == 0

if __name__ == '__main__':
    success = check_dependencies()
    sys.exit(0 if success else 1)

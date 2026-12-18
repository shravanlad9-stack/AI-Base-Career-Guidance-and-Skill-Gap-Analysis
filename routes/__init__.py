# Blueprint exports for routes package
from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.profile import profile_bp
from routes.resume import resume_bp
from routes.career import career_bp
from routes.admin import admin_bp

__all__ = ['auth_bp', 'dashboard_bp', 'profile_bp', 'resume_bp', 'career_bp', 'admin_bp']

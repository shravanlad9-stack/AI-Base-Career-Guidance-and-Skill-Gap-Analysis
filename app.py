import os
from flask import Flask, render_template, session, request, jsonify
from config import Config
from database.db import Database

def create_app():
    """Application factory for AI Career Guidance System."""
    app = Flask(__name__)
    app.config.from_object(Config)

    # Initialize Upload Directory
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'resumes'), exist_ok=True)

    # Import and Register Blueprints
    from routes.auth import auth_bp
    from routes.dashboard import dashboard_bp
    from routes.profile import profile_bp
    from routes.resume import resume_bp
    from routes.career import career_bp
    from routes.admin import admin_bp, api_admin_bp
    from routes.skill_gap import skill_gap_bp
    from routes.roadmap import roadmap_bp
    from routes.analytics import analytics_bp
    from routes.notifications import notifications_bp
    from routes.search import search_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(resume_bp)
    app.register_blueprint(career_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_admin_bp)
    app.register_blueprint(skill_gap_bp)
    app.register_blueprint(roadmap_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(notifications_bp)
    app.register_blueprint(search_bp)

    @app.route('/health', methods=['GET'])
    def health_check():
        db_status = "online" if Database.check_connection() else "offline_fallback"
        return {"status": "ok", "app": "CareerAI", "version": "1.0", "database": db_status}, 200

    # Error Handlers
    @app.errorhandler(404)
    def page_not_found(e):
        if request.path.startswith('/api/') or request.is_json:
            return jsonify({'success': False, 'error': 'Requested resource was not found'}), 404
        return render_template('404.html'), 404

    @app.errorhandler(403)
    def forbidden(e):
        if request.path.startswith('/api/') or request.is_json:
            return jsonify({'success': False, 'error': 'Access forbidden'}), 403
        return render_template('403.html'), 403

    @app.errorhandler(500)
    def internal_server_error(e):
        if request.path.startswith('/api/') or request.is_json:
            return jsonify({'success': False, 'error': 'An internal server error occurred'}), 500
        return render_template('500.html'), 500

    return app

app = create_app()

if __name__ == '__main__':
    # Initialize DB Schema if database server is connected
    if Database.check_connection():
        Database.initialize_schema()

    app.run(host='0.0.0.0', port=5000, debug=Config.DEBUG)

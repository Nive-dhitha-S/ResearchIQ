"""
ResearchIQ — Main Flask Application
"""
import os
import logging
from flask import Flask, session, redirect, url_for
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger(__name__)


def create_app():
    app = Flask(__name__)
    app.secret_key = os.getenv('FLASK_SECRET_KEY', 'dev-secret-change-me')
    app.config['SESSION_TYPE'] = 'filesystem'
    app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB

    from modules.database import init_app_db
    init_app_db(app)

    # Register blueprints
    from routes.auth import auth_bp
    from routes.search import search_bp
    from routes.papers import papers_bp
    from routes.plagiarism import plagiarism_bp
    from routes.admin import admin_bp
    from routes.api import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(search_bp)
    app.register_blueprint(papers_bp)
    app.register_blueprint(plagiarism_bp)
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(api_bp, url_prefix='/api')

    @app.route('/')
    def index():
        if 'user_id' in session:
            return redirect(url_for('search.dashboard'))
        return redirect(url_for('auth.login'))

    @app.errorhandler(404)
    def not_found(e):
        from flask import render_template
        return render_template('404.html'), 404

    @app.errorhandler(500)
    def server_error(e):
        from flask import render_template
        return render_template('500.html'), 500

    with app.app_context():
        try:
            from modules.database import get_db, ensure_schema
            db = get_db()
            ensure_schema(db)
            logger.info("Database schema verified")
        except Exception as e:
            logger.error(f"DB init error: {e}")

        try:
            from modules.vector_retrieval import load_faiss_index, index_status
            status = index_status()
            if status['loaded']:
                logger.info(f"FAISS index loaded: {status['total_vectors']} vectors")
            else:
                logger.warning("FAISS index not found — run: flask build-index")
        except Exception as e:
            logger.warning(f"FAISS load warning: {e}")

    # CLI command to build FAISS index
    @app.cli.command('build-index')
    def build_index():
        """Build FAISS index from database papers."""
        from modules.database import get_db
        from modules.vector_retrieval import build_faiss_index
        logger.info("Building FAISS index...")
        db = get_db()
        build_faiss_index(db)
        logger.info("FAISS index built successfully!")

    # CLI command to create admin user
    @app.cli.command('create-admin')
    def create_admin_cmd():
        """Create an admin user."""
        from modules.database import get_db, create_user, get_user_by_email
        from flask_bcrypt import Bcrypt
        bcrypt = Bcrypt(app)

        email = input("Admin email: ")
        name = input("Admin name: ")
        password = input("Password: ")

        db = get_db()
        existing = get_user_by_email(db, email)
        if existing:
            print(f"User {email} already exists.")
            return

        hashed = bcrypt.generate_password_hash(password).decode('utf-8')
        uid = create_user(db, name, email, hashed, role='admin')
        print(f"Admin created with ID: {uid}")

    return app


app = create_app()

if __name__ == '__main__':
    app.run(debug=os.getenv('FLASK_DEBUG', '0') == '1', host='0.0.0.0', port=5000)

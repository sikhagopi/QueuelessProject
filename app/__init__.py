import os
from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_socketio import SocketIO
from app.config import config_by_name

# Initialize Flask extensions (Unbound to app for application factory pattern)
db = SQLAlchemy()
login_manager = LoginManager()
socketio = SocketIO()


def create_app(config_name=None):
    """
    Application Factory: Creates and configures the Flask application instance.
    """
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')

    app = Flask(__name__)
    
    # Load configuration
    app.config.from_object(config_by_name.get(config_name, config_by_name['default']))
    
    # Initialize Extensions
    db.init_app(app)
    
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'warning'
    
    @login_manager.user_loader
    def load_user(user_id):
        from app.models import User
        return User.query.get(int(user_id))
    
    # Initialize SocketIO with cross-origin support and threading async mode
    socketio.init_app(
        app,
        cors_allowed_origins="*",
        async_mode=app.config.get('SOCKETIO_ASYNC_MODE', 'threading'),
        manage_session=False
    )
    
    # Register Modular Blueprints
    from app.routes.main import main_bp
    from app.routes.auth import auth_bp
    from app.routes.customer import customer_bp
    from app.routes.staff import staff_bp
    from app.routes.admin import admin_bp
    
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(customer_bp, url_prefix='/customer')
    app.register_blueprint(staff_bp, url_prefix='/staff')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    
    # Register WebSocket SocketIO Event Handlers
    from app.sockets import queue_events
    queue_events.init_socketio_events(socketio)
    
    # Context Processor for Global Template Variables
    @app.context_processor
    def inject_globals():
        return {
            'app_name': 'QueueLess',
            'app_version': '1.0.0',
            'current_year': 2026
        }
    
    # Error Handlers
    @app.errorhandler(403)
    def forbidden(error):
        return render_template('errors/403.html'), 403

    @app.errorhandler(404)
    def not_found(error):
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template('errors/500.html'), 500

    return app

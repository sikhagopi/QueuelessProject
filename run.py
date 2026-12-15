import os
from app import create_app, socketio

# Instantiate application using environment config or default to development
config_name = os.environ.get('FLASK_ENV', 'development')
app = create_app(config_name)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    host = os.environ.get('HOST', '127.0.0.1')
    
    print("\n" + "=" * 60)
    print("🚀  QueueLess - Smart Queue Management System")
    print(f"📡  Environment : {config_name}")
    print(f"🌐  Server Host : http://{host}:{port}")
    print(f"⚡  Real-Time   : Flask-SocketIO (Async: {app.config.get('SOCKETIO_ASYNC_MODE')})")
    print("=" * 60 + "\n")
    
    # Run application with SocketIO
    socketio.run(
        app,
        host=host,
        port=port,
        debug=app.config.get('DEBUG', True),
        allow_unsafe_werkzeug=True
    )

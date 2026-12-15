from flask import request
from flask_socketio import emit, join_room, leave_room
from app import socketio


def init_socketio_events(sio):
    """
    Registers WebSocket event handlers for real-time queue management.
    """

    @sio.on('connect')
    def handle_connect():
        """Client connection event."""
        emit('connected', {'message': 'Connected to QueueLess Real-time Server', 'sid': request.sid})

    @sio.on('disconnect')
    def handle_disconnect():
        """Client disconnection event."""
        pass

    @sio.on('join_centre_room')
    def handle_join_centre(data):
        """Allows clients (TV screens, customers, staff) to join a specific centre room."""
        centre_id = data.get('centre_id', 1)
        if centre_id:
            room = f"centre_{centre_id}"
            join_room(room)
            emit('room_joined', {'room': room}, room=request.sid)

    @sio.on('leave_centre_room')
    def handle_leave_centre(data):
        """Allows clients to leave a specific centre room."""
        centre_id = data.get('centre_id', 1)
        if centre_id:
            room = f"centre_{centre_id}"
            leave_room(room)


def broadcast_queue_update(centre_id=1, payload=None):
    """
    Utility to broadcast queue updates across all connected clients in real time.
    """
    if payload is None:
        payload = {}
    payload['centre_id'] = centre_id
    socketio.emit('queue_updated', payload, room=f"centre_{centre_id}")
    socketio.emit('queue_updated', payload)  # Global fallback


def broadcast_token_called(token_number, counter_name, service_name, centre_id=1):
    """
    Broadcasts audio-visual chime and call out for TV displays and customer tracking.
    """
    payload = {
        'token_number': token_number,
        'counter_name': counter_name,
        'service_name': service_name,
        'centre_id': centre_id
    }
    socketio.emit('token_called', payload, room=f"centre_{centre_id}")
    socketio.emit('token_called', payload)  # Global broadcast

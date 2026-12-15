from datetime import datetime, date
from app import db
from app.models import Token, Service, Counter, ServiceLog, ServiceCentre, StaffCounter
from app.sockets.queue_events import broadcast_queue_update, broadcast_token_called


def generate_token(service_id, customer_name=None, customer_phone=None, customer_id=None):
    """
    Generates a new token for the given service with automatic sequence numbering.
    Example: Prefix 'A' -> 'A-101', 'A-102'...
    """
    service = Service.query.get_or_404(service_id)
    centre = service.centre

    # Calculate sequence for today
    today_start = datetime.combine(date.today(), datetime.min.time())
    today_tokens_count = Token.query.filter(
        Token.service_id == service.id,
        Token.issued_at >= today_start
    ).count()

    sequence = 101 + today_tokens_count
    token_number = f"{service.prefix}-{sequence}"

    # Default customer name if empty
    if not customer_name:
        customer_name = "Guest Visitor"

    new_token = Token(
        token_number=token_number,
        centre_id=centre.id,
        service_id=service.id,
        customer_id=customer_id,
        status='PENDING',
        priority=0,
        customer_name=customer_name,
        customer_phone=customer_phone,
        issued_at=datetime.utcnow()
    )

    db.session.add(new_token)
    db.session.flush()

    # Create service log
    log = ServiceLog(
        token_id=new_token.id,
        action='TOKEN_ISSUED',
        performed_by=customer_id,
        details=f"Token {token_number} issued for {service.name}"
    )
    db.session.add(log)
    db.session.commit()

    # Real-time WebSocket broadcast
    broadcast_queue_update(centre.id, {'action': 'NEW_TOKEN', 'token': token_number})

    return new_token


def get_token_wait_info(token):
    """
    Computes waiting details for a given token:
    - Position in queue (how many pending ahead)
    - Estimated wait time in minutes
    - Currently serving token at matching counters
    """
    service = token.service
    
    # Count pending ahead
    pending_ahead = Token.query.filter(
        Token.service_id == service.id,
        Token.status == 'PENDING',
        Token.issued_at < token.issued_at
    ).count()

    estimated_wait_minutes = pending_ahead * service.estimated_time_minutes

    # Find token currently being called/served for this service or centre
    active_token = Token.query.filter(
        Token.centre_id == token.centre_id,
        Token.status.in_(['CALLED', 'SERVING'])
    ).order_by(Token.called_at.desc()).first()

    return {
        'pending_ahead': pending_ahead,
        'estimated_wait_minutes': max(estimated_wait_minutes, 0),
        'active_token_number': active_token.token_number if active_token else 'None',
        'active_counter': active_token.counter.name if active_token and active_token.counter else 'Waiting'
    }


def call_next_token(counter_id, staff_user_id):
    """
    Calls the next available PENDING token for counter's centre.
    """
    counter = Counter.query.get_or_404(counter_id)

    # Next pending token: ordered by priority desc, then issued_at asc
    next_token = Token.query.filter(
        Token.centre_id == counter.centre_id,
        Token.status == 'PENDING'
    ).order_by(Token.priority.desc(), Token.issued_at.asc()).first()

    if not next_token:
        return None

    next_token.status = 'CALLED'
    next_token.counter_id = counter.id
    next_token.staff_id = staff_user_id
    next_token.called_at = datetime.utcnow()

    log = ServiceLog(
        token_id=next_token.id,
        action='TOKEN_CALLED',
        performed_by=staff_user_id,
        details=f"Called to {counter.name} ({counter.counter_number})"
    )
    db.session.add(log)
    db.session.commit()

    # Real-time broadcasts
    broadcast_token_called(
        token_number=next_token.token_number,
        counter_name=f"{counter.counter_number} - {counter.name}",
        service_name=next_token.service.name,
        centre_id=counter.centre_id
    )
    broadcast_queue_update(counter.centre_id, {'action': 'TOKEN_CALLED', 'token': next_token.token_number})

    return next_token


def recall_token(token_id, staff_user_id):
    """
    Re-announces / chimes an already called token.
    """
    token = Token.query.get_or_404(token_id)
    counter = token.counter
    counter_name = f"{counter.counter_number} - {counter.name}" if counter else "Counter"

    log = ServiceLog(
        token_id=token.id,
        action='TOKEN_RECALLED',
        performed_by=staff_user_id,
        details=f"Recalled to {counter_name}"
    )
    db.session.add(log)
    db.session.commit()

    broadcast_token_called(
        token_number=token.token_number,
        counter_name=counter_name,
        service_name=token.service.name,
        centre_id=token.centre_id
    )
    return token


def start_serving_token(token_id, staff_user_id):
    """
    Marks a called token as SERVING.
    """
    token = Token.query.get_or_404(token_id)
    token.status = 'SERVING'
    token.served_at = datetime.utcnow()

    log = ServiceLog(
        token_id=token.id,
        action='SERVING_STARTED',
        performed_by=staff_user_id,
        details="Customer arrived at counter, service started"
    )
    db.session.add(log)
    db.session.commit()

    broadcast_queue_update(token.centre_id, {'action': 'SERVING_STARTED', 'token': token.token_number})
    return token


def complete_token(token_id, staff_user_id, notes=None):
    """
    Marks token as COMPLETED.
    """
    token = Token.query.get_or_404(token_id)
    token.status = 'COMPLETED'
    token.completed_at = datetime.utcnow()
    if notes:
        token.notes = notes

    log = ServiceLog(
        token_id=token.id,
        action='TOKEN_COMPLETED',
        performed_by=staff_user_id,
        details=f"Service successfully completed. Notes: {notes or 'N/A'}"
    )
    db.session.add(log)
    db.session.commit()

    broadcast_queue_update(token.centre_id, {'action': 'TOKEN_COMPLETED', 'token': token.token_number})
    return token


def mark_no_show(token_id, staff_user_id):
    """
    Marks token as NO_SHOW if customer did not arrive.
    """
    token = Token.query.get_or_404(token_id)
    token.status = 'NO_SHOW'
    token.completed_at = datetime.utcnow()

    log = ServiceLog(
        token_id=token.id,
        action='TOKEN_NO_SHOW',
        performed_by=staff_user_id,
        details="Customer did not appear at counter"
    )
    db.session.add(log)
    db.session.commit()

    broadcast_queue_update(token.centre_id, {'action': 'TOKEN_NO_SHOW', 'token': token.token_number})
    return token


def cancel_token(token_id, user_id=None):
    """
    Cancels a pending token.
    """
    token = Token.query.get_or_404(token_id)
    if token.status != 'PENDING':
        return False

    token.status = 'CANCELLED'
    token.completed_at = datetime.utcnow()

    log = ServiceLog(
        token_id=token.id,
        action='TOKEN_CANCELLED',
        performed_by=user_id,
        details="Token cancelled by customer or operator"
    )
    db.session.add(log)
    db.session.commit()

    broadcast_queue_update(token.centre_id, {'action': 'TOKEN_CANCELLED', 'token': token.token_number})
    return True

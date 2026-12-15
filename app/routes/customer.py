from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import current_user
from app.models import Service, ServiceCentre, Token
from app.services.queue_service import generate_token, get_token_wait_info, cancel_token

customer_bp = Blueprint('customer', __name__)


@customer_bp.route('/')
def index():
    """Customer portal dashboard: view available services and current customer tokens."""
    centre = ServiceCentre.query.first()
    services = Service.query.filter_by(is_active=True).all()

    # Calculate queue depth for each service
    service_stats = []
    for s in services:
        waiting_count = Token.query.filter_by(service_id=s.id, status='PENDING').count()
        service_stats.append({
            'service': s,
            'waiting': waiting_count,
            'est_wait': waiting_count * s.estimated_time_minutes
        })

    # User's recent tokens if logged in
    my_tokens = []
    if current_user.is_authenticated:
        my_tokens = Token.query.filter_by(customer_id=current_user.id).order_by(Token.issued_at.desc()).limit(10).all()

    return render_template(
        'customer/index.html',
        centre=centre,
        service_stats=service_stats,
        my_tokens=my_tokens
    )


@customer_bp.route('/take-token/<int:service_id>', methods=['GET', 'POST'])
def take_token(service_id):
    """Digital token generation view and action."""
    service = Service.query.get_or_404(service_id)

    if request.method == 'POST':
        customer_name = request.form.get('customer_name', '').strip()
        customer_phone = request.form.get('customer_phone', '').strip()

        if current_user.is_authenticated:
            customer_id = current_user.id
            if not customer_name:
                customer_name = current_user.full_name
            if not customer_phone:
                customer_phone = current_user.phone
        else:
            customer_id = None
            if not customer_name:
                customer_name = "Visitor"

        token = generate_token(
            service_id=service.id,
            customer_name=customer_name,
            customer_phone=customer_phone,
            customer_id=customer_id
        )

        flash(f'Token {token.token_number} generated successfully!', 'success')
        return redirect(url_for('customer.live_queue', token_number=token.token_number))

    waiting_count = Token.query.filter_by(service_id=service.id, status='PENDING').count()
    est_wait = waiting_count * service.estimated_time_minutes

    return render_template(
        'customer/take_token.html',
        service=service,
        waiting_count=waiting_count,
        est_wait=est_wait
    )


@customer_bp.route('/live/<token_number>')
def live_queue(token_number):
    """Live queue status & waiting time tracker."""
    token = Token.query.filter_by(token_number=token_number).first_or_404()
    wait_info = get_token_wait_info(token)

    return render_template(
        'customer/live_queue.html',
        token=token,
        wait_info=wait_info
    )


@customer_bp.route('/api/status/<token_number>')
def api_status(token_number):
    """JSON API for real-time tracking polling/refresh."""
    token = Token.query.filter_by(token_number=token_number).first()
    if not token:
        return jsonify({'error': 'Token not found'}), 404

    wait_info = get_token_wait_info(token)

    return jsonify({
        'token_number': token.token_number,
        'status': token.status,
        'service_name': token.service.name,
        'counter': token.counter.name if token.counter else None,
        'counter_number': token.counter.counter_number if token.counter else None,
        'pending_ahead': wait_info['pending_ahead'],
        'estimated_wait_minutes': wait_info['estimated_wait_minutes'],
        'called_at': token.called_at.strftime('%H:%M:%S') if token.called_at else None,
        'served_at': token.served_at.strftime('%H:%M:%S') if token.served_at else None,
        'completed_at': token.completed_at.strftime('%H:%M:%S') if token.completed_at else None
    })


@customer_bp.route('/cancel/<int:token_id>', methods=['POST'])
def cancel(token_id):
    """Cancel customer's pending token."""
    user_id = current_user.id if current_user.is_authenticated else None
    success = cancel_token(token_id, user_id=user_id)
    if success:
        flash('Your queue token has been cancelled.', 'info')
    else:
        flash('Could not cancel token (it may already be called or completed).', 'warning')
    return redirect(url_for('customer.index'))

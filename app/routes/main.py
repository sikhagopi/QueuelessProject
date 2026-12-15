from flask import Blueprint, render_template, jsonify
from app import db
from app.models import ServiceCentre, Counter, Token

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    """Public home/landing page."""
    from app.models import Service, Counter
    centre = ServiceCentre.query.first()
    services = Service.query.filter_by(is_active=True).all()
    counters = Counter.query.filter_by(is_active=True).all()
    total_waiting = Token.query.filter_by(status='PENDING').count()
    total_served = Token.query.filter_by(status='COMPLETED').count()

    return render_template(
        'index.html',
        centre=centre,
        services=services,
        counters=counters,
        total_waiting=total_waiting,
        total_served=total_served
    )


@main_bp.route('/about')
def about():
    """About & system features overview page."""
    return render_template('about.html')


@main_bp.route('/display')
def display():
    """Public Waiting Hall TV Display screen."""
    centre = ServiceCentre.query.first()
    return render_template('display/tv_display.html', centre=centre)


@main_bp.route('/api/display-data')
def api_display_data():
    """Real-time data feed for TV Display screens."""
    centre = ServiceCentre.query.first()
    if not centre:
        return jsonify({'counters': [], 'waiting': []})

    counters = Counter.query.filter_by(centre_id=centre.id, is_active=True).all()
    counter_data = []
    for c in counters:
        active_t = Token.query.filter(
            Token.counter_id == c.id,
            Token.status.in_(['CALLED', 'SERVING'])
        ).order_by(Token.called_at.desc()).first()

        counter_data.append({
            'counter_id': c.id,
            'counter_number': c.counter_number,
            'counter_name': c.name,
            'token_number': active_t.token_number if active_t else '---',
            'service_name': active_t.service.name if active_t else 'Ready / Idle',
            'status': active_t.status if active_t else 'IDLE',
            'customer_name': active_t.customer_name if active_t else ''
        })

    waiting_tokens = Token.query.filter(
        Token.centre_id == centre.id,
        Token.status == 'PENDING'
    ).order_by(Token.priority.desc(), Token.issued_at.asc()).limit(15).all()

    waiting_data = [{
        'token_number': t.token_number,
        'service_name': t.service.name,
        'prefix': t.service.prefix
    } for t in waiting_tokens]

    return jsonify({
        'centre_name': centre.name,
        'counters': counter_data,
        'waiting': waiting_data
    })


@main_bp.route('/health')
def health_check():
    """System health check endpoint for monitoring."""
    db_status = "connected"
    try:
        db.session.execute(db.text("SELECT 1"))
    except Exception as e:
        db_status = f"disconnected: {str(e)}"

    return jsonify({
        "status": "online",
        "service": "QueueLess Smart Queue Management",
        "database": db_status
    }), 200

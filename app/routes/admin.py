from datetime import datetime, date
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from werkzeug.security import generate_password_hash
from app import db
from app.models import ServiceCentre, Service, Counter, User, Role, Token, ServiceLog, StaffCounter
from app.routes.auth import admin_required
from app.sockets.queue_events import broadcast_queue_update

admin_bp = Blueprint('admin', __name__)


@admin_bp.route('/')
@admin_bp.route('/dashboard')
@admin_required
def index():
    """Admin summary dashboard with live analytics and operational controls."""
    centre = ServiceCentre.query.first()
    
    # Date bounds for today
    today_start = datetime.combine(date.today(), datetime.min.time())

    # Summary metrics
    total_issued = Token.query.filter(Token.issued_at >= today_start).count()
    waiting_count = Token.query.filter(Token.status == 'PENDING').count()
    serving_count = Token.query.filter(Token.status.in_(['CALLED', 'SERVING'])).count()
    completed_count = Token.query.filter(Token.status == 'COMPLETED', Token.completed_at >= today_start).count()
    no_show_count = Token.query.filter(Token.status == 'NO_SHOW', Token.completed_at >= today_start).count()

    active_counters = Counter.query.filter_by(is_active=True).all()
    active_services = Service.query.all()

    # Per-service breakdown
    service_stats = []
    service_labels = []
    service_counts = []
    for s in active_services:
        count = Token.query.filter(Token.service_id == s.id, Token.issued_at >= today_start).count()
        service_stats.append({
            'service': s,
            'count': count,
            'waiting': Token.query.filter_by(service_id=s.id, status='PENDING').count()
        })
        service_labels.append(s.name)
        service_counts.append(count)

    # Recent activity logs
    recent_logs = ServiceLog.query.order_by(ServiceLog.timestamp.desc()).limit(15).all()

    return render_template(
        'admin/dashboard.html',
        centre=centre,
        total_issued=total_issued,
        waiting_count=waiting_count,
        serving_count=serving_count,
        completed_count=completed_count,
        no_show_count=no_show_count,
        active_counters=active_counters,
        active_services=active_services,
        service_stats=service_stats,
        service_labels=service_labels,
        service_counts=service_counts,
        recent_logs=recent_logs
    )


@admin_bp.route('/services/create', methods=['POST'])
@admin_required
def create_service():
    """Add a new service to the centre."""
    name = request.form.get('name', '').strip()
    prefix = request.form.get('prefix', '').strip().upper()
    est_time = request.form.get('estimated_time_minutes', type=int) or 10
    description = request.form.get('description', '').strip()

    centre = ServiceCentre.query.first()
    if not name or not prefix or not centre:
        flash('Service name and prefix are required.', 'warning')
        return redirect(url_for('admin.index'))

    existing = Service.query.filter_by(centre_id=centre.id, prefix=prefix).first()
    if existing:
        flash(f'Service prefix {prefix} is already assigned to {existing.name}.', 'danger')
        return redirect(url_for('admin.index'))

    new_service = Service(
        centre_id=centre.id,
        name=name,
        prefix=prefix,
        estimated_time_minutes=est_time,
        description=description,
        is_active=True
    )
    db.session.add(new_service)
    db.session.commit()

    flash(f'Service "{name}" ({prefix}) created successfully!', 'success')
    return redirect(url_for('admin.index'))


@admin_bp.route('/services/<int:service_id>/toggle', methods=['POST'])
@admin_required
def toggle_service(service_id):
    """Toggle service availability."""
    service = Service.query.get_or_404(service_id)
    service.is_active = not service.is_active
    db.session.commit()
    flash(f'Service {service.name} status updated.', 'info')
    return redirect(url_for('admin.index'))


@admin_bp.route('/counters/create', methods=['POST'])
@admin_required
def create_counter():
    """Add a new counter to the centre."""
    counter_number = request.form.get('counter_number', '').strip().upper()
    name = request.form.get('name', '').strip()

    centre = ServiceCentre.query.first()
    if not counter_number or not name or not centre:
        flash('Counter number and label are required.', 'warning')
        return redirect(url_for('admin.index'))

    existing = Counter.query.filter_by(centre_id=centre.id, counter_number=counter_number).first()
    if existing:
        flash(f'Counter number {counter_number} already exists.', 'danger')
        return redirect(url_for('admin.index'))

    new_counter = Counter(
        centre_id=centre.id,
        counter_number=counter_number,
        name=name,
        is_active=True
    )
    db.session.add(new_counter)
    db.session.commit()

    flash(f'Counter "{counter_number} - {name}" created successfully!', 'success')
    return redirect(url_for('admin.index'))


@admin_bp.route('/counters/<int:counter_id>/toggle', methods=['POST'])
@admin_required
def toggle_counter(counter_id):
    """Toggle counter operational status."""
    counter = Counter.query.get_or_404(counter_id)
    counter.is_active = not counter.is_active
    db.session.commit()
    flash(f'Counter {counter.counter_number} status updated.', 'info')
    return redirect(url_for('admin.index'))


@admin_bp.route('/users')
@admin_required
def users():
    """User and staff management view."""
    all_users = User.query.order_by(User.created_at.desc()).all()
    roles = Role.query.all()
    return render_template('admin/users.html', users=all_users, roles=roles)


@admin_bp.route('/users/create-staff', methods=['POST'])
@admin_required
def create_staff():
    """Create a new staff user."""
    full_name = request.form.get('full_name', '').strip()
    email = request.form.get('email', '').strip().lower()
    password = request.form.get('password', '')
    role_name = request.form.get('role_name', 'STAFF')

    if not full_name or not email or not password:
        flash('Please fill in all required fields.', 'warning')
        return redirect(url_for('admin.users'))

    if User.query.filter_by(email=email).first():
        flash('An account with this email already exists.', 'danger')
        return redirect(url_for('admin.users'))

    role = Role.query.filter_by(name=role_name).first()
    new_user = User(
        full_name=full_name,
        email=email,
        role_id=role.id,
        password_hash=generate_password_hash(password)
    )
    db.session.add(new_user)
    db.session.commit()

    flash(f'User {full_name} ({role_name}) created successfully!', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>/toggle', methods=['POST'])
@admin_required
def toggle_user(user_id):
    """Activate or deactivate user account."""
    user = User.query.get_or_404(user_id)
    user.is_active = not user.is_active
    db.session.commit()
    flash(f'User {user.full_name} status updated.', 'info')
    return redirect(url_for('admin.users'))

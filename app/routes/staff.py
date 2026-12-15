from datetime import datetime, date
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import current_user, login_required
from app import db
from app.models import Counter, StaffCounter, Token, ServiceCentre
from app.routes.auth import staff_required
from app.services.queue_service import (
    call_next_token,
    recall_token,
    start_serving_token,
    complete_token,
    mark_no_show
)

staff_bp = Blueprint('staff', __name__)


@staff_bp.route('/')
@staff_bp.route('/dashboard')
@staff_required
def index():
    """Staff counter workstation interface."""
    # Find active assignment for this staff member
    assignment = StaffCounter.query.filter_by(user_id=current_user.id, is_active=True).first()
    
    centre = ServiceCentre.query.first()
    all_counters = Counter.query.filter_by(centre_id=centre.id, is_active=True).all() if centre else []

    if not assignment:
        # Prompt staff to choose counter
        return render_template(
            'staff/select_counter.html',
            counters=all_counters,
            centre=centre
        )

    counter = assignment.counter

    # Current active token at this counter (CALLED or SERVING)
    active_token = Token.query.filter(
        Token.counter_id == counter.id,
        Token.status.in_(['CALLED', 'SERVING'])
    ).first()

    # Waiting queue for this centre
    waiting_tokens = Token.query.filter(
        Token.centre_id == counter.centre_id,
        Token.status == 'PENDING'
    ).order_by(Token.priority.desc(), Token.issued_at.asc()).all()

    # Tokens served today by this staff member
    today_start = datetime.combine(date.today(), datetime.min.time())
    completed_today = Token.query.filter(
        Token.staff_id == current_user.id,
        Token.status == 'COMPLETED',
        Token.completed_at >= today_start
    ).order_by(Token.completed_at.desc()).all()

    return render_template(
        'staff/dashboard.html',
        counter=counter,
        active_token=active_token,
        waiting_tokens=waiting_tokens,
        completed_today=completed_today,
        centre=centre
    )


@staff_bp.route('/assign-counter', methods=['POST'])
@staff_required
def assign_counter():
    """Assign current staff to a chosen service counter."""
    counter_id = request.form.get('counter_id', type=int)
    counter = Counter.query.get_or_404(counter_id)

    # Release any active assignment for this user
    active_assignments = StaffCounter.query.filter_by(user_id=current_user.id, is_active=True).all()
    for a in active_assignments:
        a.is_active = False
        a.released_at = datetime.utcnow()

    # Release any active assignment on this counter by another user
    counter_assignments = StaffCounter.query.filter_by(counter_id=counter.id, is_active=True).all()
    for ca in counter_assignments:
        ca.is_active = False
        ca.released_at = datetime.utcnow()

    new_assignment = StaffCounter(
        user_id=current_user.id,
        counter_id=counter.id,
        is_active=True,
        assigned_at=datetime.utcnow()
    )
    db.session.add(new_assignment)
    db.session.commit()

    flash(f'Station opened at Counter {counter.counter_number} ({counter.name}).', 'success')
    return redirect(url_for('staff.index'))


@staff_bp.route('/release-counter', methods=['POST'])
@staff_required
def release_counter():
    """Close station and release counter."""
    active_assignments = StaffCounter.query.filter_by(user_id=current_user.id, is_active=True).all()
    for a in active_assignments:
        a.is_active = False
        a.released_at = datetime.utcnow()
    db.session.commit()

    flash('Counter station closed successfully.', 'info')
    return redirect(url_for('staff.index'))


@staff_bp.route('/call-next', methods=['POST'])
@staff_required
def call_next():
    """Call the next pending customer to this counter."""
    assignment = StaffCounter.query.filter_by(user_id=current_user.id, is_active=True).first()
    if not assignment:
        flash('Please select an active counter first.', 'warning')
        return redirect(url_for('staff.index'))

    # If there is already an active token, complete it first
    active_token = Token.query.filter(
        Token.counter_id == assignment.counter_id,
        Token.status.in_(['CALLED', 'SERVING'])
    ).first()

    if active_token:
        complete_token(active_token.id, current_user.id, notes="Auto-completed on calling next")

    token = call_next_token(assignment.counter_id, current_user.id)
    if token:
        flash(f'Called Token {token.token_number} ({token.service.name}).', 'success')
    else:
        flash('No pending customers in queue!', 'info')

    return redirect(url_for('staff.index'))


@staff_bp.route('/recall/<int:token_id>', methods=['POST'])
@staff_required
def recall(token_id):
    """Re-ring/chime the currently called token on public display."""
    recall_token(token_id, current_user.id)
    flash('Token re-announced on display and audio.', 'info')
    return redirect(url_for('staff.index'))


@staff_bp.route('/start-serving/<int:token_id>', methods=['POST'])
@staff_required
def start_serving(token_id):
    """Mark called token as currently serving."""
    start_serving_token(token_id, current_user.id)
    flash('Customer marked as serving.', 'success')
    return redirect(url_for('staff.index'))


@staff_bp.route('/complete/<int:token_id>', methods=['POST'])
@staff_required
def complete(token_id):
    """Complete service for current customer."""
    notes = request.form.get('notes', '').strip()
    complete_token(token_id, current_user.id, notes=notes)
    flash('Service completed successfully.', 'success')
    return redirect(url_for('staff.index'))


@staff_bp.route('/no-show/<int:token_id>', methods=['POST'])
@staff_required
def no_show(token_id):
    """Mark customer as no-show."""
    mark_no_show(token_id, current_user.id)
    flash('Customer marked as No-Show.', 'warning')
    return redirect(url_for('staff.index'))

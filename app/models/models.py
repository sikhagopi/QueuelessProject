from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db


class Role(db.Model):
    __tablename__ = 'roles'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(50), nullable=False, unique=True)
    description = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    users = db.relationship('User', backref='role', lazy=True)

    def __repr__(self):
        return f'<Role {self.name}>'


class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    role_id = db.Column(db.Integer, db.ForeignKey('roles.id'), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True, index=True)
    phone = db.Column(db.String(20), nullable=True)
    password_hash = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    counter_assignments = db.relationship('StaffCounter', backref='user', lazy=True)
    tokens_served = db.relationship('Token', foreign_keys='Token.staff_id', backref='staff', lazy=True)
    tokens_requested = db.relationship('Token', foreign_keys='Token.customer_id', backref='customer', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self):
        return self.role and self.role.name == 'ADMIN'

    @property
    def is_staff(self):
        return self.role and self.role.name == 'STAFF'

    @property
    def is_customer(self):
        return self.role and self.role.name == 'CUSTOMER'

    def __repr__(self):
        return f'<User {self.email}>'


class ServiceCentre(db.Model):
    __tablename__ = 'service_centres'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(150), nullable=False)
    code = db.Column(db.String(20), nullable=False, unique=True, index=True)
    address = db.Column(db.String(255), nullable=True)
    city = db.Column(db.String(100), nullable=True)
    phone = db.Column(db.String(30), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    services = db.relationship('Service', backref='centre', cascade='all, delete-orphan', lazy=True)
    counters = db.relationship('Counter', backref='centre', cascade='all, delete-orphan', lazy=True)
    tokens = db.relationship('Token', backref='centre', cascade='all, delete-orphan', lazy=True)

    def __repr__(self):
        return f'<ServiceCentre {self.name}>'


class Service(db.Model):
    __tablename__ = 'services'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    centre_id = db.Column(db.Integer, db.ForeignKey('service_centres.id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    prefix = db.Column(db.String(5), nullable=False, default='T')
    estimated_time_minutes = db.Column(db.Integer, nullable=False, default=10)
    description = db.Column(db.Text, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    tokens = db.relationship('Token', backref='service', cascade='all, delete-orphan', lazy=True)

    def __repr__(self):
        return f'<Service {self.name} ({self.prefix})>'


class Counter(db.Model):
    __tablename__ = 'counters'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    centre_id = db.Column(db.Integer, db.ForeignKey('service_centres.id', ondelete='CASCADE'), nullable=False)
    counter_number = db.Column(db.String(20), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    assignments = db.relationship('StaffCounter', backref='counter', cascade='all, delete-orphan', lazy=True)
    tokens = db.relationship('Token', backref='counter', lazy=True)

    __table_args__ = (
        db.UniqueConstraint('centre_id', 'counter_number', name='uq_centre_counter'),
    )

    def active_staff(self):
        assignment = StaffCounter.query.filter_by(counter_id=self.id, is_active=True).first()
        return assignment.user if assignment else None

    def __repr__(self):
        return f'<Counter {self.counter_number}: {self.name}>'


class StaffCounter(db.Model):
    __tablename__ = 'staff_counters'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    counter_id = db.Column(db.Integer, db.ForeignKey('counters.id', ondelete='CASCADE'), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    assigned_at = db.Column(db.DateTime, default=datetime.utcnow)
    released_at = db.Column(db.DateTime, nullable=True)

    def __repr__(self):
        return f'<StaffCounter User:{self.user_id} -> Counter:{self.counter_id}>'


class Token(db.Model):
    __tablename__ = 'tokens'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    token_number = db.Column(db.String(20), nullable=False, index=True)
    centre_id = db.Column(db.Integer, db.ForeignKey('service_centres.id', ondelete='CASCADE'), nullable=False)
    service_id = db.Column(db.Integer, db.ForeignKey('services.id', ondelete='CASCADE'), nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    counter_id = db.Column(db.Integer, db.ForeignKey('counters.id', ondelete='SET NULL'), nullable=True)
    staff_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    status = db.Column(db.String(20), nullable=False, default='PENDING', index=True)
    priority = db.Column(db.Integer, nullable=False, default=0)
    issued_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    called_at = db.Column(db.DateTime, nullable=True)
    served_at = db.Column(db.DateTime, nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    customer_name = db.Column(db.String(100), nullable=True)
    customer_phone = db.Column(db.String(20), nullable=True)
    notes = db.Column(db.String(255), nullable=True)

    logs = db.relationship('ServiceLog', backref='token', cascade='all, delete-orphan', lazy=True)

    def __repr__(self):
        return f'<Token {self.token_number} [{self.status}]>'


class ServiceLog(db.Model):
    __tablename__ = 'service_logs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    token_id = db.Column(db.Integer, db.ForeignKey('tokens.id', ondelete='CASCADE'), nullable=False)
    action = db.Column(db.String(50), nullable=False)
    performed_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    details = db.Column(db.Text, nullable=True)

    performer = db.relationship('User', foreign_keys=[performed_by], lazy=True)

    def __repr__(self):
        return f'<ServiceLog Token:{self.token_id} Action:{self.action}>'

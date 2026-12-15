import os
import sys

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from werkzeug.security import generate_password_hash
from app import create_app, db
from app.models import Role, User, ServiceCentre, Service, Counter, StaffCounter, Token, ServiceLog


def seed_database():
    app = create_app()
    with app.app_context():
        # Create all tables
        db.create_all()

        # 1. Seed Roles
        roles_data = [
            {'name': 'ADMIN', 'description': 'System Administrator with full management & analytics access'},
            {'name': 'STAFF', 'description': 'Service Counter Operator managing queue flow'},
            {'name': 'CUSTOMER', 'description': 'End-user / Visitor booking and tracking tokens'}
        ]

        roles_dict = {}
        for r_data in roles_data:
            role = Role.query.filter_by(name=r_data['name']).first()
            if not role:
                role = Role(name=r_data['name'], description=r_data['description'])
                db.session.add(role)
                db.session.flush()
            roles_dict[r_data['name']] = role

        # 2. Seed Users
        users_data = [
            {
                'email': 'admin@queueless.com',
                'full_name': 'System Administrator',
                'role': roles_dict['ADMIN'],
                'password': 'Admin@123',
                'phone': '+1-555-0100'
            },
            {
                'email': 'staff@queueless.com',
                'full_name': 'Counter Staff One',
                'role': roles_dict['STAFF'],
                'password': 'Staff@123',
                'phone': '+1-555-0101'
            },
            {
                'email': 'customer@queueless.com',
                'full_name': 'Demo Customer',
                'role': roles_dict['CUSTOMER'],
                'password': 'Customer@123',
                'phone': '+1-555-0102'
            }
        ]

        for u_data in users_data:
            user = User.query.filter_by(email=u_data['email']).first()
            if not user:
                user = User(
                    email=u_data['email'],
                    full_name=u_data['full_name'],
                    role_id=u_data['role'].id,
                    phone=u_data['phone'],
                    password_hash=generate_password_hash(u_data['password'])
                )
                db.session.add(user)

        # 3. Seed Service Centre
        centre = ServiceCentre.query.filter_by(code='CCSC-01').first()
        if not centre:
            centre = ServiceCentre(
                name='Central Civic & Service Centre',
                code='CCSC-01',
                address='100 Main Boulevard',
                city='Metropolis',
                phone='+1-555-9000',
                is_active=True
            )
            db.session.add(centre)
            db.session.flush()

        # 4. Seed Services
        services_data = [
            {'name': 'General Inquiries & Registration', 'prefix': 'A', 'estimated_time_minutes': 5, 'description': 'Quick inquiry and form submissions'},
            {'name': 'Cashier & Payment Services', 'prefix': 'B', 'estimated_time_minutes': 8, 'description': 'Bill payments, cash deposits and refunds'},
            {'name': 'Documentation & Verification', 'prefix': 'C', 'estimated_time_minutes': 15, 'description': 'ID card issuing, certificate verification and processing'}
        ]

        for s_data in services_data:
            service = Service.query.filter_by(centre_id=centre.id, prefix=s_data['prefix']).first()
            if not service:
                service = Service(
                    centre_id=centre.id,
                    name=s_data['name'],
                    prefix=s_data['prefix'],
                    estimated_time_minutes=s_data['estimated_time_minutes'],
                    description=s_data['description'],
                    is_active=True
                )
                db.session.add(service)

        # 5. Seed Counters
        counters_data = [
            {'counter_number': 'C1', 'name': 'Counter 1 - General Help'},
            {'counter_number': 'C2', 'name': 'Counter 2 - Express Payments'},
            {'counter_number': 'C3', 'name': 'Counter 3 - Verification Desk'}
        ]

        for c_data in counters_data:
            counter = Counter.query.filter_by(centre_id=centre.id, counter_number=c_data['counter_number']).first()
            if not counter:
                counter = Counter(
                    centre_id=centre.id,
                    counter_number=c_data['counter_number'],
                    name=c_data['name'],
                    is_active=True
                )
                db.session.add(counter)

        db.session.commit()
        print("Database initialized and seeded successfully!")


if __name__ == '__main__':
    seed_database()

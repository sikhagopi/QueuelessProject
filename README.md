# QueueLess – Smart Queue Management System

A universal digital queue management platform that enables organisations such as hospitals, banks, and government offices to manage customer queues digitally and in real time.

---

## 🛠️ Technology Stack
* **Frontend:** HTML5, CSS3, JavaScript (ES6+), Bootstrap 5.3
* **Backend:** Python Flask 3.0 (Modular Blueprints, Application Factory)
* **Real-time:** Flask-SocketIO (WebSockets)
* **Database:** MySQL (Relational Schema, PyMySQL, SQLAlchemy)
* **Data Visualisation:** Chart.js

---

## 📂 Project Architecture
```text
queueless/
├── app/
│   ├── __init__.py           # Application Factory & Extension Initializer
│   ├── config.py             # Environment Configuration (Dev, Testing, Prod)
│   ├── models/               # Database Models (Phase 2)
│   ├── routes/               # Modular Controllers / Blueprints
│   │   ├── main.py           # Landing, About, Health Check
│   │   ├── auth.py           # Authentication & RBAC (Phase 2)
│   │   ├── customer.py       # Customer Token & Tracking (Phase 4)
│   │   ├── staff.py          # Staff Counter Terminal (Phase 5)
│   │   └── admin.py          # Admin Management & Analytics (Phases 3 & 7)
│   ├── sockets/              # Real-Time WebSocket Handlers (Flask-SocketIO)
│   │   └── queue_events.py   # Live broadcast events
│   ├── services/             # Core Algorithms (Wait estimation & analytics)
│   ├── static/               # Custom CSS, JS, and sound assets
│   └── templates/            # Jinja2 Reusable Templates (Bootstrap 5)
│       ├── base.html         # Master layout
│       ├── index.html        # Public homepage
│       ├── about.html        # System overview
│       ├── auth/             # Login & Registration views
│       └── errors/           # 403, 404, 500 error pages
├── database/
│   └── schema.sql            # MySQL schema DDL & seed data
├── .env.example              # Sample environment variables
├── .env                      # Active local environment settings
├── requirements.txt          # Python dependencies
└── run.py                    # Server entry point
```

---

## 🚀 Quickstart Guide

### 1. Requirements
* Python 3.10+
* MySQL 8.0+

### 2. Database Setup (MySQL)
Run the following commands in MySQL Workbench or MySQL CLI:
```sql
SOURCE database/schema.sql;
```

Update your database credentials in `.env`:
```ini
DB_HOST=localhost
DB_PORT=3306
DB_NAME=queueless_db
DB_USER=root
DB_PASSWORD=your_mysql_password
```

### 3. Running the Server
```bash
python run.py
```
Open your browser and navigate to:
* **Home Page:** [http://127.0.0.1:5000](http://127.0.0.1:5000)
* **Health Check API:** [http://127.0.0.1:5000/health](http://127.0.0.1:5000/health)

---

## 📋 Development Roadmap
- [x] **Phase 1:** Environment Setup, MySQL Database Schema & Core Flask App Factory
- [x] **Phase 2:** Database Models, User Authentication & Role-Based Access Control (RBAC)
- [x] **Phase 3:** Service Centre, Department, Service & Counter Management (Admin)
- [x] **Phase 4:** Digital Token Generation & Customer Live Queue Tracking
- [x] **Phase 5:** Staff Counter Workstation (Call Next, Serving, Complete, No-Show)
- [x] **Phase 6:** Flask-SocketIO Real-time Sync & Public Waiting Hall TV Display
- [x] **Phase 7:** Admin Analytics & Interactive Reports (Chart.js)
- [x] **Phase 8:** Edge-case Validation, System Polish & Verification

---

## 🔑 Demo Credentials
| Role | Email | Password | Access |
|---|---|---|---|
| **Admin** | `admin@queueless.com` | `Admin@123` | Full dashboard, counters, services, users & analytics |
| **Staff** | `staff@queueless.com` | `Staff@123` | Counter workstation, call next, serving, complete, no-show |
| **Customer** | `customer@queueless.com` | `Customer@123` | Token generation & live mobile queue tracking |

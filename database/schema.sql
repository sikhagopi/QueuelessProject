-- =====================================================================
-- QueueLess - Smart Queue Management System
-- MySQL Database Schema & Initial Seed Data
-- =====================================================================

CREATE DATABASE IF NOT EXISTS queueless_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE queueless_db;

-- ---------------------------------------------------------------------
-- 1. Roles Table
-- Defines access privileges: ADMIN, STAFF, CUSTOMER
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS roles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE,
    description VARCHAR(255) NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- 2. Users Table
-- Supports customer, staff, and admin authentication with hashed passwords
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    role_id INT NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    phone VARCHAR(20) NULL,
    password_hash VARCHAR(255) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_users_role FOREIGN KEY (role_id) REFERENCES roles (id) ON DELETE RESTRICT,
    INDEX idx_user_email (email),
    INDEX idx_user_role (role_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- 3. Service Centres Table
-- Organisations / Branches (e.g. City Hospital, Downtown Bank)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS service_centres (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    code VARCHAR(20) NOT NULL UNIQUE,
    address VARCHAR(255) NULL,
    city VARCHAR(100) NULL,
    phone VARCHAR(30) NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_centre_code (code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- 4. Services Table
-- Specific services provided within a centre (e.g. Cash Deposit, Consultation)
-- Prefix is used for token generation (e.g. 'A' -> A-101)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS services (
    id INT AUTO_INCREMENT PRIMARY KEY,
    centre_id INT NOT NULL,
    name VARCHAR(120) NOT NULL,
    prefix VARCHAR(5) NOT NULL DEFAULT 'T',
    estimated_time_minutes INT NOT NULL DEFAULT 10,
    description TEXT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_services_centre FOREIGN KEY (centre_id) REFERENCES service_centres (id) ON DELETE CASCADE,
    INDEX idx_service_centre (centre_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- 5. Counters Table
-- Physical or virtual service desks inside a centre
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS counters (
    id INT AUTO_INCREMENT PRIMARY KEY,
    centre_id INT NOT NULL,
    counter_number VARCHAR(20) NOT NULL,
    name VARCHAR(100) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_counters_centre FOREIGN KEY (centre_id) REFERENCES service_centres (id) ON DELETE CASCADE,
    UNIQUE KEY uq_centre_counter (centre_id, counter_number),
    INDEX idx_counter_centre (centre_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- 6. Staff Counter Assignments
-- Tracks which staff member is currently working at which counter
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS staff_counters (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    counter_id INT NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    released_at TIMESTAMP NULL,
    CONSTRAINT fk_staff_counters_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT fk_staff_counters_counter FOREIGN KEY (counter_id) REFERENCES counters (id) ON DELETE CASCADE,
    INDEX idx_staff_counter_active (user_id, is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- 7. Tokens Table
-- Core queue tokens issued to customers with full lifecycle tracking
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tokens (
    id INT AUTO_INCREMENT PRIMARY KEY,
    token_number VARCHAR(20) NOT NULL,
    centre_id INT NOT NULL,
    service_id INT NOT NULL,
    customer_id INT NULL,
    counter_id INT NULL,
    staff_id INT NULL,
    status ENUM('PENDING', 'CALLED', 'SERVING', 'COMPLETED', 'CANCELLED', 'NO_SHOW') NOT NULL DEFAULT 'PENDING',
    priority INT NOT NULL DEFAULT 0,
    issued_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    called_at TIMESTAMP NULL,
    served_at TIMESTAMP NULL,
    completed_at TIMESTAMP NULL,
    customer_name VARCHAR(100) NULL,
    customer_phone VARCHAR(20) NULL,
    notes VARCHAR(255) NULL,
    CONSTRAINT fk_tokens_centre FOREIGN KEY (centre_id) REFERENCES service_centres (id) ON DELETE CASCADE,
    CONSTRAINT fk_tokens_service FOREIGN KEY (service_id) REFERENCES services (id) ON DELETE CASCADE,
    CONSTRAINT fk_tokens_customer FOREIGN KEY (customer_id) REFERENCES users (id) ON DELETE SET NULL,
    CONSTRAINT fk_tokens_counter FOREIGN KEY (counter_id) REFERENCES counters (id) ON DELETE SET NULL,
    CONSTRAINT fk_tokens_staff FOREIGN KEY (staff_id) REFERENCES users (id) ON DELETE SET NULL,
    INDEX idx_token_status (status),
    INDEX idx_token_centre_service (centre_id, service_id, status),
    INDEX idx_token_issued_at (issued_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- 8. Service Logs / Audit Trail
-- Records event timestamps and actions for real-time analytics
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS service_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    token_id INT NOT NULL,
    action VARCHAR(50) NOT NULL,
    performed_by INT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    details TEXT NULL,
    CONSTRAINT fk_logs_token FOREIGN KEY (token_id) REFERENCES tokens (id) ON DELETE CASCADE,
    CONSTRAINT fk_logs_user FOREIGN KEY (performed_by) REFERENCES users (id) ON DELETE SET NULL,
    INDEX idx_logs_token (token_id),
    INDEX idx_logs_timestamp (timestamp)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================================
-- INITIAL SEED DATA
-- Default roles, demo users, sample centre, services, and counters
-- Password for demo accounts: Admin@123, Staff@123, Customer@123
-- (Hashed using Werkzeug pbkdf2:sha256)
-- =====================================================================

-- Insert Roles
INSERT INTO roles (id, name, description) VALUES
(1, 'ADMIN', 'System Administrator with full management & analytics access'),
(2, 'STAFF', 'Service Counter Operator managing queue flow'),
(3, 'CUSTOMER', 'End-user / Visitor booking and tracking tokens')
ON DUPLICATE KEY UPDATE description = VALUES(description);

-- Demo Users
-- Admin: admin@queueless.com / Admin@123
-- Staff: staff@queueless.com / Staff@123
-- Customer: customer@queueless.com / Customer@123
INSERT INTO users (id, role_id, full_name, email, phone, password_hash, is_active) VALUES
(1, 1, 'System Administrator', 'admin@queueless.com', '+1-555-0100', 'scrypt:32768:8:1$7U60pL58xU1eY7hL$6dc3aa6d25fe39a044621c1106e5fa3f0ea2d0eb5f3ca3c5b550fc7c9b0e270e5b77457788fa134d1cf6bfba62c3e4c41460c850a581451f508cb585ba056c80', TRUE),
(2, 2, 'Counter Staff One', 'staff@queueless.com', '+1-555-0101', 'scrypt:32768:8:1$kQf10kHwF37iU6oP$c7662c14040da218f0f089694e9f78326260e06000c0174092b67f1b1c3c52e42efd4924c18f2f28a2a4bdf507e119ea3fc15a4d6ec5a6c381c8c88e9bb32943', TRUE),
(3, 3, 'Demo Customer', 'customer@queueless.com', '+1-555-0102', 'scrypt:32768:8:1$x9O1kP58xU1eY7hL$8b5cb69ea84c47f63116bc9202ba98cfdd563b7c3d2e3e5623091bbff1398bb2c2b30e0dcdae138ba4c952dc68434771c99f92d4bcf84ecad28eec4c5ec05030', TRUE)
ON DUPLICATE KEY UPDATE full_name = VALUES(full_name);

-- Demo Service Centre
INSERT INTO service_centres (id, name, code, address, city, phone, is_active) VALUES
(1, 'Central Civic & Service Centre', 'CCSC-01', '100 Main Boulevard', 'Metropolis', '+1-555-9000', TRUE)
ON DUPLICATE KEY UPDATE name = VALUES(name);

-- Demo Services
INSERT INTO services (id, centre_id, name, prefix, estimated_time_minutes, description, is_active) VALUES
(1, 1, 'General Inquiries & Registration', 'A', 5, 'Quick inquiry and form submissions', TRUE),
(2, 1, 'Cashier & Payment Services', 'B', 8, 'Bill payments, cash deposits and refunds', TRUE),
(3, 1, 'Documentation & Verification', 'C', 15, 'ID card issuing, certificate verification and processing', TRUE)
ON DUPLICATE KEY UPDATE name = VALUES(name);

-- Demo Counters
INSERT INTO counters (id, centre_id, counter_number, name, is_active) VALUES
(1, 1, 'C1', 'Counter 1 - General Help', TRUE),
(2, 1, 'C2', 'Counter 2 - Express Payments', TRUE),
(3, 1, 'C3', 'Counter 3 - Verification Desk', TRUE)
ON DUPLICATE KEY UPDATE name = VALUES(name);

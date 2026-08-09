-- Manufacturing Production Analytics Database Schema
-- Use this file to set up a sample database in MySQL Server if needed.

CREATE DATABASE IF NOT EXISTS manufacturing_db;
USE manufacturing_db;

-- 1. Products Master Table
CREATE TABLE IF NOT EXISTS products (
    product_id INT AUTO_INCREMENT PRIMARY KEY,
    product_code VARCHAR(50) NOT NULL UNIQUE,
    product_name VARCHAR(100) NOT NULL,
    category VARCHAR(50),
    target_cycle_time_sec INT DEFAULT 60,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Machines Master Table
CREATE TABLE IF NOT EXISTS machines (
    machine_id INT AUTO_INCREMENT PRIMARY KEY,
    machine_code VARCHAR(50) NOT NULL UNIQUE,
    machine_name VARCHAR(100) NOT NULL,
    location VARCHAR(50),
    status VARCHAR(20) DEFAULT 'Running', -- 'Running', 'Idle', 'Maintenance'
    target_capacity INT DEFAULT 1000,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Production Logs Table
CREATE TABLE IF NOT EXISTS production_logs (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    production_date DATE NOT NULL,
    product_id INT,
    machine_id INT,
    planned_quantity INT NOT NULL,
    actual_quantity INT NOT NULL,
    defect_quantity INT DEFAULT 0,
    efficiency_pct DECIMAL(5,2) DEFAULT 0.00,
    shift VARCHAR(20) DEFAULT 'Day',
    status VARCHAR(20) DEFAULT 'Completed',
    FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE SET NULL,
    FOREIGN KEY (machine_id) REFERENCES machines(machine_id) ON DELETE SET NULL
);

-- 4. Quality Inspections Table
CREATE TABLE IF NOT EXISTS quality_inspections (
    inspection_id INT AUTO_INCREMENT PRIMARY KEY,
    inspection_date DATE NOT NULL,
    product_id INT,
    machine_id INT,
    inspected_quantity INT NOT NULL,
    good_quantity INT NOT NULL,
    defective_quantity INT NOT NULL,
    defect_reason VARCHAR(150),
    inspector_name VARCHAR(50),
    FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE SET NULL,
    FOREIGN KEY (machine_id) REFERENCES machines(machine_id) ON DELETE SET NULL
);

-- 5. Inventory Materials Table
CREATE TABLE IF NOT EXISTS raw_materials (
    material_id INT AUTO_INCREMENT PRIMARY KEY,
    material_code VARCHAR(50) NOT NULL UNIQUE,
    material_name VARCHAR(100) NOT NULL,
    category VARCHAR(50),
    opening_stock INT NOT NULL,
    used_stock INT DEFAULT 0,
    remaining_stock INT NOT NULL,
    reorder_level INT NOT NULL,
    unit VARCHAR(20) DEFAULT 'Units',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 6. Machine Maintenance Logs Table
CREATE TABLE IF NOT EXISTS maintenance_logs (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    machine_id INT,
    maintenance_type VARCHAR(50) NOT NULL, -- 'Preventive', 'Corrective'
    maintenance_date DATE NOT NULL,
    duration_hours DECIMAL(4,2) NOT NULL,
    cost DECIMAL(10,2) DEFAULT 0.00,
    technician VARCHAR(50),
    status VARCHAR(20) DEFAULT 'Completed',
    notes TEXT,
    FOREIGN KEY (machine_id) REFERENCES machines(machine_id) ON DELETE SET NULL
);

-- 7. Machine Downtime Records
CREATE TABLE IF NOT EXISTS downtime_records (
    downtime_id INT AUTO_INCREMENT PRIMARY KEY,
    machine_id INT,
    downtime_date DATE NOT NULL,
    downtime_hours DECIMAL(4,2) NOT NULL,
    reason VARCHAR(100),
    FOREIGN KEY (machine_id) REFERENCES machines(machine_id) ON DELETE SET NULL
);

-- Insert Sample Products
INSERT INTO products (product_code, product_name, category, target_cycle_time_sec) VALUES
('P-101', 'Aluminum Housing Sub-Assembly', 'Automotive', 45),
('P-102', 'Precision Steel Gearbox', 'Industrial', 90),
('P-103', 'Hydraulic Pump Valve', 'Heavy Machinery', 60),
('P-104', 'Electronic Control Module Case', 'Electronics', 30),
('P-105', 'Titanium Bracket Block', 'Aerospace', 120)
ON DUPLICATE KEY UPDATE product_name=VALUES(product_name);

-- Insert Sample Machines
INSERT INTO machines (machine_code, machine_name, location, status, target_capacity) VALUES
('M-01', 'CNC Milling Center Alpha', 'Bay 1', 'Running', 1200),
('M-02', 'Robotic Welding Cell 2', 'Bay 2', 'Running', 1000),
('M-03', 'Hydraulic Stamping Press', 'Bay 1', 'Idle', 1500),
('M-04', 'High-Speed CNC Lathe', 'Bay 3', 'Maintenance', 800),
('M-05', 'Automated Assembly Line 1', 'Bay 2', 'Running', 2000)
ON DUPLICATE KEY UPDATE machine_name=VALUES(machine_name);

-- Insert Sample Raw Materials
INSERT INTO raw_materials (material_code, material_name, category, opening_stock, used_stock, remaining_stock, reorder_level, unit) VALUES
('RM-01', '6061 Aluminum Ingot', 'Metals', 5000, 3200, 1800, 1000, 'Kg'),
('RM-02', 'Hardened Steel Alloy Rod', 'Metals', 3000, 2400, 600, 800, 'Kg'), -- LOW STOCK
('RM-03', 'Hydraulic Seal Ring Seals', 'Components', 10000, 7500, 2500, 1500, 'Pcs'),
('RM-04', 'Industrial Fasteners M8', 'Fasteners', 25000, 18000, 7000, 5000, 'Pcs'),
('RM-05', 'High-Temp Coating Resin', 'Chemicals', 1200, 1050, 150, 300, 'Liters') -- LOW STOCK
ON DUPLICATE KEY UPDATE material_name=VALUES(material_name);

-- Insert Sample Production Logs
INSERT INTO production_logs (production_date, product_id, machine_id, planned_quantity, actual_quantity, defect_quantity, efficiency_pct, shift, status) VALUES
(CURDATE() - INTERVAL 6 DAY, 1, 1, 500, 485, 12, 97.00, 'Day', 'Completed'),
(CURDATE() - INTERVAL 5 DAY, 2, 4, 300, 240, 35, 80.00, 'Day', 'Completed'),
(CURDATE() - INTERVAL 4 DAY, 3, 2, 400, 392, 8, 98.00, 'Night', 'Completed'),
(CURDATE() - INTERVAL 3 DAY, 4, 5, 800, 810, 15, 101.25, 'Day', 'Completed'),
(CURDATE() - INTERVAL 2 DAY, 5, 1, 200, 180, 18, 90.00, 'Night', 'Completed'),
(CURDATE() - INTERVAL 1 DAY, 1, 2, 500, 490, 10, 98.00, 'Day', 'Completed'),
(CURDATE(), 2, 4, 350, 280, 42, 80.00, 'Day', 'Completed');

-- Insert Sample Quality Inspections
INSERT INTO quality_inspections (inspection_date, product_id, machine_id, inspected_quantity, good_quantity, defective_quantity, defect_reason, inspector_name) VALUES
(CURDATE() - INTERVAL 6 DAY, 1, 1, 485, 473, 12, 'Surface Scratches', 'John Doe'),
(CURDATE() - INTERVAL 5 DAY, 2, 4, 240, 205, 35, 'Dimensional Tolerance', 'Sarah Smith'),
(CURDATE() - INTERVAL 4 DAY, 3, 2, 392, 384, 8, 'Seal Flaw', 'John Doe'),
(CURDATE() - INTERVAL 3 DAY, 4, 5, 810, 795, 15, 'Solder Cold Joint', 'Alex Chen'),
(CURDATE() - INTERVAL 2 DAY, 5, 1, 180, 162, 18, 'Tool Mark Impression', 'Sarah Smith'),
(CURDATE() - INTERVAL 1 DAY, 1, 2, 490, 480, 10, 'Burr Residual', 'John Doe'),
(CURDATE(), 2, 4, 280, 238, 42, 'Dimensional Tolerance', 'Alex Chen');

-- Insert Sample Maintenance Logs
INSERT INTO maintenance_logs (machine_id, maintenance_type, maintenance_date, duration_hours, cost, technician, status, notes) VALUES
(1, 'Preventive', CURDATE() - INTERVAL 12 DAY, 3.5, 450.00, 'Mike Ross', 'Completed', 'Monthly spindle lubrication and recalibration'),
(4, 'Corrective', CURDATE() - INTERVAL 5 DAY, 8.0, 1200.00, 'Dave Miller', 'Completed', 'Main drive motor bearing overheating repair'),
(3, 'Preventive', CURDATE() - INTERVAL 3 DAY, 2.0, 200.00, 'Mike Ross', 'Completed', 'Hydraulic fluid filter change'),
(4, 'Corrective', CURDATE() - INTERVAL 1 DAY, 5.5, 850.00, 'Dave Miller', 'In Progress', 'Secondary servo gear replacement'),
(2, 'Preventive', CURDATE(), 1.5, 150.00, 'Mike Ross', 'Scheduled', 'Robotic arm joint alignment check');

-- Insert Sample Downtime Records
INSERT INTO downtime_records (machine_id, downtime_date, downtime_hours, reason) VALUES
(1, CURDATE() - INTERVAL 6 DAY, 1.2, 'Tool Change'),
(4, CURDATE() - INTERVAL 5 DAY, 8.0, 'Motor Breakdown'),
(2, CURDATE() - INTERVAL 4 DAY, 0.5, 'Material Delay'),
(4, CURDATE() - INTERVAL 1 DAY, 5.5, 'Servo Alignment Issue'),
(3, CURDATE(), 2.0, 'Operator Shift Change');

CREATE DATABASE manufacturing_db;
USE manufacturing_db;
CREATE table Product(
pro_id INT PRIMARY KEY,
pro_name VARCHAR(100),
category VARCHAR(50),
std_cost DECIMAL(10,2)
);
SHOW TABLES;
SELECT * FROM Product;
 
CREATE TABLE Machine(
mach_id int PRIMARY KEY,
mach_name VARCHAR(100),
p_line VARCHAR(50),-- p-production
installation_date DATE 
);
SELECT * FROM Machine;
CREATE TABLE Production(-- production table
produ_id INT PRIMARY KEY,-- production
pro_id INT,-- product
mach_id INT,
produ_date DATE,
units_produced INT,
defective_units INT,
produ_hour DECIMAL(5,2),
FOREIGN KEY(pro_id) REFERENCES Product(pro_id),
FOREIGN KEY(mach_id) REFERENCES Machine(mach_id)
);
SELECT * FROM Production;
CREATE TABLE Maintainance(
maint_id INT PRIMARY KEY,
mach_id INT,
maint_date DATE,
maint_type VARCHAR(50),
downtime_hours DECIMAL(5,2),
maint_COS DECIMAL(10,2),
FOREIGN KEY(mach_id) REFERENCES Machine(mach_id)
);
SELECT * FROM Maintainance;
INSERT INTO Product VALUES
(101,"Laptop","Electronics",450000),
(102,"Phone","Electronics",30000),
(103,"Tablet","Electronics",45000),
(104,"watch","Electronics",4500),
(105,"Mouse","Electronics",450);

USE manufacturing_db;
INSERT INTO Machine VALUES
(201,"Assembly Line A","line 1","2022-01-15"),
(202,"Assembly Line B","line 1","2022-01-16"),
(203,"Packaging Machine","line 2","2022-01-17"),
(204,"Quality Inspection","line 3","2022-01-18");
SELECT * FROM Machine;

INSERT INTO Production VALUES
(1001,101,201,'2025-01-05',250,5,8.5),
(1002,102,202,'2025-01-05',420,8,9.0),
(1003,103,201,'2025-01-06',180,7,7.5),
(1004,104,203,'2025-01-07',520,10,8.0),
(1005,105,204,'2025-01-05',650,7,7.0);

INSERT INTO Maintainance VALUES
(1,201,'2025-01-08','Preventive',2.5,12000),
(2,202,'2025-01-10','Corrective',5.0,25000),
(3,203,'2025-01-12','Preventive',1.5,9000),
(4,204,'2025-01-15','Inspection',1.0,5000);

SHOW tables;
Describe Machine;
Describe Maintainance;
Describe Product;
		Describe Production; 





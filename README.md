# Manufacturing Production Analytics

A modern executive manufacturing analytics dashboard and web application built with **Python**, **Flask**, **MySQL**, **Bootstrap 5**, and **Chart.js**.

This system connects directly to your existing MySQL database to monitor production output, calculate machine utilization, track product defect rates, analyze inventory consumption, evaluate machine downtime, and generate automated bottleneck insights.

---

## Technology Stack

- **Backend:** Python 3.10+, Flask, PyMySQL / MySQL Connector
- **Frontend:** HTML5, CSS3, JavaScript (ES6+), Bootstrap 5, Bootstrap Icons
- **Data Visualization:** Chart.js
- **Database:** MySQL Server 5.7+ / 8.0+ / MariaDB / Cloud SQL

---

## Project Structure

```text
manufacturing-production-analytics/
│
├── app.py                  # Main Flask application and REST API routes
├── config.py               # MySQL credentials and Flask configuration
├── database.py             # MySQL database connection & parameterized query helper
├── schema_sample.sql       # Reference MySQL database schema & sample data
├── requirements.txt        # Python package dependencies
├── .env                    # Local environment variables
├── .env.example            # Example environment template
├── .gitignore              # Git ignore rules
│
├── templates/              # HTML5 Jinja2 Templates
│   ├── base.html           # Layout shell with sidebar and header
│   ├── dashboard.html      # Executive Dashboard with KPIs and charts
│   ├── production.html     # Production Analytics & Detailed Log Table
│   ├── machines.html       # Machine Utilization & Downtime Analytics
│   ├── quality.html        # Quality Inspection & Defect Analysis
│   ├── inventory.html      # Inventory Consumption & Low Stock Warnings
│   ├── maintenance.html    # Maintenance Work Orders & Equipment Logs
│   └── reports.html        # Custom Reports, Printing & CSV Export
│
├── static/                 # Static Assets
│   ├── css/
│   │   └── style.css       # Corporate dashboard styling & print rules
│   │
│   └── js/
│       ├── dashboard.js    # Dashboard API calls & Chart.js instances
│       ├── production.js   # Production page JS module
│       ├── machines.js     # Machine analytics JS module
│       ├── quality.js      # Quality analytics JS module
│       ├── inventory.js    # Inventory stock & warnings JS module
│       ├── maintenance.js  # Maintenance JS module
│       └── reports.js      # Report filters & CSV export engine
│
└── README.md               # Documentation & Setup Guide
```

---

## Quick Setup Instructions

### Step 1: Install Python
Ensure Python 3.10 or higher is installed on your system. You can verify your version by running:
```bash
python --version
```

### Step 2: Create a Virtual Environment
Navigate to the project root directory and create a virtual environment:
```bash
python -m venv venv
```

### Step 3: Activate the Virtual Environment
- **Mac / Linux:**
  ```bash
  source venv/bin/activate
  ```
- **Windows (Command Prompt / PowerShell):**
  ```cmd
  venv\Scripts\activate
  ```

### Step 4: Install Dependencies
Install all required Python packages from `requirements.txt`:
```bash
pip install -r requirements.txt
```

### Step 5: Configure MySQL Credentials in `.env`
Edit the `.env` file (or copy from `.env.example`) and set your actual MySQL database credentials:

```env
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_actual_mysql_password
DB_NAME=your_existing_database_name
DB_PORT=3306

FLASK_DEBUG=True
SECRET_KEY=manufacturing-production-analytics-key
```

### Step 6: Ensure MySQL Server is Running
Make sure your local or remote MySQL Server instance is up and running, and that the specified database contains your manufacturing tables.

*(Optional)* If you need a sample database schema to test with, you can import `schema_sample.sql` into MySQL:
```bash
mysql -u root -p < schema_sample.sql
```

### Step 7: Run the Application
Start the Flask web server:
```bash
python app.py
```

Upon launch, you will see output in the terminal confirming database connection:
```text
========================================
Manufacturing Production Analytics
========================================
MySQL Database Connected Successfully
Server Version : 8.0.36
Database Name  : manufacturing_db
Host & Port    : localhost:3306
========================================

========================================
Manufacturing Production Analytics
========================================
Flask Server Starting...
http://127.0.0.1:5000
========================================
```

### Step 8: Open in Web Browser
Open your browser and navigate to:
```text
http://127.0.0.1:5000
```

---

## Features & Capabilities

- **Executive Dashboard:** Live KPIs for total production, overall efficiency, machine utilization %, defect rate %, downtime hours, and inventory used.
- **Automated Bottleneck Summary:** SQL engine detects equipment with highest downtime, products with defect spikes, and low-stock raw materials.
- **Production Analytics:** Planned vs. Actual output comparisons, daily/monthly aggregates, and searchable production log table.
- **Machine Analytics:** Equipment availability status, utilization rates, and downtime tracking.
- **Quality Analytics:** Inspection breakdown (Good vs. Defective), defect trends, and pass rate calculations.
- **Inventory Analytics:** Raw material stock tracking with dynamic `LOW STOCK` warning badges when inventory drops below reorder thresholds.
- **Maintenance Analytics:** Preventive vs. corrective maintenance activity tracking, cost logs, and downtime duration.
- **Custom Reports & CSV Exports:** Filterable multi-view reporting tool with print support and instant CSV dataset downloading.

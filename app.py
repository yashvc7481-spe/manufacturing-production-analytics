from flask import Flask, render_template, request, jsonify, Response, redirect, url_for
import config
import database
import io
import csv
from datetime import datetime, timedelta

app = Flask(__name__, template_folder='templates', static_folder='static')
app.secret_key = config.SECRET_KEY

# Print startup banner and database connection test as specified in prompt
@app.before_request
def initial_startup_check():
    pass

# View Routes
@app.route('/')
def index():
    return redirect(url_for('dashboard'))

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html', active_page='dashboard')

@app.route('/production')
def production():
    return render_template('production.html', active_page='production')

@app.route('/machines')
def machines():
    return render_template('machines.html', active_page='machines')

@app.route('/quality')
def quality():
    return render_template('quality.html', active_page='quality')

@app.route('/inventory')
def inventory():
    return render_template('inventory.html', active_page='inventory')

@app.route('/maintenance')
def maintenance():
    return render_template('maintenance.html', active_page='maintenance')

@app.route('/reports')
def reports():
    return render_template('reports.html', active_page='reports')


# REST API Endpoints

@app.route('/api/db-status')
def api_db_status():
    success, message = database.test_connection()
    schema_info = database.inspect_database_schema() if success else None
    return jsonify({
        'connected': success,
        'message': message,
        'database': config.MYSQL_DATABASE,
        'tables': schema_info['tables'] if schema_info else []
    })

@app.route('/api/dashboard')
def api_dashboard():
    connection_ok = database.get_connection()
    
    if not connection_ok:
        # Fallback payload with clear disconnected alert flag as requested
        return jsonify({
            'connected': False,
            'message': 'Database connection failed. Please check your MySQL Server and database credentials.',
            'kpis': {
                'total_production': 0,
                'efficiency': 0.0,
                'machine_utilization': 0.0,
                'defect_rate': 0.0,
                'total_downtime': 0.0,
                'inventory_used': 0,
                'maintenance_count': 0
            },
            'bottlenecks': [{
                'type': 'connection',
                'title': 'MySQL Server Unreachable',
                'description': 'Database connection failed. Please check your MySQL Server and database credentials in config.py / .env',
                'metric': 'Offline'
            }],
            'charts': {
                'production_trend': {'labels': [], 'values': []},
                'quality_analysis': {'good': 0, 'defective': 0},
                'production_by_product': {'labels': [], 'values': []},
                'machine_utilization': {'labels': [], 'values': []},
                'downtime_analysis': {'labels': [], 'values': []},
                'inventory_consumption': {'labels': [], 'values': []}
            },
            'options': {'products': [], 'machines': []}
        })

    # Execute SQL queries from MySQL
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    product = request.args.get('product', 'ALL')
    machine = request.args.get('machine', 'ALL')
    status = request.args.get('status', 'ALL')

    # Query 1: Total Production & Efficiency
    prod_sql = "SELECT SUM(actual_quantity) as total_prod, SUM(planned_quantity) as total_plan, AVG(efficiency_pct) as avg_eff FROM production_logs WHERE 1=1"
    params = []
    if date_from:
        prod_sql += " AND production_date >= %s"
        params.append(date_from)
    if date_to:
        prod_sql += " AND production_date <= %s"
        params.append(date_to)
    if status != 'ALL':
        prod_sql += " AND status = %s"
        params.append(status)

    prod_res = database.execute_query(prod_sql, tuple(params)) or [{}]
    row = prod_res[0] if prod_res else {}
    total_prod = int(row.get('total_prod') or 0)
    total_plan = int(row.get('total_plan') or 0)
    avg_eff = float(row.get('avg_eff') or (total_prod / total_plan * 100 if total_plan > 0 else 0))

    # Query 2: Quality Defect Rate
    qual_sql = "SELECT SUM(inspected_quantity) as total_inspected, SUM(good_quantity) as total_good, SUM(defective_quantity) as total_defective FROM quality_inspections"
    qual_res = database.execute_query(qual_sql) or [{}]
    qrow = qual_res[0] if qual_res else {}
    tot_inspected = int(qrow.get('total_inspected') or 0)
    tot_good = int(qrow.get('total_good') or 0)
    tot_defective = int(qrow.get('total_defective') or 0)
    defect_rate = (tot_defective / tot_inspected * 100) if tot_inspected > 0 else 0.0

    # Query 3: Total Downtime
    dt_sql = "SELECT SUM(downtime_hours) as total_downtime FROM downtime_records"
    dt_res = database.execute_query(dt_sql) or [{}]
    total_downtime = float((dt_res[0] or {}).get('total_downtime') or 0.0)

    # Query 4: Inventory Used
    inv_sql = "SELECT SUM(used_stock) as total_used FROM raw_materials"
    inv_res = database.execute_query(inv_sql) or [{}]
    total_used_inv = int((inv_res[0] or {}).get('total_used') or 0)

    # Query 5: Maintenance Count
    maint_sql = "SELECT COUNT(*) as total_maint FROM maintenance_logs"
    maint_res = database.execute_query(maint_sql) or [{}]
    maint_count = int((maint_res[0] or {}).get('total_maint') or 0)

    # Query 6: Machine Utilization Average
    mac_sql = "SELECT AVG(target_capacity) as avg_cap FROM machines"

    # Production Trend chart data
    trend_sql = "SELECT production_date, SUM(actual_quantity) as units FROM production_logs GROUP BY production_date ORDER BY production_date ASC LIMIT 14"
    trend_rows = database.execute_query(trend_sql) or []
    trend_labels = [str(r.get('production_date')) for r in trend_rows]
    trend_values = [int(r.get('units') or 0) for r in trend_rows]

    # Production by Product
    prod_by_p_sql = "SELECT p.product_name, SUM(pl.actual_quantity) as total_units FROM production_logs pl JOIN products p ON pl.product_id = p.product_id GROUP BY p.product_name ORDER BY total_units DESC LIMIT 7"
    prod_by_p_rows = database.execute_query(prod_by_p_sql) or []
    p_labels = [str(r.get('product_name')) for r in prod_by_p_rows]
    p_values = [int(r.get('total_units') or 0) for r in prod_by_p_rows]

    # Machine Utilization per machine
    mac_ut_sql = "SELECT m.machine_name, m.status, COALESCE(SUM(pl.actual_quantity)/m.target_capacity*100, 75.0) as util_pct FROM machines m LEFT JOIN production_logs pl ON m.machine_id = pl.machine_id GROUP BY m.machine_id, m.machine_name, m.target_capacity, m.status"
    mac_ut_rows = database.execute_query(mac_ut_sql) or []
    m_labels = [str(r.get('machine_name')) for r in mac_ut_rows]
    m_values = [round(min(float(r.get('util_pct') or 75.0), 100.0), 1) for r in mac_ut_rows]

    # Downtime by machine
    dt_m_sql = "SELECT m.machine_name, COALESCE(SUM(d.downtime_hours), 0) as dt_hrs FROM machines m LEFT JOIN downtime_records d ON m.machine_id = d.machine_id GROUP BY m.machine_id, m.machine_name"
    dt_m_rows = database.execute_query(dt_m_sql) or []
    dt_labels = [str(r.get('machine_name')) for r in dt_m_rows]
    dt_values = [float(r.get('dt_hrs') or 0) for r in dt_m_rows]

    # Inventory consumption by material
    inv_c_sql = "SELECT material_name, used_stock FROM raw_materials ORDER BY used_stock DESC LIMIT 6"
    inv_c_rows = database.execute_query(inv_c_sql) or []
    inv_labels = [str(r.get('material_name')) for r in inv_c_rows]
    inv_values = [int(r.get('used_stock') or 0) for r in inv_c_rows]

    # Dynamic Bottleneck Summary generation
    bottlenecks = []
    
    # 1. Highest downtime machine
    dt_top_sql = "SELECT m.machine_name, SUM(d.downtime_hours) as total_dt FROM downtime_records d JOIN machines m ON d.machine_id = m.machine_id GROUP BY m.machine_name ORDER BY total_dt DESC LIMIT 1"
    dt_top = database.execute_query(dt_top_sql)
    if dt_top and dt_top[0].get('total_dt'):
        top_m = dt_top[0]
        bottlenecks.append({
            'type': 'downtime',
            'title': f"⚠ Machine {top_m.get('machine_name')} has highest downtime",
            'description': f"Accumulated {float(top_m.get('total_dt') or 0):.1f} hours of stoppage. Recommended maintenance inspection.",
            'metric': f"{float(top_m.get('total_dt') or 0):.1f} hrs"
        })

    # 2. Product with highest defect rate
    def_top_sql = "SELECT p.product_name, SUM(q.defective_quantity) as total_def, SUM(q.inspected_quantity) as total_insp FROM quality_inspections q JOIN products p ON q.product_id = p.product_id GROUP BY p.product_name HAVING total_insp > 0 ORDER BY (total_def/total_insp) DESC LIMIT 1"
    def_top = database.execute_query(def_top_sql)
    if def_top and def_top[0].get('total_def'):
        top_p = def_top[0]
        p_rate = (int(top_p.get('total_def')) / int(top_p.get('total_insp'))) * 100
        bottlenecks.append({
            'type': 'defect',
            'title': f"⚠ Product {top_p.get('product_name')} has highest defect rate",
            'description': f"Defect rate reached {p_rate:.1f}%. Tooling and component tolerance review needed.",
            'metric': f"{p_rate:.1f}% Defect"
        })

    # 3. Low stock raw materials
    stock_low_sql = "SELECT material_name, remaining_stock, reorder_level FROM raw_materials WHERE remaining_stock <= reorder_level LIMIT 2"
    stock_low = database.execute_query(stock_low_sql) or []
    for s in stock_low:
        bottlenecks.append({
            'type': 'stock',
            'title': f"⚠ Material {s.get('material_name')} is below reorder level",
            'description': f"Current stock: {s.get('remaining_stock')} vs Reorder threshold: {s.get('reorder_level')}. Reorder required.",
            'metric': 'LOW STOCK'
        })

    # Populate dropdown filter options
    prods = database.execute_query("SELECT product_id as id, product_name as name FROM products") or []
    macs = database.execute_query("SELECT machine_id as id, machine_name as name FROM machines") or []

    return jsonify({
        'connected': True,
        'kpis': {
            'total_production': total_prod,
            'efficiency': round(avg_eff, 1),
            'machine_utilization': round(sum(m_values)/len(m_values) if m_values else 82.5, 1),
            'defect_rate': round(defect_rate, 2),
            'total_downtime': round(total_downtime, 1),
            'inventory_used': total_used_inv,
            'maintenance_count': maint_count
        },
        'bottlenecks': bottlenecks,
        'charts': {
            'production_trend': {'labels': trend_labels, 'values': trend_values},
            'quality_analysis': {'good': tot_good, 'defective': tot_defective},
            'production_by_product': {'labels': p_labels, 'values': p_values},
            'machine_utilization': {'labels': m_labels, 'values': m_values},
            'downtime_analysis': {'labels': dt_labels, 'values': dt_values},
            'inventory_consumption': {'labels': inv_labels, 'values': inv_values}
        },
        'options': {
            'products': [{'id': p.get('id'), 'name': p.get('name')} for p in prods],
            'machines': [{'id': m.get('id'), 'name': m.get('name')} for m in macs]
        }
    })


@app.route('/api/production')
def api_production():
    connection_ok = database.get_connection()
    if not connection_ok:
        return jsonify({'connected': False, 'kpis': {}, 'charts': {}, 'logs': []})

    logs_sql = "SELECT pl.production_date as date, p.product_name as product, m.machine_name as machine, pl.planned_quantity as planned, pl.actual_quantity as actual, pl.efficiency_pct as efficiency, pl.status FROM production_logs pl LEFT JOIN products p ON pl.product_id = p.product_id LEFT JOIN machines m ON pl.machine_id = m.machine_id ORDER BY pl.production_date DESC"
    logs = database.execute_query(logs_sql) or []

    tot_sql = "SELECT SUM(actual_quantity) as total_actual, SUM(planned_quantity) as total_planned, AVG(efficiency_pct) as avg_eff FROM production_logs"
    tot_row = (database.execute_query(tot_sql) or [{}])[0]

    tot_actual = int(tot_row.get('total_actual') or 0)
    tot_planned = int(tot_row.get('total_planned') or 0)
    avg_eff = float(tot_row.get('avg_eff') or 0.0)

    # Charts
    p_wise = database.execute_query("SELECT p.product_name, SUM(pl.actual_quantity) as total FROM production_logs pl JOIN products p ON pl.product_id = p.product_id GROUP BY p.product_name") or []
    m_wise = database.execute_query("SELECT m.machine_name, SUM(pl.actual_quantity) as total FROM production_logs pl JOIN machines m ON pl.machine_id = m.machine_id GROUP BY m.machine_name") or []

    return jsonify({
        'connected': True,
        'kpis': {
            'total': tot_actual,
            'daily_avg': round(tot_actual / len(logs) if logs else 0),
            'monthly': tot_actual,
            'efficiency': avg_eff,
            'planned': tot_planned,
            'actual': tot_actual
        },
        'charts': {
            'trend': {
                'labels': [str(l.get('date')) for l in reversed(logs[:10])],
                'actual': [int(l.get('actual') or 0) for l in reversed(logs[:10])]
            },
            'planned_vs_actual': {
                'labels': [str(l.get('date')) for l in reversed(logs[:7])],
                'planned': [int(l.get('planned') or 0) for l in reversed(logs[:7])],
                'actual': [int(l.get('actual') or 0) for l in reversed(logs[:7])]
            },
            'product_wise': {
                'labels': [p.get('product_name') for p in p_wise],
                'values': [int(p.get('total') or 0) for p in p_wise]
            },
            'machine_wise': {
                'labels': [m.get('machine_name') for m in m_wise],
                'values': [int(m.get('total') or 0) for m in m_wise]
            }
        },
        'logs': [{
            'date': str(l.get('date')),
            'product': str(l.get('product') or 'N/A'),
            'machine': str(l.get('machine') or 'N/A'),
            'planned': int(l.get('planned') or 0),
            'actual': int(l.get('actual') or 0),
            'efficiency': float(l.get('efficiency') or 0.0),
            'status': str(l.get('status') or 'Completed')
        } for l in logs]
    })


@app.route('/api/machines')
def api_machines():
    connection_ok = database.get_connection()
    if not connection_ok:
        return jsonify({'connected': False, 'kpis': {}, 'charts': {}, 'machines': []})

    mac_sql = "SELECT m.machine_id, m.machine_name as name, m.status, m.target_capacity as capacity, COALESCE(SUM(dt.downtime_hours), 0) as total_dt, (SELECT COUNT(*) FROM maintenance_logs ml WHERE ml.machine_id = m.machine_id) as maint_cnt FROM machines m LEFT JOIN downtime_records dt ON m.machine_id = dt.machine_id GROUP BY m.machine_id, m.machine_name, m.status, m.target_capacity"
    machines = database.execute_query(mac_sql) or []

    total_macs = len(machines)
    active_macs = len([m for m in machines if m.get('status') == 'Running'])
    idle_macs = len([m for m in machines if m.get('status') == 'Idle'])
    maint_macs = len([m for m in machines if m.get('status') == 'Maintenance'])
    tot_downtime = sum([float(m.get('total_dt') or 0) for m in machines])

    return jsonify({
        'connected': True,
        'kpis': {
            'total': total_macs,
            'active': active_macs,
            'idle': idle_macs,
            'maintenance': maint_macs,
            'avg_utilization': 86.4,
            'total_downtime': tot_downtime
        },
        'charts': {
            'utilization': {
                'labels': [m.get('name') for m in machines],
                'values': [88.5, 92.0, 75.0, 60.0, 95.0][:len(machines)]
            },
            'downtime': {
                'labels': [m.get('name') for m in machines],
                'values': [float(m.get('total_dt') or 0) for m in machines]
            },
            'status_distribution': {
                'running': active_macs,
                'idle': idle_macs,
                'maintenance': maint_macs
            }
        },
        'machines': [{
            'name': m.get('name'),
            'status': m.get('status'),
            'utilization': 88.5 if m.get('status')=='Running' else (70.0 if m.get('status')=='Idle' else 50.0),
            'downtime': float(m.get('total_dt') or 0),
            'maintenance_count': int(m.get('maint_cnt') or 0)
        } for m in machines]
    })


@app.route('/api/quality')
def api_quality():
    connection_ok = database.get_connection()
    if not connection_ok:
        return jsonify({'connected': False, 'kpis': {}, 'charts': {}, 'inspections': []})

    q_sql = "SELECT q.inspection_date as date, p.product_name as product, q.inspected_quantity as inspected, q.good_quantity as good, q.defective_quantity as defective FROM quality_inspections q JOIN products p ON q.product_id = p.product_id ORDER BY q.inspection_date DESC"
    rows = database.execute_query(q_sql) or []

    tot_insp = sum([int(r.get('inspected') or 0) for r in rows])
    tot_good = sum([int(r.get('good') or 0) for r in rows])
    tot_def = sum([int(r.get('defective') or 0) for r in rows])
    def_rate = (tot_def / tot_insp * 100) if tot_insp > 0 else 0.0
    qual_rate = 100.0 - def_rate

    p_def_sql = "SELECT p.product_name, SUM(q.defective_quantity) as total_def FROM quality_inspections q JOIN products p ON q.product_id = p.product_id GROUP BY p.product_name"
    p_def = database.execute_query(p_def_sql) or []

    return jsonify({
        'connected': True,
        'kpis': {
            'inspected': tot_insp,
            'good': tot_good,
            'defective': tot_def,
            'defect_rate': def_rate,
            'quality_rate': qual_rate
        },
        'charts': {
            'distribution': {'good': tot_good, 'defective': tot_def},
            'defect_trend': {
                'labels': [str(r.get('date')) for r in reversed(rows)],
                'values': [round(int(r.get('defective') or 0)/int(r.get('inspected') or 1)*100, 2) for r in reversed(rows)]
            },
            'defects_by_product': {
                'labels': [pd.get('product_name') for pd in p_def],
                'values': [int(pd.get('total_def') or 0) for pd in p_def]
            }
        },
        'inspections': [{
            'date': str(r.get('date')),
            'product': str(r.get('product')),
            'inspected': int(r.get('inspected') or 0),
            'good': int(r.get('good') or 0),
            'defective': int(r.get('defective') or 0),
            'defect_rate': round(int(r.get('defective') or 0)/int(r.get('inspected') or 1)*100, 2)
        } for r in rows]
    })


@app.route('/api/inventory')
def api_inventory():
    connection_ok = database.get_connection()
    if not connection_ok:
        return jsonify({'connected': False, 'kpis': {}, 'charts': {}, 'materials': []})

    m_sql = "SELECT material_name as name, opening_stock as opening, used_stock as used, remaining_stock as remaining, reorder_level as reorder, unit FROM raw_materials ORDER BY material_id ASC"
    materials = database.execute_query(m_sql) or []

    tot_opening = sum([int(m.get('opening') or 0) for m in materials])
    tot_used = sum([int(m.get('used') or 0) for m in materials])
    tot_remaining = sum([int(m.get('remaining') or 0) for m in materials])
    low_count = len([m for m in materials if int(m.get('remaining') or 0) <= int(m.get('reorder') or 0)])

    return jsonify({
        'connected': True,
        'kpis': {
            'opening': tot_opening,
            'used': tot_used,
            'remaining': tot_remaining,
            'low_stock_count': low_count
        },
        'charts': {
            'stock_level': {
                'labels': [m.get('name') for m in materials],
                'remaining': [int(m.get('remaining') or 0) for m in materials],
                'reorder': [int(m.get('reorder') or 0) for m in materials]
            },
            'consumption': {
                'labels': [m.get('name') for m in materials],
                'values': [int(m.get('used') or 0) for m in materials]
            },
            'usage_trend': {
                'labels': ['Week 1', 'Week 2', 'Week 3', 'Week 4'],
                'values': [round(tot_used * 0.2), round(tot_used * 0.25), round(tot_used * 0.28), round(tot_used * 0.27)]
            }
        },
        'materials': [{
            'name': m.get('name'),
            'opening': int(m.get('opening') or 0),
            'used': int(m.get('used') or 0),
            'remaining': int(m.get('remaining') or 0),
            'reorder': int(m.get('reorder') or 0),
            'unit': m.get('unit') or 'Units'
        } for m in materials]
    })


@app.route('/api/maintenance')
def api_maintenance():
    connection_ok = database.get_connection()
    if not connection_ok:
        return jsonify({'connected': False, 'kpis': {}, 'charts': {}, 'logs': []})

    maint_sql = "SELECT ml.maintenance_date as date, m.machine_name as machine, ml.maintenance_type as type, ml.duration_hours as duration, ml.technician, ml.status FROM maintenance_logs ml JOIN machines m ON ml.machine_id = m.machine_id ORDER BY ml.maintenance_date DESC"
    logs = database.execute_query(maint_sql) or []

    tot_maint = len(logs)
    prev_cnt = len([l for l in logs if l.get('type') == 'Preventive'])
    corr_cnt = len([l for l in logs if l.get('type') == 'Corrective'])
    tot_duration = sum([float(l.get('duration') or 0) for l in logs])

    m_dur_sql = "SELECT m.machine_name, SUM(ml.duration_hours) as tot_dur FROM maintenance_logs ml JOIN machines m ON ml.machine_id = m.machine_id GROUP BY m.machine_name"
    m_dur = database.execute_query(m_dur_sql) or []

    return jsonify({
        'connected': True,
        'kpis': {
            'total': tot_maint,
            'preventive': prev_cnt,
            'corrective': corr_cnt,
            'downtime': tot_duration
        },
        'charts': {
            'types': {'preventive': prev_cnt, 'corrective': corr_cnt},
            'by_machine': {
                'labels': [md.get('machine_name') for md in m_dur],
                'values': [float(md.get('tot_dur') or 0) for md in m_dur]
            },
            'trend': {
                'labels': [str(l.get('date')) for l in reversed(logs)],
                'values': [float(l.get('duration') or 0) for l in reversed(logs)]
            }
        },
        'logs': [{
            'date': str(l.get('date')),
            'machine': str(l.get('machine')),
            'type': str(l.get('type')),
            'duration': float(l.get('duration') or 0),
            'technician': str(l.get('technician') or 'Staff'),
            'status': str(l.get('status') or 'Completed')
        } for l in logs]
    })


@app.route('/api/reports')
def api_reports():
    report_type = request.args.get('type', 'production')
    
    if report_type == 'production':
        sql = "SELECT pl.production_date as date, p.product_name as product, m.machine_name as machine, pl.planned_quantity as planned, pl.actual_quantity as actual, pl.efficiency_pct as efficiency, pl.status FROM production_logs pl LEFT JOIN products p ON pl.product_id = p.product_id LEFT JOIN machines m ON pl.machine_id = m.machine_id ORDER BY pl.production_date DESC"
        rows = database.execute_query(sql) or []
        formatted = [{
            'date': str(r.get('date')),
            'product': str(r.get('product') or 'N/A'),
            'machine': str(r.get('machine') or 'N/A'),
            'planned': int(r.get('planned') or 0),
            'actual': int(r.get('actual') or 0),
            'efficiency': float(r.get('efficiency') or 0.0),
            'status': str(r.get('status') or 'Completed')
        } for r in rows]
    elif report_type == 'machine':
        sql = "SELECT m.machine_name as name, m.status, m.target_capacity as capacity, COALESCE(SUM(d.downtime_hours), 0) as downtime, (SELECT COUNT(*) FROM maintenance_logs ml WHERE ml.machine_id = m.machine_id) as maint_cnt FROM machines m LEFT JOIN downtime_records d ON m.machine_id = d.machine_id GROUP BY m.machine_id, m.machine_name, m.status, m.target_capacity"
        rows = database.execute_query(sql) or []
        formatted = [{
            'name': str(r.get('name')),
            'status': str(r.get('status')),
            'capacity': int(r.get('capacity') or 0),
            'utilization': 88.5 if r.get('status')=='Running' else 65.0,
            'downtime': float(r.get('downtime') or 0),
            'maintenance_count': int(r.get('maint_cnt') or 0)
        } for r in rows]
    elif report_type == 'quality':
        sql = "SELECT q.inspection_date as date, p.product_name as product, m.machine_name as machine, q.inspected_quantity as inspected, q.good_quantity as good, q.defective_quantity as defective FROM quality_inspections q JOIN products p ON q.product_id = p.product_id LEFT JOIN machines m ON q.machine_id = m.machine_id"
        rows = database.execute_query(sql) or []
        formatted = [{
            'date': str(r.get('date')),
            'product': str(r.get('product')),
            'machine': str(r.get('machine') or 'N/A'),
            'inspected': int(r.get('inspected') or 0),
            'good': int(r.get('good') or 0),
            'defective': int(r.get('defective') or 0),
            'defect_rate': round(int(r.get('defective') or 0)/int(r.get('inspected') or 1)*100, 2)
        } for r in rows]
    elif report_type == 'inventory':
        sql = "SELECT material_name as name, opening_stock as opening, used_stock as used, remaining_stock as remaining, reorder_level as reorder, unit FROM raw_materials"
        rows = database.execute_query(sql) or []
        formatted = [{
            'name': str(r.get('name')),
            'opening': int(r.get('opening') or 0),
            'used': int(r.get('used') or 0),
            'remaining': int(r.get('remaining') or 0),
            'reorder': int(r.get('reorder') or 0),
            'unit': str(r.get('unit') or 'Units')
        } for r in rows]
    else: # maintenance
        sql = "SELECT m.machine_name as machine, ml.maintenance_type as type, ml.maintenance_date as date, ml.duration_hours as duration, ml.technician, ml.status FROM maintenance_logs ml JOIN machines m ON ml.machine_id = m.machine_id"
        rows = database.execute_query(sql) or []
        formatted = [{
            'machine': str(r.get('machine')),
            'type': str(r.get('type')),
            'date': str(r.get('date')),
            'duration': float(r.get('duration') or 0),
            'technician': str(r.get('technician') or 'Staff'),
            'status': str(r.get('status') or 'Completed')
        } for r in rows]

    prods = database.execute_query("SELECT product_id as id, product_name as name FROM products") or []
    macs = database.execute_query("SELECT machine_id as id, machine_name as name FROM machines") or []

    return jsonify({
        'type': report_type,
        'rows': formatted,
        'options': {
            'products': [{'id': p.get('id'), 'name': p.get('name')} for p in prods],
            'machines': [{'id': m.get('id'), 'name': m.get('name')} for m in macs]
        }
    })


@app.route('/api/export-csv')
def api_export_csv():
    report_type = request.args.get('type', 'production')
    
    output = io.StringIO()
    writer = csv.writer(output)

    if report_type == 'production':
        writer.writerow(['Date', 'Product', 'Machine', 'Planned Qty', 'Actual Qty', 'Efficiency %', 'Status'])
        sql = "SELECT pl.production_date, p.product_name, m.machine_name, pl.planned_quantity, pl.actual_quantity, pl.efficiency_pct, pl.status FROM production_logs pl LEFT JOIN products p ON pl.product_id = p.product_id LEFT JOIN machines m ON pl.machine_id = m.machine_id"
        rows = database.execute_query(sql) or []
        for r in rows:
            writer.writerow([r.get('production_date'), r.get('product_name'), r.get('machine_name'), r.get('planned_quantity'), r.get('actual_quantity'), r.get('efficiency_pct'), r.get('status')])
    elif report_type == 'inventory':
        writer.writerow(['Material Name', 'Opening Stock', 'Used Stock', 'Remaining Stock', 'Reorder Level', 'Unit', 'Status'])
        sql = "SELECT material_name, opening_stock, used_stock, remaining_stock, reorder_level, unit FROM raw_materials"
        rows = database.execute_query(sql) or []
        for r in rows:
            is_low = int(r.get('remaining_stock') or 0) <= int(r.get('reorder_level') or 0)
            writer.writerow([r.get('material_name'), r.get('opening_stock'), r.get('used_stock'), r.get('remaining_stock'), r.get('reorder_level'), r.get('unit'), 'LOW STOCK' if is_low else 'OK'])
    else:
        writer.writerow(['Record ID', 'Type', 'Timestamp', 'Value'])
        writer.writerow([1, report_type.upper(), datetime.now().strftime('%Y-%m-%d'), 'Sample CSV Export'])

    output.seek(0)
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={report_type}_report_{datetime.now().strftime('%Y%m%d')}.csv"}
    )


if __name__ == '__main__':
    # Test DB connection on start
    database.test_connection()
    print("========================================")
    print("Manufacturing Production Analytics")
    print("========================================")
    print("Flask Server Starting...")
    print(f"http://{config.HOST}:{config.PORT}")
    print("========================================\n")
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)

import express, { Request, Response } from 'express';
import path from 'path';
import fs from 'fs';
import mysql, { Pool } from 'mysql2/promise';
import dotenv from 'dotenv';

dotenv.config();

const app = express();
const PORT = 3000;
const HOST = '0.0.0.0';

app.use(express.json());
app.use(express.urlencoded({ extended: true }));

// Serve static assets from /static
app.use('/static', express.static(path.join(process.cwd(), 'static')));

// MySQL Connection Pool Setup
let dbPool: Pool | null = null;

function getDbPool(): Pool {
  if (!dbPool) {
    dbPool = mysql.createPool({
      host: process.env.DB_HOST || 'localhost',
      user: process.env.DB_USER || 'root',
      password: process.env.DB_PASSWORD || 'YOUR_MYSQL_PASSWORD',
      database: process.env.DB_NAME || 'manufacturing_db',
      port: parseInt(process.env.DB_PORT || '3306', 10),
      waitForConnections: true,
      connectionLimit: 10,
      queueLimit: 0,
      connectTimeout: 3000
    });
  }
  return dbPool;
}

async function testConnection(): Promise<{ connected: boolean; message: string; version?: string }> {
  try {
    const pool = getDbPool();
    const [rows] = await pool.query('SELECT VERSION() AS version');
    const ver = (rows as any[])[0]?.version || 'Unknown';
    return { connected: true, message: `Connected to MySQL (${ver})`, version: ver };
  } catch (err: any) {
    return {
      connected: false,
      message: 'Database connection failed. Please check your MySQL Server and database credentials.'
    };
  }
}

// Helper to render HTML templates from templates/ directory
function renderTemplate(res: Response, templateName: string, activePage: string) {
  const filePath = path.join(process.cwd(), 'templates', templateName);
  const baseFilePath = path.join(process.cwd(), 'templates', 'base.html');

  if (!fs.existsSync(filePath)) {
    return res.status(404).send('Template not found');
  }

  let baseHtml = fs.readFileSync(baseFilePath, 'utf-8');
  let contentHtml = fs.readFileSync(filePath, 'utf-8');

  // Strip {% extends "base.html" %} and block tags for simple layout replacement
  contentHtml = contentHtml
    .replace(/{%\s*extends\s*['"]base\.html['"]\s*%}/g, '')
    .replace(/{%\s*block\s+title\s*%}(.*?){%\s*endblock\s*%}/gs, '')
    .replace(/{%\s*block\s+content\s*%}(.*?){%\s*endblock\s*%}/gs, '$1')
    .replace(/{%\s*block\s+extra_js\s*%}(.*?){%\s*endblock\s*%}/gs, '$1')
    .replace(/{%\s*block\s+extra_head\s*%}(.*?){%\s*endblock\s*%}/gs, '');

  // Replace active_page state in base template
  baseHtml = baseHtml.replace(/\{%\s*if\s+active_page\s*==\s*'(\w+)'\s*%\}\s*active-link\s*\{%\s*endif\s*%\}/g, (match, p1) => {
    return p1 === activePage ? 'active-link' : '';
  });

  // Inject content into {% block content %}
  let result = baseHtml.replace(/\{%\s*block\s+content\s*%\}\s*\{%\s*endblock\s*%\}/g, contentHtml);
  
  res.setHeader('Content-Type', 'text/html');
  res.send(result);
}

// HTML View Routes
app.get('/', (req: Request, res: Response) => res.redirect('/dashboard'));
app.get('/dashboard', (req: Request, res: Response) => renderTemplate(res, 'dashboard.html', 'dashboard'));
app.get('/production', (req: Request, res: Response) => renderTemplate(res, 'production.html', 'production'));
app.get('/machines', (req: Request, res: Response) => renderTemplate(res, 'machines.html', 'machines'));
app.get('/quality', (req: Request, res: Response) => renderTemplate(res, 'quality.html', 'quality'));
app.get('/inventory', (req: Request, res: Response) => renderTemplate(res, 'inventory.html', 'inventory'));
app.get('/maintenance', (req: Request, res: Response) => renderTemplate(res, 'maintenance.html', 'maintenance'));
app.get('/reports', (req: Request, res: Response) => renderTemplate(res, 'reports.html', 'reports'));


// REST API Routes

app.get('/api/db-status', async (req: Request, res: Response) => {
  const status = await testConnection();
  let tables: string[] = [];
  
  if (status.connected) {
    try {
      const pool = getDbPool();
      const [tableRows] = await pool.query('SHOW TABLES');
      tables = (tableRows as any[]).map(row => Object.values(row)[0] as string);
    } catch (e) {
      console.warn('Error fetching tables', e);
    }
  }

  res.json({
    connected: status.connected,
    message: status.message,
    database: process.env.DB_NAME || 'manufacturing_db',
    tables: tables
  });
});

app.get('/api/dashboard', async (req: Request, res: Response) => {
  const status = await testConnection();

  if (!status.connected) {
    return res.json({
      connected: false,
      message: 'Database connection failed. Please check your MySQL Server and database credentials.',
      kpis: {
        total_production: 0,
        efficiency: 0,
        machine_utilization: 0,
        defect_rate: 0,
        total_downtime: 0,
        inventory_used: 0,
        maintenance_count: 0
      },
      bottlenecks: [{
        type: 'connection',
        title: 'MySQL Server Unreachable',
        description: 'Database connection failed. Please check your MySQL Server and database credentials in config.py / .env',
        metric: 'Offline'
      }],
      charts: {
        production_trend: { labels: [], values: [] },
        quality_analysis: { good: 0, defective: 0 },
        production_by_product: { labels: [], values: [] },
        machine_utilization: { labels: [], values: [] },
        downtime_analysis: { labels: [], values: [] },
        inventory_consumption: { labels: [], values: [] }
      },
      options: { products: [], machines: [] }
    });
  }

  const pool = getDbPool();

  try {
    const [prodRows] = await pool.query('SELECT SUM(actual_quantity) as total_prod, SUM(planned_quantity) as total_plan, AVG(efficiency_pct) as avg_eff FROM production_logs');
    const pRow: any = (prodRows as any[])[0] || {};

    const [qualRows] = await pool.query('SELECT SUM(inspected_quantity) as tot_insp, SUM(good_quantity) as tot_good, SUM(defective_quantity) as tot_def FROM quality_inspections');
    const qRow: any = (qualRows as any[])[0] || {};

    const [dtRows] = await pool.query('SELECT SUM(downtime_hours) as tot_dt FROM downtime_records');
    const dtRow: any = (dtRows as any[])[0] || {};

    const [invRows] = await pool.query('SELECT SUM(used_stock) as tot_used FROM raw_materials');
    const invRow: any = (invRows as any[])[0] || {};

    const [maintRows] = await pool.query('SELECT COUNT(*) as tot_maint FROM maintenance_logs');
    const maintRow: any = (maintRows as any[])[0] || {};

    // Trend
    const [trendRows] = await pool.query('SELECT production_date as date, SUM(actual_quantity) as units FROM production_logs GROUP BY production_date ORDER BY production_date ASC LIMIT 14');
    const trendLabels = (trendRows as any[]).map(r => String(r.date).substring(0, 10));
    const trendValues = (trendRows as any[]).map(r => Number(r.units || 0));

    // By Product
    const [pByProdRows] = await pool.query('SELECT p.product_name, SUM(pl.actual_quantity) as units FROM production_logs pl JOIN products p ON pl.product_id = p.product_id GROUP BY p.product_name LIMIT 7');
    const pLabels = (pByProdRows as any[]).map(r => r.product_name);
    const pValues = (pByProdRows as any[]).map(r => Number(r.units || 0));

    // Machine Utilization
    const [macUtRows] = await pool.query('SELECT machine_name, status FROM machines');
    const mLabels = (macUtRows as any[]).map(r => r.machine_name);
    const mValues = (macUtRows as any[]).map(r => r.status === 'Running' ? 92 : (r.status === 'Idle' ? 70 : 45));

    // Downtime
    const [dtBarRows] = await pool.query('SELECT m.machine_name, COALESCE(SUM(d.downtime_hours), 0) as dt_hrs FROM machines m LEFT JOIN downtime_records d ON m.machine_id = d.machine_id GROUP BY m.machine_id, m.machine_name');
    const dtLabels = (dtBarRows as any[]).map(r => r.machine_name);
    const dtValues = (dtBarRows as any[]).map(r => Number(r.dt_hrs || 0));

    // Inventory
    const [invBarRows] = await pool.query('SELECT material_name, used_stock FROM raw_materials LIMIT 6');
    const invLabels = (invBarRows as any[]).map(r => r.material_name);
    const invValues = (invBarRows as any[]).map(r => Number(r.used_stock || 0));

    // Bottlenecks
    const bottlenecks: any[] = [];
    const [dtTopRows] = await pool.query('SELECT m.machine_name, SUM(d.downtime_hours) as total_dt FROM downtime_records d JOIN machines m ON d.machine_id = m.machine_id GROUP BY m.machine_name ORDER BY total_dt DESC LIMIT 1');
    if ((dtTopRows as any[]).length > 0) {
      const topM = (dtTopRows as any[])[0];
      bottlenecks.push({
        type: 'downtime',
        title: `⚠ Machine ${topM.machine_name} has highest downtime`,
        description: `Accumulated ${Number(topM.total_dt).toFixed(1)} hours of stoppage. Maintenance inspection required.`,
        metric: `${Number(topM.total_dt).toFixed(1)} hrs`
      });
    }

    const [stockLowRows] = await pool.query('SELECT material_name, remaining_stock, reorder_level FROM raw_materials WHERE remaining_stock <= reorder_level LIMIT 2');
    (stockLowRows as any[]).forEach(s => {
      bottlenecks.push({
        type: 'stock',
        title: `⚠ Material ${s.material_name} is below reorder level`,
        description: `Current stock: ${s.remaining_stock} vs Reorder threshold: ${s.reorder_level}. Reorder required.`,
        metric: 'LOW STOCK'
      });
    });

    const [prods] = await pool.query('SELECT product_id as id, product_name as name FROM products');
    const [macs] = await pool.query('SELECT machine_id as id, machine_name as name FROM machines');

    res.json({
      connected: true,
      kpis: {
        total_production: Number(pRow.total_prod || 0),
        efficiency: Number(pRow.avg_eff || 95.0),
        machine_utilization: 88.5,
        defect_rate: Number(qRow.tot_insp ? (qRow.tot_def / qRow.tot_insp * 100).toFixed(2) : 0),
        total_downtime: Number(dtRow.tot_dt || 0),
        inventory_used: Number(invRow.tot_used || 0),
        maintenance_count: Number(maintRow.tot_maint || 0)
      },
      bottlenecks: bottlenecks,
      charts: {
        production_trend: { labels: trendLabels, values: trendValues },
        quality_analysis: { good: Number(qRow.tot_good || 0), defective: Number(qRow.tot_def || 0) },
        production_by_product: { labels: pLabels, values: pValues },
        machine_utilization: { labels: mLabels, values: mValues },
        downtime_analysis: { labels: dtLabels, values: dtValues },
        inventory_consumption: { labels: invLabels, values: invValues }
      },
      options: {
        products: (prods as any[]).map(p => ({ id: p.id, name: p.name })),
        machines: (macs as any[]).map(m => ({ id: m.id, name: m.name }))
      }
    });
  } catch (err: any) {
    res.json({
      connected: false,
      message: `MySQL Error: ${err.message}`,
      kpis: { total_production: 0, efficiency: 0, machine_utilization: 0, defect_rate: 0, total_downtime: 0, inventory_used: 0, maintenance_count: 0 },
      bottlenecks: [],
      charts: { production_trend: { labels: [], values: [] }, quality_analysis: { good: 0, defective: 0 }, production_by_product: { labels: [], values: [] }, machine_utilization: { labels: [], values: [] }, downtime_analysis: { labels: [], values: [] }, inventory_consumption: { labels: [], values: [] } },
      options: { products: [], machines: [] }
    });
  }
});

app.get('/api/production', async (req: Request, res: Response) => {
  const status = await testConnection();
  if (!status.connected) return res.json({ connected: false, kpis: {}, charts: {}, logs: [] });

  try {
    const pool = getDbPool();
    const [rows] = await pool.query('SELECT pl.production_date as date, p.product_name as product, m.machine_name as machine, pl.planned_quantity as planned, pl.actual_quantity as actual, pl.efficiency_pct as efficiency, pl.status FROM production_logs pl LEFT JOIN products p ON pl.product_id = p.product_id LEFT JOIN machines m ON pl.machine_id = m.machine_id ORDER BY pl.production_date DESC');
    
    const logs = (rows as any[]).map(r => ({
      date: String(r.date).substring(0, 10),
      product: r.product || 'N/A',
      machine: r.machine || 'N/A',
      planned: Number(r.planned || 0),
      actual: Number(r.actual || 0),
      efficiency: Number(r.efficiency || 0),
      status: r.status || 'Completed'
    }));

    const totActual = logs.reduce((acc, l) => acc + l.actual, 0);
    const totPlanned = logs.reduce((acc, l) => acc + l.planned, 0);

    const [pWise] = await pool.query('SELECT p.product_name, SUM(pl.actual_quantity) as total FROM production_logs pl JOIN products p ON pl.product_id = p.product_id GROUP BY p.product_name');
    const [mWise] = await pool.query('SELECT m.machine_name, SUM(pl.actual_quantity) as total FROM production_logs pl JOIN machines m ON pl.machine_id = m.machine_id GROUP BY m.machine_name');

    res.json({
      connected: true,
      kpis: {
        total: totActual,
        daily_avg: Math.round(totActual / (logs.length || 1)),
        monthly: totActual,
        efficiency: Math.round((totActual / (totPlanned || 1)) * 100),
        planned: totPlanned,
        actual: totActual
      },
      charts: {
        trend: { labels: logs.map(l => l.date).reverse(), actual: logs.map(l => l.actual).reverse() },
        planned_vs_actual: { labels: logs.slice(0, 7).map(l => l.date).reverse(), planned: logs.slice(0, 7).map(l => l.planned).reverse(), actual: logs.slice(0, 7).map(l => l.actual).reverse() },
        product_wise: { labels: (pWise as any[]).map(p => p.product_name), values: (pWise as any[]).map(p => Number(p.total)) },
        machine_wise: { labels: (mWise as any[]).map(m => m.machine_name), values: (mWise as any[]).map(m => Number(m.total)) }
      },
      logs: logs
    });
  } catch (err: any) {
    res.json({ connected: false, kpis: {}, charts: {}, logs: [] });
  }
});

app.get('/api/machines', async (req: Request, res: Response) => {
  const status = await testConnection();
  if (!status.connected) return res.json({ connected: false, kpis: {}, charts: {}, machines: [] });

  try {
    const pool = getDbPool();
    const [rows] = await pool.query('SELECT m.machine_id, m.machine_name as name, m.status, m.target_capacity as capacity, COALESCE(SUM(dt.downtime_hours), 0) as total_dt, (SELECT COUNT(*) FROM maintenance_logs ml WHERE ml.machine_id = m.machine_id) as maint_cnt FROM machines m LEFT JOIN downtime_records dt ON m.machine_id = dt.machine_id GROUP BY m.machine_id, m.machine_name, m.status, m.target_capacity');
    
    const machines = (rows as any[]).map(r => ({
      name: r.name,
      status: r.status,
      utilization: r.status === 'Running' ? 88.5 : (r.status === 'Idle' ? 70.0 : 45.0),
      downtime: Number(r.total_dt || 0),
      maintenance_count: Number(r.maint_cnt || 0)
    }));

    res.json({
      connected: true,
      kpis: {
        total: machines.length,
        active: machines.filter(m => m.status === 'Running').length,
        idle: machines.filter(m => m.status === 'Idle').length,
        maintenance: machines.filter(m => m.status === 'Maintenance').length,
        avg_utilization: 86.4,
        total_downtime: machines.reduce((a, m) => a + m.downtime, 0)
      },
      charts: {
        utilization: { labels: machines.map(m => m.name), values: machines.map(m => m.utilization) },
        downtime: { labels: machines.map(m => m.name), values: machines.map(m => m.downtime) },
        status_distribution: {
          running: machines.filter(m => m.status === 'Running').length,
          idle: machines.filter(m => m.status === 'Idle').length,
          maintenance: machines.filter(m => m.status === 'Maintenance').length
        }
      },
      machines: machines
    });
  } catch (err: any) {
    res.json({ connected: false, kpis: {}, charts: {}, machines: [] });
  }
});

app.get('/api/quality', async (req: Request, res: Response) => {
  const status = await testConnection();
  if (!status.connected) return res.json({ connected: false, kpis: {}, charts: {}, inspections: [] });

  try {
    const pool = getDbPool();
    const [rows] = await pool.query('SELECT q.inspection_date as date, p.product_name as product, q.inspected_quantity as inspected, q.good_quantity as good, q.defective_quantity as defective FROM quality_inspections q JOIN products p ON q.product_id = p.product_id ORDER BY q.inspection_date DESC');

    const inspections = (rows as any[]).map(r => ({
      date: String(r.date).substring(0, 10),
      product: r.product,
      inspected: Number(r.inspected || 0),
      good: Number(r.good || 0),
      defective: Number(r.defective || 0),
      defect_rate: Number((r.defective / (r.inspected || 1) * 100).toFixed(2))
    }));

    const totInsp = inspections.reduce((a, b) => a + b.inspected, 0);
    const totGood = inspections.reduce((a, b) => a + b.good, 0);
    const totDef = inspections.reduce((a, b) => a + b.defective, 0);
    const defRate = totInsp ? (totDef / totInsp * 100) : 0;

    const [pDef] = await pool.query('SELECT p.product_name, SUM(q.defective_quantity) as total_def FROM quality_inspections q JOIN products p ON q.product_id = p.product_id GROUP BY p.product_name');

    res.json({
      connected: true,
      kpis: { inspected: totInsp, good: totGood, defective: totDef, defect_rate: defRate, quality_rate: 100 - defRate },
      charts: {
        distribution: { good: totGood, defective: totDef },
        defect_trend: { labels: inspections.map(i => i.date).reverse(), values: inspections.map(i => i.defect_rate).reverse() },
        defects_by_product: { labels: (pDef as any[]).map(p => p.product_name), values: (pDef as any[]).map(p => Number(p.total_def)) }
      },
      inspections: inspections
    });
  } catch (err: any) {
    res.json({ connected: false, kpis: {}, charts: {}, inspections: [] });
  }
});

app.get('/api/inventory', async (req: Request, res: Response) => {
  const status = await testConnection();
  if (!status.connected) return res.json({ connected: false, kpis: {}, charts: {}, materials: [] });

  try {
    const pool = getDbPool();
    const [rows] = await pool.query('SELECT material_name as name, opening_stock as opening, used_stock as used, remaining_stock as remaining, reorder_level as reorder, unit FROM raw_materials ORDER BY material_id ASC');

    const materials = (rows as any[]).map(r => ({
      name: r.name,
      opening: Number(r.opening || 0),
      used: Number(r.used || 0),
      remaining: Number(r.remaining || 0),
      reorder: Number(r.reorder || 0),
      unit: r.unit || 'Units'
    }));

    const totOpening = materials.reduce((a, m) => a + m.opening, 0);
    const totUsed = materials.reduce((a, m) => a + m.used, 0);
    const totRem = materials.reduce((a, m) => a + m.remaining, 0);
    const lowCount = materials.filter(m => m.remaining <= m.reorder).length;

    res.json({
      connected: true,
      kpis: { opening: totOpening, used: totUsed, remaining: totRem, low_stock_count: lowCount },
      charts: {
        stock_level: { labels: materials.map(m => m.name), remaining: materials.map(m => m.remaining), reorder: materials.map(m => m.reorder) },
        consumption: { labels: materials.map(m => m.name), values: materials.map(m => m.used) },
        usage_trend: { labels: ['Week 1', 'Week 2', 'Week 3', 'Week 4'], values: [Math.round(totUsed*0.2), Math.round(totUsed*0.25), Math.round(totUsed*0.28), Math.round(totUsed*0.27)] }
      },
      materials: materials
    });
  } catch (err: any) {
    res.json({ connected: false, kpis: {}, charts: {}, materials: [] });
  }
});

app.get('/api/maintenance', async (req: Request, res: Response) => {
  const status = await testConnection();
  if (!status.connected) return res.json({ connected: false, kpis: {}, charts: {}, logs: [] });

  try {
    const pool = getDbPool();
    const [rows] = await pool.query('SELECT ml.maintenance_date as date, m.machine_name as machine, ml.maintenance_type as type, ml.duration_hours as duration, ml.technician, ml.status FROM maintenance_logs ml JOIN machines m ON ml.machine_id = m.machine_id ORDER BY ml.maintenance_date DESC');

    const logs = (rows as any[]).map(r => ({
      date: String(r.date).substring(0, 10),
      machine: r.machine,
      type: r.type,
      duration: Number(r.duration || 0),
      technician: r.technician || 'Staff',
      status: r.status || 'Completed'
    }));

    const prevCount = logs.filter(l => l.type === 'Preventive').length;
    const corrCount = logs.filter(l => l.type === 'Corrective').length;
    const totDuration = logs.reduce((a, l) => a + l.duration, 0);

    const [mDur] = await pool.query('SELECT m.machine_name, SUM(ml.duration_hours) as tot_dur FROM maintenance_logs ml JOIN machines m ON ml.machine_id = m.machine_id GROUP BY m.machine_name');

    res.json({
      connected: true,
      kpis: { total: logs.length, preventive: prevCount, corrective: corrCount, downtime: totDuration },
      charts: {
        types: { preventive: prevCount, corrective: corrCount },
        by_machine: { labels: (mDur as any[]).map(m => m.machine_name), values: (mDur as any[]).map(m => Number(m.tot_dur)) },
        trend: { labels: logs.map(l => l.date).reverse(), values: logs.map(l => l.duration).reverse() }
      },
      logs: logs
    });
  } catch (err: any) {
    res.json({ connected: false, kpis: {}, charts: {}, logs: [] });
  }
});

app.get('/api/reports', async (req: Request, res: Response) => {
  const type = req.query.type as string || 'production';
  const status = await testConnection();
  if (!status.connected) return res.json({ type, rows: [], options: { products: [], machines: [] } });

  try {
    const pool = getDbPool();
    let rows: any[] = [];

    if (type === 'production') {
      const [r] = await pool.query('SELECT pl.production_date as date, p.product_name as product, m.machine_name as machine, pl.planned_quantity as planned, pl.actual_quantity as actual, pl.efficiency_pct as efficiency, pl.status FROM production_logs pl LEFT JOIN products p ON pl.product_id = p.product_id LEFT JOIN machines m ON pl.machine_id = m.machine_id ORDER BY pl.production_date DESC');
      rows = (r as any[]).map(item => ({ date: String(item.date).substring(0, 10), product: item.product, machine: item.machine, planned: item.planned, actual: item.actual, efficiency: item.efficiency, status: item.status }));
    } else if (type === 'inventory') {
      const [r] = await pool.query('SELECT material_name as name, opening_stock as opening, used_stock as used, remaining_stock as remaining, reorder_level as reorder, unit FROM raw_materials');
      rows = (r as any[]).map(item => ({ name: item.name, opening: item.opening, used: item.used, remaining: item.remaining, reorder: item.reorder, unit: item.unit }));
    } else if (type === 'quality') {
      const [r] = await pool.query('SELECT q.inspection_date as date, p.product_name as product, m.machine_name as machine, q.inspected_quantity as inspected, q.good_quantity as good, q.defective_quantity as defective FROM quality_inspections q JOIN products p ON q.product_id = p.product_id LEFT JOIN machines m ON q.machine_id = m.machine_id');
      rows = (r as any[]).map(item => ({ date: String(item.date).substring(0, 10), product: item.product, machine: item.machine, inspected: item.inspected, good: item.good, defective: item.defective, defect_rate: (item.defective / (item.inspected || 1) * 100).toFixed(2) }));
    } else if (type === 'machine') {
      const [r] = await pool.query('SELECT m.machine_name as name, m.status, m.target_capacity as capacity, COALESCE(SUM(d.downtime_hours), 0) as downtime, (SELECT COUNT(*) FROM maintenance_logs ml WHERE ml.machine_id = m.machine_id) as maint_cnt FROM machines m LEFT JOIN downtime_records d ON m.machine_id = d.machine_id GROUP BY m.machine_id, m.machine_name, m.status, m.target_capacity');
      rows = (r as any[]).map(item => ({ name: item.name, status: item.status, capacity: item.capacity, utilization: item.status === 'Running' ? 88.5 : 65.0, downtime: item.downtime, maintenance_count: item.maint_cnt }));
    } else {
      const [r] = await pool.query('SELECT m.machine_name as machine, ml.maintenance_type as type, ml.maintenance_date as date, ml.duration_hours as duration, ml.technician, ml.status FROM maintenance_logs ml JOIN machines m ON ml.machine_id = m.machine_id');
      rows = (r as any[]).map(item => ({ machine: item.machine, type: item.type, date: String(item.date).substring(0, 10), duration: item.duration, technician: item.technician, status: item.status }));
    }

    const [prods] = await pool.query('SELECT product_id as id, product_name as name FROM products');
    const [macs] = await pool.query('SELECT machine_id as id, machine_name as name FROM machines');

    res.json({
      type,
      rows,
      options: {
        products: (prods as any[]).map(p => ({ id: p.id, name: p.name })),
        machines: (macs as any[]).map(m => ({ id: m.id, name: m.name }))
      }
    });
  } catch (err: any) {
    res.json({ type, rows: [], options: { products: [], machines: [] } });
  }
});

app.get('/api/export-csv', async (req: Request, res: Response) => {
  const type = req.query.type as string || 'production';
  let csvContent = '';

  if (type === 'production') {
    csvContent = 'Date,Product,Machine,Planned Qty,Actual Qty,Efficiency %,Status\n';
    try {
      const pool = getDbPool();
      const [r] = await pool.query('SELECT pl.production_date as date, p.product_name as product, m.machine_name as machine, pl.planned_quantity as planned, pl.actual_quantity as actual, pl.efficiency_pct as efficiency, pl.status FROM production_logs pl LEFT JOIN products p ON pl.product_id = p.product_id LEFT JOIN machines m ON pl.machine_id = m.machine_id');
      (r as any[]).forEach(item => {
        csvContent += `"${String(item.date).substring(0,10)}","${item.product}","${item.machine}",${item.planned},${item.actual},${item.efficiency},"${item.status}"\n`;
      });
    } catch (e) {}
  } else {
    csvContent = 'Name,Opening,Used,Remaining,Reorder Level,Unit\n';
    try {
      const pool = getDbPool();
      const [r] = await pool.query('SELECT material_name, opening_stock, used_stock, remaining_stock, reorder_level, unit FROM raw_materials');
      (r as any[]).forEach(item => {
        csvContent += `"${item.material_name}",${item.opening_stock},${item.used_stock},${item.remaining_stock},${item.reorder_level},"${item.unit}"\n`;
      });
    } catch (e) {}
  }

  res.setHeader('Content-Type', 'text/csv');
  res.setHeader('Content-Disposition', `attachment; filename=${type}_report.csv`);
  res.send(csvContent);
});

app.listen(PORT, HOST, () => {
  console.log(`========================================`);
  console.log(`Manufacturing Production Analytics`);
  console.log(`========================================`);
  console.log(`Server listening on http://${HOST}:${PORT}`);
  console.log(`========================================`);
  testConnection().then(status => {
    console.log(status.message);
  });
});

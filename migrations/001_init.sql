-- ponytail: sqlite for hackathon speed; swap types if DATABASE_URL becomes postgres
CREATE TABLE IF NOT EXISTS medicines (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  generic_name TEXT NOT NULL UNIQUE,
  brands TEXT NOT NULL DEFAULT '[]',
  category TEXT
);

CREATE TABLE IF NOT EXISTS runs (
  id TEXT PRIMARY KEY,
  started_at TEXT NOT NULL,
  finished_at TEXT,
  source TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS records (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  run_id TEXT NOT NULL REFERENCES runs(id),
  medicine_id INTEGER REFERENCES medicines(id),
  unmatched INTEGER NOT NULL DEFAULT 0,
  pharmacy TEXT NOT NULL,
  medicine_name TEXT,
  generic_name TEXT,
  brand TEXT,
  pack_size TEXT,
  price REAL,
  mrp REAL,
  discount_percent REAL,
  stock_status TEXT NOT NULL,
  manufacturer TEXT,
  product_url TEXT,
  scraped_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_records_run ON records(run_id);
CREATE INDEX IF NOT EXISTS idx_records_medicine ON records(medicine_id);

CREATE TABLE IF NOT EXISTS healing_events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  collector_id TEXT,
  triggered_by_rule TEXT,
  timestamp TEXT,
  selector_before TEXT,
  selector_after TEXT,
  outcome TEXT
);

CREATE TABLE IF NOT EXISTS health_scores (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  collector_id TEXT,
  run_id TEXT,
  score REAL,
  created_at TEXT
);

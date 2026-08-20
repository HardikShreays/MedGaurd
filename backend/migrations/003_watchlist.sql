CREATE TABLE IF NOT EXISTS watchlist (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  medicine_id INTEGER NOT NULL REFERENCES medicines(id),
  pharmacy TEXT,
  price_below REAL,
  notify_restock INTEGER NOT NULL DEFAULT 0,
  active INTEGER NOT NULL DEFAULT 1,
  note TEXT,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS alerts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  watchlist_id INTEGER REFERENCES watchlist(id) ON DELETE SET NULL,
  run_id TEXT,
  medicine_id INTEGER,
  pharmacy TEXT,
  kind TEXT NOT NULL,
  price REAL,
  detail TEXT NOT NULL,
  delivered INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_alerts_watch ON alerts(watchlist_id, kind);

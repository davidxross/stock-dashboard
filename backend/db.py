import aiosqlite
import json
from config import settings

DB_PATH = settings.db_path

CREATE_TABLES = """
CREATE TABLE IF NOT EXISTS watchlist (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT UNIQUE NOT NULL,
    company TEXT,
    target_price REAL,
    notes TEXT,
    sector TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS recommendations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    signal TEXT NOT NULL,
    confidence REAL NOT NULL,
    reasoning TEXT,
    suggested_qty INTEGER,
    suggested_price REAL,
    time_horizon TEXT,
    risk_factors TEXT,
    key_catalysts TEXT,
    stop_loss REAL,
    price_target REAL,
    market_data TEXT,
    auto_executed INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS decisions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recommendation_id INTEGER REFERENCES recommendations(id),
    action TEXT NOT NULL,
    modified_qty INTEGER,
    note TEXT,
    order_id TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS outcomes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    decision_id INTEGER REFERENCES decisions(id),
    entry_price REAL,
    exit_price REAL,
    pnl REAL,
    pnl_pct REAL,
    days_held INTEGER,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
);
"""

DEFAULT_SETTINGS = {
    "auto_confidence_threshold": str(settings.auto_confidence_threshold),
    "auto_max_trade_value": str(settings.auto_max_trade_value),
    "auto_max_daily_trades": str(settings.auto_max_daily_trades),
}


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript(CREATE_TABLES)
        for key, value in DEFAULT_SETTINGS.items():
            await db.execute(
                "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, value)
            )
        await db.commit()


async def get_setting(key: str) -> str | None:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT value FROM settings WHERE key = ?", (key,)) as cur:
            row = await cur.fetchone()
            return row[0] if row else None


async def set_setting(key: str, value: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value)
        )
        await db.commit()


async def get_all_settings() -> dict:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT key, value FROM settings") as cur:
            rows = await cur.fetchall()
            return {r[0]: r[1] for r in rows}


async def upsert_watchlist(ticker: str, company: str = None, target_price: float = None,
                            notes: str = None, sector: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO watchlist (ticker, company, target_price, notes, sector)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(ticker) DO UPDATE SET
                 company = excluded.company,
                 target_price = excluded.target_price,
                 notes = excluded.notes,
                 sector = excluded.sector""",
            (ticker.upper(), company, target_price, notes, sector),
        )
        await db.commit()


async def get_watchlist() -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM watchlist ORDER BY ticker") as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]


async def delete_watchlist_item(ticker: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM watchlist WHERE ticker = ?", (ticker.upper(),))
        await db.commit()


async def save_recommendation(ticker: str, rec: dict, market_data: dict,
                               auto_executed: bool = False) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            """INSERT INTO recommendations
               (ticker, signal, confidence, reasoning, suggested_qty, suggested_price,
                time_horizon, risk_factors, key_catalysts, stop_loss, price_target,
                market_data, auto_executed)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                ticker, rec["signal"], rec["confidence"], rec["reasoning"],
                rec["suggested_qty"], rec.get("suggested_price"),
                rec.get("time_horizon"), json.dumps(rec.get("risk_factors", [])),
                json.dumps(rec.get("key_catalysts", [])),
                rec.get("stop_loss"), rec.get("price_target"),
                json.dumps(market_data), int(auto_executed),
            ),
        )
        await db.commit()
        return cur.lastrowid


async def get_recommendations(limit: int = 50) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM recommendations ORDER BY created_at DESC LIMIT ?", (limit,)
        ) as cur:
            rows = await cur.fetchall()
            result = []
            for r in rows:
                d = dict(r)
                d["risk_factors"] = json.loads(d["risk_factors"] or "[]")
                d["key_catalysts"] = json.loads(d["key_catalysts"] or "[]")
                d["market_data"] = json.loads(d["market_data"] or "{}")
                result.append(d)
            return result


async def save_decision(recommendation_id: int, action: str, modified_qty: int = None,
                         note: str = None, order_id: str = None) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            """INSERT INTO decisions (recommendation_id, action, modified_qty, note, order_id)
               VALUES (?, ?, ?, ?, ?)""",
            (recommendation_id, action, modified_qty, note, order_id),
        )
        await db.commit()
        return cur.lastrowid


async def save_outcome(decision_id: int, entry_price: float, exit_price: float,
                        days_held: int):
    pnl = exit_price - entry_price
    pnl_pct = (pnl / entry_price) * 100 if entry_price else 0
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO outcomes (decision_id, entry_price, exit_price, pnl, pnl_pct, days_held)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (decision_id, entry_price, exit_price, pnl, pnl_pct, days_held),
        )
        await db.commit()


async def get_learning_context() -> dict:
    """Aggregate trading history for Claude's context."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row

        # Approval rates by signal type
        async with db.execute("""
            SELECT r.signal, d.action, COUNT(*) as cnt
            FROM decisions d
            JOIN recommendations r ON r.id = d.recommendation_id
            GROUP BY r.signal, d.action
        """) as cur:
            approval_rows = await cur.fetchall()

        # Average position size for approved trades
        async with db.execute("""
            SELECT AVG(r.suggested_price * d.modified_qty)
            FROM decisions d
            JOIN recommendations r ON r.id = d.recommendation_id
            WHERE d.action = 'APPROVE'
        """) as cur:
            avg_row = await cur.fetchone()
            avg_position = avg_row[0] if avg_row and avg_row[0] else 0

        # Recent 20 decisions
        async with db.execute("""
            SELECT r.created_at, r.ticker, r.signal, r.confidence,
                   d.action, d.modified_qty, r.suggested_price,
                   o.pnl_pct, o.days_held
            FROM decisions d
            JOIN recommendations r ON r.id = d.recommendation_id
            LEFT JOIN outcomes o ON o.decision_id = d.id
            ORDER BY d.created_at DESC
            LIMIT 20
        """) as cur:
            recent = await cur.fetchall()

        # Preferred sectors
        async with db.execute("""
            SELECT w.sector, COUNT(*) as cnt
            FROM decisions d
            JOIN recommendations r ON r.id = d.recommendation_id
            JOIN watchlist w ON w.ticker = r.ticker
            WHERE d.action = 'APPROVE' AND w.sector IS NOT NULL
            GROUP BY w.sector ORDER BY cnt DESC LIMIT 5
        """) as cur:
            sector_rows = await cur.fetchall()

    return {
        "approval_rates": [dict(r) for r in approval_rows],
        "avg_position": avg_position,
        "recent_decisions": [dict(r) for r in recent],
        "preferred_sectors": [r[0] for r in sector_rows],
    }


async def count_today_auto_trades() -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("""
            SELECT COUNT(*) FROM recommendations
            WHERE auto_executed = 1
              AND date(created_at) = date('now')
        """) as cur:
            row = await cur.fetchone()
            return row[0] if row else 0

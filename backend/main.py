import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware

import db
import market
import ai as ai_module
from broker import broker
from config import settings
from models import (
    WatchlistItem, WatchlistItemOut, TradeDecisionRequest,
    TradeOutcomeRequest, SettingUpdate,
)
from watchlist_importer import parse_excel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.init_db()
    # Attempt IBKR connection on startup (non-fatal if it fails)
    try:
        connected = broker.connect(settings.ibkr_host, settings.ibkr_port, settings.ibkr_client_id)
        if connected:
            logger.info("IBKR connected on startup")
        else:
            logger.warning("IBKR not available — running without broker connection")
    except Exception as e:
        logger.warning(f"IBKR startup connection failed: {e}")
    yield
    broker.disconnect()


app = FastAPI(title="AI Stock Broker", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:4173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Watchlist ──────────────────────────────────────────────────────────────

@app.get("/watchlist")
async def list_watchlist():
    return await db.get_watchlist()


@app.post("/watchlist", status_code=201)
async def add_watchlist_item(item: WatchlistItem):
    await db.upsert_watchlist(
        item.ticker, item.company, item.target_price, item.notes, item.sector
    )
    return {"status": "ok", "ticker": item.ticker.upper()}


@app.delete("/watchlist/{ticker}")
async def remove_watchlist_item(ticker: str):
    await db.delete_watchlist_item(ticker)
    return {"status": "ok"}


@app.post("/watchlist/import")
async def import_watchlist(file: UploadFile = File(...)):
    suffix = Path(file.filename).suffix.lower()
    if suffix not in (".xlsx", ".xls"):
        raise HTTPException(400, "Only .xlsx / .xls files are supported")

    contents = await file.read()
    tmp = Path(f"/tmp/{file.filename}")
    tmp.write_bytes(contents)

    try:
        items = parse_excel(tmp)
    except ValueError as e:
        raise HTTPException(400, str(e))
    finally:
        tmp.unlink(missing_ok=True)

    for item in items:
        await db.upsert_watchlist(**item)

    return {"imported": len(items), "tickers": [i["ticker"] for i in items]}


# ── Recommendations ────────────────────────────────────────────────────────

@app.post("/recommend/{ticker}")
async def get_recommendation(ticker: str):
    ticker = ticker.upper()
    watchlist = await db.get_watchlist()
    meta = next((w for w in watchlist if w["ticker"] == ticker), {"ticker": ticker})

    try:
        mkt_data = await market.gather_market_data(ticker)
    except Exception as e:
        raise HTTPException(502, f"Market data error: {e}")

    if not mkt_data.get("price"):
        raise HTTPException(404, f"No market data found for {ticker}")

    try:
        rec = await ai_module.analyse_stock(ticker, mkt_data, meta)
    except Exception as e:
        raise HTTPException(502, f"AI analysis error: {e}")

    # Semi-auto execution check
    auto_executed = False
    order_id = None
    current_settings = await db.get_all_settings()
    conf_threshold = float(current_settings.get("auto_confidence_threshold", 0.80))
    max_value = float(current_settings.get("auto_max_trade_value", 1000.0))
    max_daily = int(current_settings.get("auto_max_daily_trades", 5))
    today_count = await db.count_today_auto_trades()

    if (
        rec["signal"] in ("BUY", "SELL")
        and rec["confidence"] >= conf_threshold
        and rec["suggested_qty"] > 0
        and (rec.get("suggested_price") or mkt_data["price"]) * rec["suggested_qty"] <= max_value
        and today_count < max_daily
        and broker.is_connected
    ):
        try:
            price = rec.get("suggested_price") or mkt_data["price"]
            action = "BUY" if rec["signal"] == "BUY" else "SELL"
            order_id = broker.place_order(ticker, action, rec["suggested_qty"], price)
            auto_executed = True
            logger.info(f"Auto-executed {action} {rec['suggested_qty']} {ticker} @ {price}, order {order_id}")
        except Exception as e:
            logger.error(f"Auto-execute failed: {e}")

    rec_id = await db.save_recommendation(ticker, rec, mkt_data, auto_executed)

    if auto_executed and order_id:
        await db.save_decision(rec_id, "APPROVE", rec["suggested_qty"], "auto-executed", order_id)

    return {
        "id": rec_id,
        "ticker": ticker,
        "auto_executed": auto_executed,
        "order_id": order_id,
        "recommendation": rec,
        "market_data": mkt_data,
    }


@app.get("/recommendations")
async def list_recommendations(limit: int = 50):
    return await db.get_recommendations(limit)


@app.post("/recommendations/{rec_id}/decide")
async def decide_recommendation(rec_id: int, decision: TradeDecisionRequest):
    recs = await db.get_recommendations(limit=200)
    rec = next((r for r in recs if r["id"] == rec_id), None)
    if not rec:
        raise HTTPException(404, "Recommendation not found")

    order_id = None
    if decision.action == "APPROVE" and broker.is_connected:
        qty = decision.modified_qty or rec["suggested_qty"]
        price = rec.get("suggested_price") or rec["market_data"].get("price")
        action = "BUY" if rec["signal"] == "BUY" else "SELL"
        try:
            order_id = broker.place_order(rec["ticker"], action, qty, price)
        except Exception as e:
            logger.error(f"Manual order failed: {e}")
            raise HTTPException(502, f"Order failed: {e}")

    decision_id = await db.save_decision(
        rec_id, decision.action,
        decision.modified_qty, decision.note, order_id
    )
    return {"decision_id": decision_id, "order_id": order_id}


# ── Outcomes ───────────────────────────────────────────────────────────────

@app.post("/outcomes")
async def record_outcome(outcome: TradeOutcomeRequest):
    await db.save_outcome(
        outcome.decision_id, outcome.entry_price,
        outcome.exit_price, outcome.days_held
    )
    return {"status": "ok"}


# ── Portfolio ──────────────────────────────────────────────────────────────

@app.get("/portfolio")
async def get_portfolio():
    return {
        "connected": broker.is_connected,
        "cash": broker.get_cash() if broker.is_connected else None,
        "total_value": broker.get_total_value() if broker.is_connected else None,
        "positions": broker.get_portfolio() if broker.is_connected else [],
    }


@app.post("/broker/connect")
async def connect_broker():
    result = broker.connect(settings.ibkr_host, settings.ibkr_port, settings.ibkr_client_id)
    return {"connected": result}


# ── Settings ───────────────────────────────────────────────────────────────

@app.get("/settings")
async def get_settings():
    return await db.get_all_settings()


@app.put("/settings/{key}")
async def update_setting(key: str, body: SettingUpdate):
    allowed = {
        "auto_confidence_threshold", "auto_max_trade_value", "auto_max_daily_trades"
    }
    if key not in allowed:
        raise HTTPException(400, f"Unknown setting: {key}")
    await db.set_setting(key, body.value)
    return {"key": key, "value": body.value}


# ── Analyse all watchlist ──────────────────────────────────────────────────

@app.post("/recommend/all")
async def recommend_all():
    watchlist = await db.get_watchlist()
    if not watchlist:
        raise HTTPException(400, "Watchlist is empty")
    results = []
    for item in watchlist:
        try:
            mkt_data = await market.gather_market_data(item["ticker"])
            rec = await ai_module.analyse_stock(item["ticker"], mkt_data, item)
            rec_id = await db.save_recommendation(item["ticker"], rec, mkt_data)
            results.append({"ticker": item["ticker"], "id": rec_id, "signal": rec["signal"]})
        except Exception as e:
            results.append({"ticker": item["ticker"], "error": str(e)})
    return results

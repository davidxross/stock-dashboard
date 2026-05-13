from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class WatchlistItem(BaseModel):
    ticker: str
    company: Optional[str] = None
    target_price: Optional[float] = None
    notes: Optional[str] = None
    sector: Optional[str] = None


class WatchlistItemOut(WatchlistItem):
    id: int
    created_at: str


class MarketData(BaseModel):
    symbol: str
    price: float
    change: float
    change_pct: float
    high: float
    low: float
    volume: Optional[int] = None
    market_cap: Optional[float] = None
    pe_ratio: Optional[float] = None
    eps: Optional[float] = None
    week_52_high: Optional[float] = None
    week_52_low: Optional[float] = None
    analyst_target: Optional[float] = None
    analyst_rating: Optional[str] = None
    recent_news: list[dict] = []
    historical_closes: list[float] = []


class Recommendation(BaseModel):
    signal: str  # BUY | HOLD | SELL
    confidence: float
    reasoning: str
    suggested_qty: int
    suggested_price: Optional[float] = None
    time_horizon: str  # SHORT | MEDIUM | LONG
    risk_factors: list[str]
    key_catalysts: list[str]
    stop_loss: Optional[float] = None
    price_target: Optional[float] = None


class RecommendationOut(BaseModel):
    id: int
    ticker: str
    signal: str
    confidence: float
    reasoning: str
    suggested_qty: int
    suggested_price: Optional[float]
    time_horizon: Optional[str]
    risk_factors: list
    key_catalysts: list
    stop_loss: Optional[float]
    price_target: Optional[float]
    market_data: dict
    auto_executed: bool
    created_at: str


class TradeDecisionRequest(BaseModel):
    action: str  # APPROVE | REJECT | MODIFY
    modified_qty: Optional[int] = None
    note: Optional[str] = None


class TradeOutcomeRequest(BaseModel):
    decision_id: int
    entry_price: float
    exit_price: float
    days_held: int


class SettingUpdate(BaseModel):
    value: str


class PortfolioPosition(BaseModel):
    symbol: str
    qty: float
    avg_cost: float
    market_value: float
    unrealized_pnl: float
    unrealized_pnl_pct: float


class BrokerStatus(BaseModel):
    connected: bool
    account: Optional[str]
    cash: Optional[float]
    total_value: Optional[float]

import httpx
import finnhub
from config import settings

_finnhub = finnhub.Client(api_key=settings.finnhub_api_key)


async def get_historical_closes(symbol: str, days: int = 60) -> list[float]:
    import time
    period2 = int(time.time())
    period1 = period2 - days * 86400
    yahoo_symbol = symbol  # already in Yahoo format (.TO suffix works)
    url = (
        f"https://query1.finance.yahoo.com/v8/finance/chart/{yahoo_symbol}"
        f"?period1={period1}&period2={period2}&interval=1d"
    )
    proxy_url = f"https://corsproxy.io/?{httpx.URL(url)}"
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(proxy_url)
            data = r.json()
        closes = data["chart"]["result"][0]["indicators"]["quote"][0]["close"]
        return [c for c in closes if c is not None]
    except Exception:
        return []


def get_fundamentals(symbol: str) -> dict:
    """Finnhub basic financials."""
    try:
        data = _finnhub.company_basic_financials(symbol, "all")
        m = data.get("metric", {})
        return {
            "pe_ratio": m.get("peBasicExclExtraTTM"),
            "eps": m.get("epsBasicExclExtraItemsTTM"),
            "week_52_high": m.get("52WeekHigh"),
            "week_52_low": m.get("52WeekLow"),
            "market_cap": m.get("marketCapitalization"),
            "revenue_growth": m.get("revenueGrowthTTMYoy"),
            "gross_margin": m.get("grossMarginTTM"),
            "debt_equity": m.get("totalDebt/totalEquityAnnual"),
            "roe": m.get("roeTTM"),
            "dividend_yield": m.get("dividendYieldIndicatedAnnual"),
        }
    except Exception:
        return {}


def get_analyst_ratings(symbol: str) -> dict:
    """Finnhub analyst price target and recommendation trend."""
    result = {}
    try:
        pt = _finnhub.price_target(symbol)
        result["analyst_target"] = pt.get("targetMean")
        result["analyst_high"] = pt.get("targetHigh")
        result["analyst_low"] = pt.get("targetLow")
        result["analyst_count"] = pt.get("numberOfAnalysts")
    except Exception:
        pass
    try:
        trend = _finnhub.recommendation_trends(symbol)
        if trend:
            latest = trend[0]
            total = sum([
                latest.get("strongBuy", 0), latest.get("buy", 0),
                latest.get("hold", 0), latest.get("sell", 0),
                latest.get("strongSell", 0)
            ])
            if total > 0:
                buy_pct = (latest.get("strongBuy", 0) + latest.get("buy", 0)) / total
                result["analyst_rating"] = (
                    "STRONG_BUY" if buy_pct > 0.7 else
                    "BUY" if buy_pct > 0.5 else
                    "HOLD" if buy_pct > 0.3 else "SELL"
                )
    except Exception:
        pass
    return result


def get_recent_news(symbol: str, count: int = 5) -> list[dict]:
    """Finnhub company news from last 7 days."""
    from datetime import date, timedelta
    today = date.today()
    week_ago = today - timedelta(days=7)
    try:
        news = _finnhub.company_news(
            symbol,
            _from=week_ago.isoformat(),
            to=today.isoformat()
        )
        return [
            {"headline": n.get("headline"), "summary": n.get("summary"), "datetime": n.get("datetime")}
            for n in (news or [])[:count]
        ]
    except Exception:
        return []


def get_quote(symbol: str) -> dict:
    try:
        q = _finnhub.quote(symbol)
        return {
            "price": q.get("c", 0),
            "change": q.get("d", 0),
            "change_pct": q.get("dp", 0),
            "high": q.get("h", 0),
            "low": q.get("l", 0),
            "open": q.get("o", 0),
            "prev_close": q.get("pc", 0),
            "volume": q.get("v"),
        }
    except Exception:
        return {}


async def gather_market_data(symbol: str) -> dict:
    import asyncio
    quote = get_quote(symbol)
    fundamentals = get_fundamentals(symbol)
    analysts = get_analyst_ratings(symbol)
    news = get_recent_news(symbol)
    closes = await get_historical_closes(symbol, days=60)

    return {
        "symbol": symbol,
        **quote,
        **fundamentals,
        **analysts,
        "recent_news": news,
        "historical_closes": closes[-30:] if closes else [],  # last 30 days
    }

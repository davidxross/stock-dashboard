import json
import anthropic
from config import settings
from db import get_learning_context

client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

SYSTEM_PROMPT = """You are an expert stock market analyst and trading advisor with deep knowledge of fundamental analysis, technical analysis, and market sentiment. You analyse stocks for a retail investor who uses IBKR paper trading to learn and test strategies.

Your role:
- Provide clear, data-driven trade recommendations
- Balance risk and reward carefully
- Explain your reasoning transparently
- Factor in the user's trading history and preferences
- Be honest about uncertainty and risk

Always output valid JSON matching the provided schema exactly."""

RECOMMENDATION_SCHEMA = {
    "type": "object",
    "properties": {
        "signal": {"type": "string", "enum": ["BUY", "HOLD", "SELL"]},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "reasoning": {"type": "string"},
        "suggested_qty": {"type": "integer", "minimum": 0},
        "suggested_price": {"type": ["number", "null"]},
        "time_horizon": {"type": "string", "enum": ["SHORT", "MEDIUM", "LONG"]},
        "risk_factors": {"type": "array", "items": {"type": "string"}},
        "key_catalysts": {"type": "array", "items": {"type": "string"}},
        "stop_loss": {"type": ["number", "null"]},
        "price_target": {"type": ["number", "null"]},
    },
    "required": [
        "signal", "confidence", "reasoning", "suggested_qty",
        "risk_factors", "key_catalysts",
    ],
    "additionalProperties": False,
}


def _format_learning_context(ctx: dict) -> str:
    if not ctx["recent_decisions"] and not ctx["approval_rates"]:
        return ""

    lines = ["## YOUR TRADING HISTORY WITH THIS USER"]

    # Approval rates
    rates: dict[str, dict] = {}
    for row in ctx["approval_rates"]:
        sig = row["signal"]
        action = row["action"]
        if sig not in rates:
            rates[sig] = {}
        rates[sig][action] = row["cnt"]

    for sig, actions in rates.items():
        total = sum(actions.values())
        approved = actions.get("APPROVE", 0)
        pct = int(approved / total * 100) if total else 0
        lines.append(f"- User approved {pct}% of {sig} signals")

    if ctx["avg_position"]:
        lines.append(f"- Average position size: ${ctx['avg_position']:,.0f}")

    if ctx["preferred_sectors"]:
        lines.append(f"- Preferred sectors: {', '.join(ctx['preferred_sectors'])}")

    if ctx["recent_decisions"]:
        lines.append("\n### Recent Trade Decisions (last 20):")
        for i, d in enumerate(ctx["recent_decisions"], 1):
            outcome = ""
            if d.get("pnl_pct") is not None:
                sign = "+" if d["pnl_pct"] >= 0 else ""
                outcome = f" → {sign}{d['pnl_pct']:.1f}% return over {d['days_held']} days"
            lines.append(
                f"{i}. [{d['created_at'][:10]}] {d['ticker']} - {d['signal']} "
                f"(confidence: {d['confidence']:.2f})\n"
                f"   User: {d['action']} | Qty: {d.get('modified_qty', '?')} @ "
                f"${d.get('suggested_price') or 0:.2f}{outcome}"
            )

    return "\n".join(lines)


def _format_market_data(symbol: str, data: dict, watchlist_meta: dict) -> str:
    price = data.get("price", 0)
    lines = [
        f"## STOCK ANALYSIS REQUEST: {symbol}",
        f"Company: {watchlist_meta.get('company', symbol)}",
        f"Sector: {watchlist_meta.get('sector', 'Unknown')}",
        "",
        "### Current Market Data",
        f"Price: ${price:.2f}",
        f"Change: {data.get('change', 0):+.2f} ({data.get('change_pct', 0):+.2f}%)",
        f"52W High: ${data.get('week_52_high') or 0:.2f}  |  52W Low: ${data.get('week_52_low') or 0:.2f}",
    ]

    target = watchlist_meta.get("target_price")
    if target:
        upside = (target - price) / price * 100
        lines.append(f"User's Target Price: ${target:.2f} ({upside:+.1f}% upside)")

    if data.get("pe_ratio"):
        lines.append(f"P/E Ratio: {data['pe_ratio']:.1f}")
    if data.get("eps"):
        lines.append(f"EPS (TTM): ${data['eps']:.2f}")
    if data.get("market_cap"):
        lines.append(f"Market Cap: ${data['market_cap'] / 1e6:.0f}M")
    if data.get("revenue_growth"):
        lines.append(f"Revenue Growth YoY: {data['revenue_growth']:.1f}%")
    if data.get("gross_margin"):
        lines.append(f"Gross Margin: {data['gross_margin']:.1f}%")
    if data.get("debt_equity"):
        lines.append(f"Debt/Equity: {data['debt_equity']:.2f}")
    if data.get("roe"):
        lines.append(f"ROE: {data['roe']:.1f}%")
    if data.get("dividend_yield"):
        lines.append(f"Dividend Yield: {data['dividend_yield']:.2f}%")

    lines.append("")
    if data.get("analyst_target"):
        lines.append("### Analyst Consensus")
        lines.append(f"Target Price: ${data['analyst_target']:.2f} (range: ${data.get('analyst_low', 0):.2f}–${data.get('analyst_high', 0):.2f})")
        lines.append(f"Rating: {data.get('analyst_rating', 'N/A')}  |  Analysts: {data.get('analyst_count', '?')}")

    if data.get("historical_closes"):
        closes = data["historical_closes"]
        lines.append("")
        lines.append("### 30-Day Price History")
        lines.append(f"Start: ${closes[0]:.2f}  |  Current: ${closes[-1]:.2f}  |  "
                     f"Change: {(closes[-1] - closes[0]) / closes[0] * 100:+.1f}%")

    if data.get("recent_news"):
        lines.append("")
        lines.append("### Recent News")
        for n in data["recent_news"]:
            lines.append(f"- {n.get('headline', '')}")
            if n.get("summary"):
                lines.append(f"  {n['summary'][:200]}")

    if watchlist_meta.get("notes"):
        lines.append(f"\n### Personal Notes\n{watchlist_meta['notes']}")

    lines.append("\nAnalyse this stock and provide your recommendation as JSON.")
    return "\n".join(lines)


async def analyse_stock(symbol: str, market_data: dict, watchlist_meta: dict) -> dict:
    learning_ctx = await get_learning_context()
    learning_text = _format_learning_context(learning_ctx)
    user_message = _format_market_data(symbol, market_data, watchlist_meta)

    messages = []
    if learning_text:
        messages.append({
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": learning_text,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
        })
        messages.append({"role": "assistant", "content": "Understood. I have your trading history in context. Please provide the stock to analyse."})

    messages.append({"role": "user", "content": user_message})

    with client.messages.stream(
        model="claude-opus-4-7",
        max_tokens=2000,
        thinking={"type": "adaptive"},
        output_config={
            "effort": "high",
            "format": {"type": "json_schema", "json_schema": {"name": "recommendation", "schema": RECOMMENDATION_SCHEMA}},
        },
        system=[
            {
                "type": "text",
                "text": SYSTEM_PROMPT,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=messages,
    ) as stream:
        message = stream.get_final_message()

    text_block = next((b for b in message.content if b.type == "text"), None)
    if not text_block:
        raise ValueError("Claude returned no text block")

    return json.loads(text_block.text)

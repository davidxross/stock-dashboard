import openpyxl
from pathlib import Path


TICKER_ALIASES = {"ticker", "symbol", "stock", "code", "scrip"}
COMPANY_ALIASES = {"company", "name", "company name", "stock name", "description"}
SECTOR_ALIASES = {"sector", "industry", "category", "segment"}
TARGET_ALIASES = {"target", "target price", "price target", "tp", "pt"}
NOTES_ALIASES = {"notes", "note", "comments", "comment", "remarks"}


def _find_col(headers: list[str], aliases: set[str]) -> int | None:
    for i, h in enumerate(headers):
        if h and h.strip().lower() in aliases:
            return i
    return None


def parse_excel(path: str | Path) -> list[dict]:
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb.active

    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []

    # Find header row — first row that contains a ticker-like column
    header_idx = 0
    headers = []
    for i, row in enumerate(rows[:5]):  # check first 5 rows
        normalized = [str(c).strip().lower() if c else "" for c in row]
        if any(h in TICKER_ALIASES for h in normalized):
            header_idx = i
            headers = normalized
            break

    if not headers:
        raise ValueError("Could not find a ticker/symbol column in the spreadsheet. "
                         "Please ensure a column is labelled 'Ticker', 'Symbol', or 'Stock'.")

    ticker_col = _find_col(headers, TICKER_ALIASES)
    company_col = _find_col(headers, COMPANY_ALIASES)
    sector_col = _find_col(headers, SECTOR_ALIASES)
    target_col = _find_col(headers, TARGET_ALIASES)
    notes_col = _find_col(headers, NOTES_ALIASES)

    results = []
    for row in rows[header_idx + 1:]:
        if not row or not row[ticker_col]:
            continue
        ticker = str(row[ticker_col]).strip().upper()
        if not ticker or ticker.lower() == "none":
            continue

        def cell(idx):
            if idx is None:
                return None
            v = row[idx] if idx < len(row) else None
            return str(v).strip() if v is not None else None

        def cell_float(idx):
            v = cell(idx)
            if v is None:
                return None
            try:
                return float(v.replace(",", "").replace("$", ""))
            except ValueError:
                return None

        results.append({
            "ticker": ticker,
            "company": cell(company_col),
            "sector": cell(sector_col),
            "target_price": cell_float(target_col),
            "notes": cell(notes_col),
        })

    wb.close()
    return results

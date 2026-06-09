"""
Parse Metro grocery receipt HTML emails.

Metro receipts are HTML emails. This module tries several strategies to
extract line items because the HTML structure can vary between receipt
template versions. Run with --debug to dump raw HTML for inspection.
"""

import re
import uuid
from datetime import datetime

from bs4 import BeautifulSoup

from categorizer import categorize


_PRICE_RE = re.compile(r"\$?\s*([\d,]+\.\d{2})")
_DATE_RE = re.compile(
    r"(\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|"
    r"Dec(?:ember)?)\s+\d{1,2},?\s+\d{4}\b"
    r"|\b\d{4}[-/]\d{2}[-/]\d{2}\b"
    r"|\b\d{1,2}[-/]\d{1,2}[-/]\d{4}\b)",
    re.IGNORECASE,
)


def _parse_price(text: str) -> float | None:
    m = _PRICE_RE.search(text)
    if m:
        return float(m.group(1).replace(",", ""))
    return None


def _parse_date(text: str) -> str | None:
    m = _DATE_RE.search(text)
    if not m:
        return None
    raw = m.group(0).strip().rstrip(",")
    for fmt in (
        "%B %d %Y", "%B %d, %Y", "%b %d %Y", "%b %d, %Y",
        "%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y", "%d/%m/%Y",
    ):
        try:
            return datetime.strptime(raw, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return raw


def _is_skip_row(name: str) -> bool:
    """Filter out totals/headers masquerading as items."""
    skip = {
        "subtotal", "sub-total", "sub total", "tax", "hst", "gst", "pst",
        "total", "balance", "savings", "discount", "coupon", "you saved",
        "points", "loyalty", "reward", "change", "cash", "credit", "debit",
        "visa", "mastercard", "amex", "interac", "payment", "store",
        "thank you", "receipt", "item", "price", "qty", "quantity",
        "description", "amount", "deposit",
    }
    lower = name.lower().strip()
    return any(s in lower for s in skip) or not lower


def _extract_items_from_table(soup: BeautifulSoup) -> list[dict]:
    """Strategy 1: find <table> rows with a price in the last column."""
    items = []
    for table in soup.find_all("table"):
        rows = table.find_all("tr")
        for row in rows:
            cells = [c.get_text(" ", strip=True) for c in row.find_all(["td", "th"])]
            if len(cells) < 2:
                continue
            price = _parse_price(cells[-1])
            if price is None:
                continue
            name = cells[0]
            if _is_skip_row(name):
                continue
            qty = None
            unit_price = None
            if len(cells) >= 3:
                qty = _try_float(cells[1])
                unit_price = _parse_price(cells[2]) if len(cells) >= 4 else None
            items.append(_make_item(name, qty, unit_price, price))
    return items


def _extract_items_from_dl(soup: BeautifulSoup) -> list[dict]:
    """Strategy 2: <dt>name</dt><dd>price</dd> pairs."""
    items = []
    for dl in soup.find_all("dl"):
        dts = dl.find_all("dt")
        dds = dl.find_all("dd")
        for dt, dd in zip(dts, dds):
            name = dt.get_text(" ", strip=True)
            price = _parse_price(dd.get_text())
            if price and not _is_skip_row(name):
                items.append(_make_item(name, None, None, price))
    return items


def _extract_items_heuristic(soup: BeautifulSoup) -> list[dict]:
    """
    Strategy 3: walk all block elements, pair adjacent text nodes where
    one ends in a dollar amount and the other looks like a product name.
    Works for receipts rendered as a sequence of <div>/<p> rows.
    """
    items = []
    candidates = soup.find_all(["div", "p", "li", "span"])
    i = 0
    while i < len(candidates):
        text = candidates[i].get_text(" ", strip=True)
        price = _parse_price(text)
        if price:
            # Try to find the name: look backward for the nearest non-price text
            name = None
            for j in range(i - 1, max(i - 4, -1), -1):
                prev = candidates[j].get_text(" ", strip=True)
                if prev and not _parse_price(prev) and not _is_skip_row(prev):
                    name = prev
                    break
            if name:
                items.append(_make_item(name, None, None, price))
        i += 1
    return items


def _make_item(name: str, qty, unit_price, total_price: float) -> dict:
    return {
        "name": name.strip(),
        "quantity": qty,
        "unit_price": unit_price,
        "total_price": total_price,
        "category": categorize(name),
    }


def _try_float(text: str) -> float | None:
    try:
        return float(text.replace(",", "").strip())
    except (ValueError, AttributeError):
        return None


def _extract_totals(soup: BeautifulSoup) -> dict:
    """Pull subtotal, tax, and total from the receipt summary section."""
    full_text = soup.get_text(" ")
    result = {"subtotal": None, "tax": None, "total": None}

    for line in full_text.splitlines():
        lower = line.lower()
        price = _parse_price(line)
        if price is None:
            continue
        if "subtotal" in lower or "sub-total" in lower or "sub total" in lower:
            result["subtotal"] = price
        elif "hst" in lower or "gst" in lower or "pst" in lower or (
            "tax" in lower and "total" not in lower
        ):
            result["tax"] = (result["tax"] or 0) + price
        elif "total" in lower and "subtotal" not in lower and "sub-total" not in lower:
            if result["total"] is None or price > result["total"]:
                result["total"] = price

    return result


def parse_receipt(gmail_id: str, date_header: str, html: str, debug: bool = False) -> tuple[dict, list[dict]]:
    """
    Parse a Metro receipt HTML email.

    Returns (receipt_dict, items_list) ready for database.save_receipt().
    """
    if debug:
        with open(f"debug_{gmail_id}.html", "w") as f:
            f.write(html)
        print(f"  [debug] Wrote debug_{gmail_id}.html")

    soup = BeautifulSoup(html, "lxml")

    # Try to extract date from the email body; fall back to the email header date.
    full_text = soup.get_text(" ")
    date = _parse_date(full_text) or _parse_date(date_header) or date_header[:10]

    # Store name
    store = "Metro"
    for candidate in ["Metro", "metro"]:
        for tag in soup.find_all(string=re.compile(rf"\b{candidate}\b")):
            parent_text = tag.strip()
            if len(parent_text) < 60:
                store = parent_text
                break

    # Extract items using cascading strategies
    items = _extract_items_from_table(soup)
    if not items:
        items = _extract_items_from_dl(soup)
    if not items:
        items = _extract_items_heuristic(soup)

    # Deduplicate: if multiple strategies somehow ran and returned same items
    seen = set()
    unique_items = []
    for it in items:
        key = (it["name"], it["total_price"])
        if key not in seen:
            seen.add(key)
            unique_items.append(it)

    totals = _extract_totals(soup)

    receipt_id = str(uuid.uuid4())
    receipt = {
        "id": receipt_id,
        "gmail_id": gmail_id,
        "store": store,
        "date": date,
        "subtotal": totals["subtotal"],
        "tax": totals["tax"],
        "total": totals["total"],
        "raw_html": html,
    }

    for item in unique_items:
        item["receipt_id"] = receipt_id

    return receipt, unique_items

#!/usr/bin/env python3
"""Refresh separate surname-based Transfermarkt player rankings using API.SH."""
import json
import os
import re
import time
import unicodedata
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API_URL = "https://api.api.sh/transfermarkt/v1/search"
OUTPUT = Path("data/players.json")
SEARCHES = {
    "dembele": ("Dembele",),
    "silva": ("Silva",),
    "ronaldo": ("Ronaldo",),
    "mendy": ("Mendy",),
}
# Search returns 10 players per page. Keep a hard ceiling to protect the
# monthly API credit allowance, but save the results collected if reached.
MAX_PAGES_PER_QUERY = 25
MAX_CALLS_PER_REFRESH = 100
FREE_CREDIT_RESET_DATE = date(2027, 1, 13)
TIMEOUT_SECONDS = 120


def normalize(value):
    value = unicodedata.normalize("NFKD", str(value or ""))
    return "".join(c for c in value if not unicodedata.combining(c)).casefold()


def tokens(name):
    return re.findall(r"[^\W_]+", normalize(name), flags=re.UNICODE)


def category_matches(name, category):
    parts = tokens(name)
    if not parts:
        return False
    return (parts[0] == "ronaldo" or parts[-1] == "ronaldo") if category == "ronaldo" else parts[-1] == category


def parse_value(value):
    if value is None:
        return None
    if isinstance(value, dict):
        value = value.get("value")
        return int(value) if value is not None else None
    if isinstance(value, (int, float)):
        return int(value)
    raw = str(value).strip().replace(",", ".")
    match = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*(bn|b|m|k)?\b", raw, re.I)
    if not match:
        return None
    scale = {"k": 1_000, "m": 1_000_000, "b": 1_000_000_000, "bn": 1_000_000_000}
    return int(float(match.group(1)) * scale.get((match.group(2) or "").lower(), 1))


def request_page(query, page, api_key):
    params = {"q": query}
    if page is not None:
        params["page"] = page
    request = Request(
        f"{API_URL}?{urlencode(params)}",
        headers={"x-api-key": api_key, "Accept": "application/json", "User-Agent": "DembeleRankings/1.0"},
    )
    for attempt in range(3):
        try:
            with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                payload = json.loads(response.read().decode("utf-8"))
            if payload.get("success") is False:
                raise RuntimeError(f"API.SH rejected q={query!r}, page={page}: {payload.get('error')}")
            return payload
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:500]
            if exc.code in (429, 502, 503) and attempt < 2:
                time.sleep(5 * (attempt + 1))
                continue
            raise RuntimeError(f"API.SH HTTP {exc.code}, q={query!r}, page={page}: {detail}") from exc
        except (URLError, TimeoutError) as exc:
            if attempt < 2:
                time.sleep(5 * (attempt + 1))
                continue
            raise RuntimeError(f"API.SH connection failure, q={query!r}, page={page}: {exc}") from exc
    raise RuntimeError(f"API.SH request failed, q={query!r}, page={page}")


def to_record(item):
    player_id = str(item.get("player_id") or item.get("id") or "")
    name = item.get("name") or item.get("player") or ""
    club = item.get("club")
    if isinstance(club, dict):
        club = club.get("name")
    return {
        "id": player_id,
        "name": name,
        "position": item.get("position"),
        "club": club,
        "age": item.get("age"),
        "nationalities": item.get("nationalities") or [],
        "marketValue": parse_value(item.get("market_value")),
        "profileUrl": item.get("url") or (f"https://www.transfermarkt.com/-/profil/spieler/{player_id}" if player_id else None),
    }


def main():
    api_key = os.environ.get("APISH_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Missing APISH_KEY repository secret.")
    if datetime.now(timezone.utc).date() < FREE_CREDIT_RESET_DATE:
        print(f"Skipping Transfermarkt refresh: free API credits reset on {FREE_CREDIT_RESET_DATE.isoformat()}. No API calls were made.")
        return

    categories = {key: {} for key in SEARCHES}
    stats = {}
    calls = 0
    for category, queries in SEARCHES.items():
        for query in queries:
            page = None
            pages = 0
            while True:
                if calls >= MAX_CALLS_PER_REFRESH:
                    raise RuntimeError(f"Safety limit reached ({MAX_CALLS_PER_REFRESH} API calls); previous dataset preserved.")
                payload = request_page(query, page, api_key)
                calls += 1
                pages += 1
                for item in payload.get("players", []):
                    record = to_record(item)
                    if record["id"] and category_matches(record["name"], category):
                        categories[category][record["id"]] = record
                next_page = payload.get("next_page")
                if not next_page:
                    break
                if pages >= MAX_PAGES_PER_QUERY:
                    stats[category] = {"pages": pages, "truncated": True, "provider_total": payload.get("totals", {}).get("players")}
                    print(f"WARNING: capped {category} at {pages} pages; provider reports {stats[category]['provider_total']} total player hits.")
                    break
                page = next_page
            stats.setdefault(category, {"pages": pages, "truncated": False, "provider_total": payload.get("totals", {}).get("players")})

    ranked = {
        category: sorted(records.values(), key=lambda p: p["marketValue"] if p["marketValue"] is not None else -1, reverse=True)
        for category, records in categories.items()
    }
    if not any(ranked.values()):
        raise RuntimeError("API.SH returned no matching players; previous dataset preserved.")

    result = {
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "source": "https://api.sh/transfermarkt-api",
        "categories": ranked,
        "counts": {key: len(rows) for key, rows in ranked.items()},
        "collection": stats,
        "players": [player for rows in ranked.values() for player in rows],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Saved " + ", ".join(f"{key}={len(rows)}" for key, rows in ranked.items()) + f"; {calls} API calls; details={stats}")


if __name__ == "__main__":
    try:
        main()
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError, RuntimeError) as exc:
        raise SystemExit(f"Update failed; existing data was not changed: {exc}")

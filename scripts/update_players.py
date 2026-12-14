#!/usr/bin/env python3
"""Build separate surname/first-name rankings from API.SH Transfermarkt search."""
import json
import os
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API_URL = "https://api.api.sh/transfermarkt/v1/search"
OUTPUT = Path("data/players.json")
SEARCHES = {
    "dembele": ("Dembele", "Dembélé"),
    "silva": ("Silva",),
    "ronaldo": ("Ronaldo",),
    "mendy": ("Mendy",),
}
MAX_PAGES_PER_SEARCH = 40


def normalize(value):
    value = unicodedata.normalize("NFKD", str(value or ""))
    return "".join(c for c in value if not unicodedata.combining(c)).casefold()


def tokens(name):
    return re.findall(r"[^\W_]+", normalize(name), flags=re.UNICODE)


def category_matches(name, category):
    parts = tokens(name)
    if not parts:
        return False
    if category == "ronaldo":
        return parts[0] == "ronaldo" or parts[-1] == "ronaldo"
    return parts[-1] == category


def parse_value(value):
    if value is None:
        return None
    if isinstance(value, dict):
        return value.get("value")
    if isinstance(value, (int, float)):
        return int(value)
    raw = str(value).strip().replace(",", ".")
    match = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*(bn|b|m|k)?\b", raw, re.I)
    if not match:
        return None
    multiplier = {"k": 1_000, "m": 1_000_000, "b": 1_000_000_000, "bn": 1_000_000_000}
    return int(float(match.group(1)) * multiplier.get((match.group(2) or "").lower(), 1))


def request_page(query, page, api_key):
    params = {"q": query}
    if page > 1:
        params["page"] = page
    request = Request(
        f"{API_URL}?{urlencode(params)}",
        headers={"x-api-key": api_key, "Accept": "application/json"},
    )
    try:
        with urlopen(request, timeout=45) as response:
            data = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"API.SH HTTP {exc.code} for q={query!r}, page={page}: {detail}") from exc
    if data.get("success") is False:
        raise RuntimeError(f"API.SH error for q={query!r}, page={page}: {data.get('error')}")
    return data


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

    categories = {key: {} for key in SEARCHES}
    calls = 0
    for category, queries in SEARCHES.items():
        for query in queries:
            page = 1
            while page:
                if page > MAX_PAGES_PER_SEARCH:
                    raise RuntimeError(f"Stopped {query!r}: exceeded safety limit of {MAX_PAGES_PER_SEARCH} pages.")
                data = request_page(query, page, api_key)
                calls += 1
                for item in data.get("players", []):
                    record = to_record(item)
                    if record["id"] and category_matches(record["name"], category):
                        categories[category][record["id"]] = record
                page = data.get("next_page")

    ranked = {}
    for category, records in categories.items():
        ranked[category] = sorted(
            records.values(),
            key=lambda p: p["marketValue"] if p["marketValue"] is not None else -1,
            reverse=True,
        )

    total = sum(len(rows) for rows in ranked.values())
    if total == 0:
        raise RuntimeError("API.SH returned no matching players; previous dataset preserved.")

    data = {
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "source": "https://api.sh/transfermarkt-api",
        "categories": ranked,
        "counts": {key: len(rows) for key, rows in ranked.items()},
        "players": [player for rows in ranked.values() for player in rows],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Saved " + ", ".join(f"{key}={len(rows)}" for key, rows in ranked.items()) + f" players; {calls} search calls.")


if __name__ == "__main__":
    try:
        main()
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError, RuntimeError) as exc:
        raise SystemExit(f"Update failed; existing data was not changed: {exc}")

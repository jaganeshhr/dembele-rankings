#!/usr/bin/env python3
"""Fetch footballers matching the tracked name rules and refresh the static dataset."""
import json
import re
import unicodedata
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API_ROOT = "https://api.api.sh/transfermarkt/v1/search"
OUTPUT = Path("data/players.json")
# Search each spelling/name independently, then apply exact token rules below.
SEARCH_TERMS = ("Dembele", "Dembélé", "Ronaldo", "Silva", "Mendy")
USER_AGENT = "FootballNameRankings/1.0 (GitHub Actions; static community project)"


def normalized(text):
    text = unicodedata.normalize("NFKD", text or "")
    return "".join(char for char in text if not unicodedata.combining(char)).casefold()


def name_tokens(name):
    return re.findall(r"[^\W_]+", normalized(name), flags=re.UNICODE)


def matches_tracked_name(name):
    """Dembele, Silva and Mendy as surnames; Ronaldo as first or last name."""
    tokens = name_tokens(name)
    if not tokens:
        return False
    surname = tokens[-1]
    first_name = tokens[0]
    return (
        surname in {"dembele", "silva", "mendy"}
        or first_name == "ronaldo"
        or surname == "ronaldo"
    )


def parse_market_value(value):
    """Convert API.SH display values such as €15.00M or €100.0K into EUR."""
    if value is None:
        return None
    if isinstance(value, dict):
        value = value.get("value")
        return int(value) if value is not None else None
    if isinstance(value, (int, float)):
        return int(value)

    raw = str(value).strip().replace(",", ".")
    match = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*(bn|b|m|k)?\b", raw, re.IGNORECASE)
    if not match:
        return None
    try:
        amount = Decimal(match.group(1))
    except InvalidOperation:
        return None
    suffix = (match.group(2) or "").lower()
    multiplier = {"k": 1_000, "m": 1_000_000, "b": 1_000_000_000, "bn": 1_000_000_000}.get(suffix, 1)
    return int(amount * multiplier)


def request_json(search_term, page, api_key):
    query = urlencode({"q": search_term, "page": page})
    request = Request(
        f"{API_ROOT}?{query}",
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
            "x-api-key": api_key,
        },
    )
    with urlopen(request, timeout=60) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if payload.get("success") is False:
        raise RuntimeError(payload.get("error", "API.SH returned an unsuccessful response"))
    return payload


def main():
    import os

    api_key = os.environ.get("APISH_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Missing APISH_KEY. Add it as a GitHub Actions repository secret.")

    all_results = {}
    request_count = 0
    for search_term in SEARCH_TERMS:
        page = 1
        while page:
            payload = request_json(search_term, page, api_key)
            request_count += 1
            for item in payload.get("players", []):
                name = item.get("name") or item.get("player") or ""
                player_id = str(item.get("player_id") or item.get("id") or "")
                if not player_id or not matches_tracked_name(name):
                    continue
                club = item.get("club") or {}
                all_results[player_id] = {
                    "id": player_id,
                    "name": name,
                    "position": item.get("position"),
                    "club": club.get("name") if isinstance(club, dict) else club,
                    "age": item.get("age"),
                    "nationalities": item.get("nationalities") or [],
                    "marketValue": parse_market_value(item.get("market_value")),
                    "profileUrl": item.get("url") or f"https://www.transfermarkt.com/-/profil/spieler/{player_id}",
                }
            page = payload.get("next_page")

    players = list(all_results.values())
    players.sort(key=lambda player: player["marketValue"] if player["marketValue"] is not None else -1, reverse=True)
    if not players:
        raise RuntimeError("The provider returned zero players matching the tracked name rules; keeping the previous dataset.")

    data = {
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "source": "https://api.sh/transfermarkt-api",
        "matchingRules": {
            "surname": ["Dembele", "Silva", "Mendy"],
            "firstOrLastName": ["Ronaldo"],
        },
        "players": players,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {len(players)} matching players from {request_count} API search requests to {OUTPUT}")


if __name__ == "__main__":
    try:
        main()
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError, RuntimeError) as exc:
        raise SystemExit(f"Update failed; existing data was not changed: {exc}")

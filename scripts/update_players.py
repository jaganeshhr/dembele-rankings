#!/usr/bin/env python3
"""Fetch Dembele surname matches and refresh the static JSON dataset."""
import json
import re
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

API_ROOT = "https://transfermarkt-api.fly.dev"
OUTPUT = Path("data/players.json")
SEARCH_TERM = "Dembele"
REQUEST_DELAY_SECONDS = 2.0  # Public demo API documents a 2 requests / 3 seconds limit.
USER_AGENT = "DembeleRankings/1.0 (GitHub Actions; static community project)"


def normalized(text):
    text = unicodedata.normalize("NFKD", text or "")
    return "".join(char for char in text if not unicodedata.combining(char)).casefold()


def request_json(url):
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def is_dembele_surname(name):
    # Accept both Dembele and Dembélé, but only when it is the final name token.
    tokens = re.findall(r"[^\W_]+", normalized(name), flags=re.UNICODE)
    return bool(tokens) and tokens[-1] == "dembele"


def main():
    all_results = {}
    page = 1
    last_page = 1
    while page <= last_page:
        url = f"{API_ROOT}/players/search/{quote(SEARCH_TERM)}?page_number={page}"
        payload = request_json(url)
        results = payload.get("results", [])
        for item in results:
            name = item.get("name") or ""
            player_id = str(item.get("id") or "")
            if player_id and is_dembele_surname(name):
                club = item.get("club") or {}
                all_results[player_id] = {
                    "id": player_id,
                    "name": name,
                    "position": item.get("position"),
                    "club": club.get("name") if isinstance(club, dict) else club,
                    "age": item.get("age"),
                    "nationalities": item.get("nationalities") or [],
                    "marketValue": item.get("marketValue", item.get("market_value")),
                    "profileUrl": f"https://www.transfermarkt.com/-/profil/spieler/{player_id}",
                }
        last_page = int(payload.get("lastPageNumber", payload.get("last_page_number", page)) or page)
        page += 1
        if page <= last_page:
            time.sleep(REQUEST_DELAY_SECONDS)

    players = list(all_results.values())
    players.sort(key=lambda player: player["marketValue"] if player["marketValue"] is not None else -1, reverse=True)
    if not players:
        raise RuntimeError("The provider returned zero exact Dembele surname matches; keeping the previous dataset.")

    data = {
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "source": API_ROOT,
        "players": players,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {len(players)} Dembele surname matches to {OUTPUT}")


if __name__ == "__main__":
    try:
        main()
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError, RuntimeError) as exc:
        raise SystemExit(f"Update failed; existing data was not changed: {exc}")

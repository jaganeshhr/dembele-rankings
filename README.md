# Football Name Rankings

A static, GitHub Pages-friendly leaderboard of footballers matching these name rules, ranked by their latest Transfermarkt market valuation:

- **Dembele/Dembélé, Silva, Mendy:** surname matches.
- **Ronaldo:** first-name or surname matches.

Matching is accent-insensitive, and duplicate players returned by multiple searches are merged by player ID.

## How it works

- The site is plain HTML, CSS and JavaScript. No build step or server is needed.
- A scheduled GitHub Actions workflow searches API.SH's Transfermarkt data endpoint, follows all result pages, filters for an exact surname match (accent-insensitive), and writes `data/players.json`.
- GitHub Pages serves the site. Visitors never call the data provider directly, and the API key is never exposed in browser code.
- The workflow runs daily at 06:20 UTC and can also be started manually.

## Data provider and usage

This project uses [API.SH's Transfermarkt API](https://api.sh/transfermarkt-api), which requires an API key. API.SH currently advertises 1,000 free credits per month; its search endpoint costs 1 credit per request. The number of pages (and therefore calls) depends on the number of matching search results.

Transfermarkt does not offer an official public developer API. API.SH is a third-party provider of public Transfermarkt data; it is not affiliated with or endorsed by Transfermarkt. Review [API.SH's terms](https://api.sh/terms) and [Transfermarkt's terms](https://www.transfermarkt.com/information/agb) before use. The availability of data and the provider's terms may change.

## Setup

1. Create an API.SH account at [api.sh](https://api.sh/transfermarkt-api) and generate an API key.
2. In this repository, open **Settings → Secrets and variables → Actions → New repository secret**. Name it `APISH_KEY` and paste the key as its value.
3. Open **Settings → Pages** and choose **GitHub Actions** as the build/deployment source.
4. Open **Actions** and enable workflows if GitHub asks.
5. Run **Update football name rankings** manually once from the Actions tab. The workflow updates the JSON dataset and deploys the site.

The GitHub Pages URL will be:

`https://jaganeshhr.github.io/dembele-rankings/`

**Repository visibility:** this repository is currently private. GitHub Pages availability for a private repository depends on the GitHub plan. If Pages is unavailable on the current plan, either make the repository public or use a plan that supports Pages for private repositories.

## Local preview

Open `index.html` directly, or run a local static server:

```bash
python -m http.server 8000
```

Then visit `http://localhost:8000`.

## Data shape

`data/players.json` contains `updatedAt`, `source`, and a `players` array. Each player includes name, position, age, club, nationalities, market value in EUR, and a Transfermarkt profile URL.

## Limitations

- “All players” means all exact surname matches returned by API.SH's name-search results. Search indexes can miss players, so global completeness cannot be guaranteed.
- Market values are estimates, not transfer fees or salaries. The ranking sorts players with no published value after players with a numeric value.
- Values change when Transfermarkt revises them and when the scheduled workflow next runs.
- A failed update does not overwrite the last successful dataset.

# Dembele Rankings

A static, GitHub Pages-friendly leaderboard of footballers whose **surname is Dembele/Dembélé**, ranked by Transfermarkt market value.

## How it works

- The site is plain HTML, CSS and JavaScript. No build step or server is needed.
- A scheduled GitHub Actions workflow searches the Transfermarkt data API once a week, follows all result pages, filters for an exact surname match (accent-insensitive), and writes `data/players.json`.
- GitHub Pages serves the site; visitors never call the data provider directly.
- Values are displayed in EUR. Transfermarkt valuations are estimates, not transfer fees or salaries.

## Data source

This project currently uses the community-maintained [transfermarkt-api](https://github.com/felipeall/transfermarkt-api) public demo at `https://transfermarkt-api.fly.dev`. It is **not an official Transfermarkt API**; the upstream project says its demo is rate-limited and intended for testing, and that its underlying Transfermarkt JSON interface can change or be blocked. The workflow is deliberately conservative and can be switched to another provider later.

Please review [Transfermarkt's terms](https://www.transfermarkt.com/information/agb) and the API project's terms before public/commercial use. The API wrapper's code license does not grant rights to Transfermarkt data.

## Setup

1. In the repository, open **Settings → Pages** and choose **GitHub Actions** as the build/deployment source.
2. Open **Actions** and enable workflows if GitHub asks.
3. Run **Update Dembele rankings** manually once from the Actions tab. The workflow also runs every Monday at 06:20 UTC.
4. The static site is deployed automatically after the data update. GitHub Pages URL: `https://jaganeshhr.github.io/dembele-rankings/`.

If the repository remains private, availability of GitHub Pages depends on the account/organization plan. A public Pages site requires a public repository on plans that do not include private-repository Pages.

## Local preview

Open `index.html` directly, or run a local static server:

```bash
python -m http.server 8000
```

Then visit `http://localhost:8000`.

## Data shape

`data/players.json` contains `updatedAt`, `source`, and a `players` array. Each player includes name, position, age, club, nationalities, market value in EUR, and a Transfermarkt profile URL.

## Limitations

- “All players” means all exact surname matches returned by the provider's name search; no third-party search index can guarantee complete global coverage.
- The public demo API may be unavailable, rate-limited, or changed upstream. A failed update does not overwrite the last successful data file.
- Values update when Transfermarkt changes them and when the scheduled workflow next runs.

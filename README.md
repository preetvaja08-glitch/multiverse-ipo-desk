# Multiverse IPO Desk

A live tracker of the 50 largest mainboard IPOs on NSE and BSE since January 2025, from **The Market Multiverse**.

- **Site:** a single static page (`index.html`) with D3 charts. No build step.
- **Data:** everything lives in `data/`.
  - `ipos.json`: one record per IPO, with a source link on every field group and a `flags` list for anything left blank.
  - `prices.json`: daily-refreshed prices, Nifty and returns.
  - `pipeline.json`: upcoming issues and SEBI filings.
  - `ipo-desk.csv`: the downloadable table.
- **Daily refresh:** `.github/workflows/refresh-prices.yml` runs `scripts/refresh_prices.py` at 07:30 IST, Tuesday to Saturday (picking up the previous trading day's close). It commits new prices only if every number checks out. Otherwise it fails and leaves yesterday's data in place.
- **Adding an IPO:** append one record to `data/ipos.json` (copy an existing one), then run the refresh once.

See `docs/METHODOLOGY.md` for sources and definitions, and `docs/DEPLOY.md` to put it online.

## Run it locally

```bash
python3 -m http.server 8765
```

Then open http://localhost:8765. The page needs a web server, because opening the file directly blocks the data fetches.

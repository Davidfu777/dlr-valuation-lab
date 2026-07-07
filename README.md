# DLR Valuation Lab

Interactive valuation dashboard for Digital Realty Trust (`DLR`) covering NAV/SOTP, AFFO DCF, take-private LBO analysis, scenario sensitivities, and Monte Carlo downside simulation.

## What It Does

- Pulls DLR metadata and standardized XBRL facts from SEC EDGAR APIs.
- Uses curated source-backed DLR REIT metrics from the company’s FY2025 results release.
- Refreshes Treasury rates from the public Treasury XML feed.
- Refreshes market quote data through FMP when `FMP_API_KEY` is available.
- Falls back to `data/manual/market_quote.csv` when no market-data key is configured.
- Builds static JSON files consumed by the React dashboard.

## Data Discipline

Every material number is one of:

- reported by SEC or DLR investor relations;
- calculated from sourced inputs;
- explicitly labeled as a model assumption;
- a manual market quote fallback with a source warning.

The dashboard is educational analysis only and is not investment advice.

## Local Development

```bash
npm install
pip install -r requirements.txt
npm run data:build
npm run dev
```

Useful checks:

```bash
npm test
npm run lint
npm run build
```

## Data Outputs

- `public/data/latest.json`: full static dashboard dataset.
- `public/data/sources.json`: source ledger.
- `public/data/snapshots/dlr-valuation-YYYYMMDD.json`: latest dated snapshot.

## Deployment

`.github/workflows/pages.yml` runs weekly and on demand:

1. Install Node and Python dependencies.
2. Rebuild the valuation dataset.
3. Run Python and TypeScript tests.
4. Build the Vite static site.
5. Deploy to GitHub Pages.

Configure `FMP_API_KEY` as a GitHub Secret for automated market quote refresh. Without it, the build uses the manual quote fallback and surfaces a stale-data warning.

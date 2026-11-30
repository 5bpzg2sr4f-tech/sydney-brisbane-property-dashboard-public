# Sydney vs Brisbane Property Market Dashboard

Responsive, dependency-free dashboard. The dashboard reads its displayed figures from `data/market-data.json` when the page loads; figures are no longer hard-coded into the HTML.

## Repository structure
- `index.html` — dashboard interface, display logic and CSV export.
- `data/market-data.json` — structured dataset used by the dashboard.

## GitHub Pages
Keep `index.html` in the repository root and upload the `data` folder alongside it. In Settings → Pages, select branch `main` and folder `/(root)`.

## Updating figures
Edit `data/market-data.json` and commit the change. The dashboard fetches the JSON file on page load. Keep the existing field names and JSON structure intact.

## Data limitations
The dataset preserves the figures supplied in the original brief. The original project marked headline Cotality HVI values, Domain Sydney rent figures and the RBA cash rate as verified. Auction, Logan/suburb, forecast, SQM and some other measures remain pending exact-source reconciliation. Source status is not an independent audit. This dashboard is a research aid, not investment advice.

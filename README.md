# Sydney vs Brisbane Property Market Dashboard

Responsive, dependency-free HTML dashboard prototype.

## Run locally
Open `index.html` in a modern browser. The prototype is static and uses no build step or external JavaScript libraries.

## Deploy with GitHub Pages
1. Create a new GitHub repository.
2. Upload `index.html` and the `data/` folder.
3. In repository Settings → Pages, select the deployment branch and `/ (root)`.
4. Save and wait for GitHub Pages to publish the site.

## Data handling
- The dashboard is initially populated from the user's supplied figures.
- Headline Cotality HVI values, Domain Sydney rent figures, and the RBA cash rate have been cross-checked against the linked sources.
- Auction results, some Logan/suburb figures, forecasts, SQM figures and historical/stratified metrics remain pending exact-source reconciliation.
- Do not interpret the dashboard as investment advice.
- `data/market-data.json` is the structured source dataset for future updates.

## Next development steps
- Add monthly history datasets and interactive date-range controls.
- Add exact source-page references and publication timestamps for every metric.
- Add suburb-level historical series for Bethania and Edens Landing.
- Add automated data validation and an audit report.
- Add a ChatGPT app/connector integration if the user wants live data and in-chat actions.

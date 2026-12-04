# SAGS / UB — Grocery budget planner

**Project question:** With a fixed amount of money, what can a shopper buy, and which observed Ulaanbaatar location has the lowest total for the same basket?

SAGS / UB is an interactive Streamlit app for building a grocery list, setting quantities, comparing basket totals across supermarkets and markets, and exploring recent price patterns. It uses the 2026 price-history dataset included under `data/`.

## What the app does

- Lets a user enter a budget, choose products and quantities, and compare complete basket totals across locations.
- Separates complete comparisons from locations with missing product prices.
- Shows single-unit products that fit the entered budget.
- Plots dated price histories and compares price spreads across the observed locations.
- Offers a CSV download of the shopper's planned basket.
- Describes a potential future Toki/Ubeats delivery handoff. The prototype does not connect to those services or place orders.

## Dataset

`data/store_price_history_recent.csv` contains **4,224 observations**, with 32 tracked source product labels across 13 named Ulaanbaatar locations. The 12 observed weeks run from 2026-08-03 through 2026-10-26; the source history omits 2026-09-07. Product coverage is limited to the listed common groceries, not each supermarket's full inventory.

The records are weekly store observations attributed by [Хэд вэ?](https://hedve.mn/category/groceries) to Ulaanbaatar's Statistics Department (НСГ). The latest observation in this dataset is 2026-10-26. It is not a live price feed, does not report current inventory, and does not guarantee a chain-wide price. The app keeps exact branded labels distinct and excludes missing prices from complete-basket comparisons.

Sources: [Grocery category and observation points](https://hedve.mn/category/groceries), [Nomin observed prices](https://hedve.mn/outlet/nomin), [Orgil observed prices](https://hedve.mn/outlet/orgil), [E Mart observed prices](https://hedve.mn/outlet/e-mart).

## Run locally

From the repository root:

```bash
pip install -r requirements.txt
streamlit run grocery_budget_app/app.py
```

Or install the project dependencies from this folder:

```bash
pip install -r grocery_budget_app/requirements.txt
streamlit run grocery_budget_app/app.py
```

## Deploy on Streamlit Community Cloud

Create a Community Cloud app from this repository, choose the `main` branch, set the app file to `grocery_budget_app/app.py`, and use the root `requirements.txt` (or `grocery_budget_app/requirements.txt`). The data file is bundled with the app.

The school submission clone link is the GitHub repository URL; the public URL is the Streamlit Community Cloud URL created by deployment.

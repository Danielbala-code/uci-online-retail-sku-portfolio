# SKU Portfolio Decision System

**A concise brand & marketplace operations case using real, public transaction data.**

This project answers one operational question:

> Which stocked-goods SKUs should a brand-operations manager scale, fix, or investigate when sales, returns, and recent momentum disagree?

It is deliberately a decision system, not a generic dashboard. The work uses the UCI Online Retail dataset (541,909 transaction records, 1 December 2010 to 9 December 2011) and turns its SKU-level evidence into a prioritised operating queue.

![Top SKU action map](assets/top_sku_action_map.svg)

![Cross-sell evidence](assets/cross_sell_evidence.svg)

## The business idea

Marketplace operations is often a trade-off problem:

| Signal | What it might mean | Wrong reaction to avoid |
| --- | --- | --- |
| High sales + high returns | A valuable SKU may have a listing, quality, fulfilment, or expectation problem | Turning off a strong seller before diagnosing returns |
| High sales + recent growth | Demand is strengthening | Scaling without checking stock, margin, or seasonality |
| High sales + recent decline | Demand, availability, price, or seasonality may have changed | Assuming the product is permanently weak |
| Co-purchase lift | A merchandising or bundle hypothesis | Treating correlation as incremental revenue |

The output is an operating triage: **Scale / protect**, **Fix returns**, **Investigate decline**, or **Monitor**. It makes the logic inspectable and keeps business judgement in the loop.

## Data and method

**Data source:** Chen, D. (2015). *Online Retail* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5BW33. Licensed CC BY 4.0. The original dataset is not committed here; see [Data access](#data-access).

**Unit of analysis:** stocked-goods SKU.

**Cleaning rules:**

- Keep standard five-digit SKU codes with an optional letter suffix.
- Treat positive quantity and positive price as sales.
- Treat negative quantity goods rows as returns.
- Exclude postage, manual adjustments, discounts, and ledger/service rows.

**Measures:** net revenue, return-unit rate, and two comparable 12-week revenue windows. The final dataset day is 9 December 2011; the two windows end on that date.

**Decision rules:** thresholds are calculated from the data rather than chosen by hand.

- **Fix returns:** top-quartile net revenue and return rate at or above the SKU 75th percentile.
- **Scale / protect:** top-quartile net revenue and latest 12-week revenue at least as high as the preceding 12 weeks.
- **Investigate decline:** top-quartile net revenue and latest 12-week revenue below the preceding 12 weeks.
- **Monitor:** every other SKU.

## Findings worth discussing

- **85099B — JUMBO BAG RED RETROSPOT**: £92.4k net revenue, 2.30% return-unit rate, and **+38.6%** recent 12-week revenue growth. The calculation is `(£30,112.76 / £21,732.33) − 1`. The evidence supports a scale/protect queue placement—not a claim that the rise is causal or permanent.
- **22423 — REGENCY CAKESTAND 3 TIER**: the largest SKU by net revenue (£164.8k) but a 6.56% return-unit rate. It belongs in a returns-diagnosis queue, not an automatic growth campaign.
- **47566 — PARTY BUNTING**: £98.3k net revenue but −61.9% in the latest 12-week window. This triggers an investigation into seasonality, listing health, price, availability, or data timing before taking action.
- For the Red Retrospot bag, the strongest *usable* co-purchase candidates have both a reasonable invoice count and elevated lift. For example, PINK BUTTERFLY HANDBAG W BOBBLES appeared with it in 71 invoices (3.4% attach rate; 6.86× lift). That is a test hypothesis, not evidence that a bundle would create incremental demand.

## The debate: what this does—and does not—prove

This is the most important section of the case. Strong analysis avoids converting a useful signal into a confident story.

**Supported by this dataset**

- SKU revenue and return ranking.
- Transparent recent-versus-prior sales momentum.
- Invoice-level co-purchase association.
- Naming proximity for related-product exploration.

**Not supported without further data**

- Profitability, contribution margin, TACoS, conversion, or reorder quantities (no COGS, fees, advertising, traffic, or stock data).
- Causal impact of an offer, listing change, or bundle.
- Raw-material or DIY substitutions: this needs a product taxonomy plus bill-of-materials/supplier data.
- A live recommendation for Excelsior: UCI is a public practice dataset, not Excelsior's business data.

**What I would ask for next in a real brand role**

1. SKU margin, marketplace fees, advertising cost, and stock-on-hand / lead time.
2. Return reasons, customer reviews, listing-change history, and image/content QA.
3. A controlled merchandising test for any proposed bundle, measured on incremental gross profit—not co-purchase alone.
4. A product taxonomy and BOM/supplier table before making any DIY or raw-material recommendation.

## Repository contents

- `deliverables/UCI_Online_Retail_SKU_Portfolio_Case.xlsx` — the review-ready Excel dashboard and 3,788-SKU decision table.
- `analysis/prepare_retail_data.py` — reproducible cleaning, KPI, momentum, and decision-rule workflow.
- `analysis/analyze_product_adjacency.py` — invoice-level co-purchase and naming-proximity exploration.
- `analysis/create_charts.mjs` — reproducible, dependency-free SVG charts used above.
- `analysis/retail_metrics.json` and `analysis/product_adjacency.json` — small derived outputs committed for transparency.
- `assets/` — chart images and workbook sheet previews.

## Data access

1. Download `Online Retail.xlsx` from the [official UCI dataset page](https://archive.ics.uci.edu/dataset/352/online%2Bretail).
2. Place it at `data/uci_online_retail/Online Retail.xlsx`.
3. Install Python dependencies: `python -m pip install pandas numpy openpyxl`.
4. Run, from repository root:

```powershell
python analysis/prepare_retail_data.py
python analysis/analyze_product_adjacency.py
node analysis/create_charts.mjs
```

The Excel deliverable is included for review. The raw data is intentionally excluded to respect the source distribution and keep the repository compact.

## Portfolio use

This is a portfolio case, not a claim of work performed for Excelsior. The transferable operations approach is: define the decision, use verifiable data, make thresholds explicit, identify uncertainty, and set up the next test.

## Code licence

The analysis code and project documentation are available under the MIT License. The source dataset remains subject to its own CC BY 4.0 licence and required attribution.

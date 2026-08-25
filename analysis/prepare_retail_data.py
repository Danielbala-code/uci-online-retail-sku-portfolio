import json
from pathlib import Path

import numpy as np
import pandas as pd


root = Path.cwd()
input_file = root / "data" / "uci_online_retail" / "Online Retail.xlsx"
output_json = root / "data" / "retail_metrics.json"
output_csv = root / "data" / "retail_sku_metrics.csv"
output_sku_json = root / "data" / "retail_sku_metrics.json"

df = pd.read_excel(input_file, dtype={"InvoiceNo": "string", "StockCode": "string"})
raw_rows = len(df)
df.columns = [str(c).strip() for c in df.columns]
df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
df["StockCode"] = df["StockCode"].str.strip()
df["Description"] = df["Description"].astype("string").str.strip()

# Restrict SKU analysis to stocked goods: standard five-digit product codes with an optional letter suffix.
# This excludes postage, manual adjustments, discounts, and other service/ledger rows.
is_stocked_good = df["StockCode"].str.fullmatch(r"\d{5}[A-Z]?", na=False)
has_valid_product = is_stocked_good & df["Description"].notna() & df["InvoiceDate"].notna()
sales = df.loc[has_valid_product & (df["Quantity"] > 0) & (df["UnitPrice"] > 0)].copy()
returns = df.loc[has_valid_product & (df["Quantity"] < 0) & (df["UnitPrice"] >= 0)].copy()
sales["Revenue"] = sales["Quantity"] * sales["UnitPrice"]
returns["ReturnUnits"] = -returns["Quantity"]
returns["RefundValue"] = returns["ReturnUnits"] * returns["UnitPrice"]

latest_date = sales["InvoiceDate"].max().normalize()
recent_start = latest_date - pd.Timedelta(weeks=12)
prior_start = latest_date - pd.Timedelta(weeks=24)

summary = sales.groupby("StockCode", as_index=False).agg(
    gross_units=("Quantity", "sum"),
    gross_revenue=("Revenue", "sum"),
    active_weeks=("InvoiceDate", lambda x: x.dt.to_period("W").nunique()),
    customers=("CustomerID", "nunique"),
    transactions=("InvoiceNo", "nunique"),
)
returns_summary = returns.groupby("StockCode", as_index=False).agg(
    return_units=("ReturnUnits", "sum"),
    refund_value=("RefundValue", "sum"),
)
recent = sales.loc[sales["InvoiceDate"] > recent_start].groupby("StockCode", as_index=False)["Revenue"].sum().rename(columns={"Revenue": "revenue_last_12w"})
prior = sales.loc[(sales["InvoiceDate"] > prior_start) & (sales["InvoiceDate"] <= recent_start)].groupby("StockCode", as_index=False)["Revenue"].sum().rename(columns={"Revenue": "revenue_prior_12w"})

description_revenue = sales.groupby(["StockCode", "Description"], as_index=False)["Revenue"].sum()
description_primary = description_revenue.sort_values(["StockCode", "Revenue"], ascending=[True, False]).drop_duplicates("StockCode").drop(columns="Revenue")

sku = summary.merge(returns_summary, on="StockCode", how="left").merge(recent, on="StockCode", how="left").merge(prior, on="StockCode", how="left").merge(description_primary, on="StockCode", how="left")
sku = sku.fillna({"return_units": 0, "refund_value": 0, "revenue_last_12w": 0, "revenue_prior_12w": 0})
sku["net_units"] = sku["gross_units"] - sku["return_units"]
sku["net_revenue"] = sku["gross_revenue"] - sku["refund_value"]
sku["return_rate_units"] = np.where(sku["gross_units"] > 0, sku["return_units"] / sku["gross_units"], np.nan)
sku["avg_realized_price"] = np.where(sku["gross_units"] > 0, sku["gross_revenue"] / sku["gross_units"], np.nan)
sku["revenue_growth_12w"] = np.where(sku["revenue_prior_12w"] > 0, sku["revenue_last_12w"] / sku["revenue_prior_12w"] - 1, np.nan)

revenue_q75 = float(sku["net_revenue"].quantile(0.75))
return_q75 = float(sku["return_rate_units"].quantile(0.75))

def action(row):
    if row["net_revenue"] >= revenue_q75 and row["return_rate_units"] >= return_q75:
        return "Fix returns"
    if row["net_revenue"] >= revenue_q75 and row["revenue_last_12w"] >= row["revenue_prior_12w"]:
        return "Scale / protect"
    if row["net_revenue"] >= revenue_q75 and row["revenue_last_12w"] < row["revenue_prior_12w"]:
        return "Investigate decline"
    return "Monitor"

sku["recommended_action"] = sku.apply(action, axis=1)
sku["rank_by_net_revenue"] = sku["net_revenue"].rank(method="dense", ascending=False).astype(int)
sku = sku.sort_values(["net_revenue", "StockCode"], ascending=[False, True]).reset_index(drop=True)

export_cols = [
    "rank_by_net_revenue", "StockCode", "Description", "gross_units", "return_units", "net_units",
    "gross_revenue", "refund_value", "net_revenue", "return_rate_units", "avg_realized_price",
    "revenue_prior_12w", "revenue_last_12w", "revenue_growth_12w", "active_weeks", "customers",
    "transactions", "recommended_action"
]
sku = sku[export_cols]
sku.to_csv(output_csv, index=False)
output_sku_json.write_text(json.dumps(sku.replace({np.nan: None}).to_dict(orient="records"), indent=2, default=str), encoding="utf-8")

action_counts = sku.groupby("recommended_action").agg(skus=("StockCode", "count"), net_revenue=("net_revenue", "sum")).reset_index()
metrics = {
    "source": {
        "name": "Online Retail",
        "publisher": "UCI Machine Learning Repository",
        "citation": "Chen, D. (2015). Online Retail [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5BW33",
        "url": "https://archive.ics.uci.edu/dataset/352/online%2Bretail",
        "license": "CC BY 4.0",
    },
    "cleaning_rules": [
        "Use stocked-goods SKUs only: five digits with optional letter suffix.",
        "Sales are positive-quantity, positive-price transactions.",
        "Returns are negative-quantity transactions for stocked-goods SKUs.",
        "Postage, manual adjustments, discounts, and ledger/service rows are excluded from SKU analysis.",
    ],
    "coverage": {
        "raw_rows": int(raw_rows),
        "sales_rows": int(len(sales)),
        "return_rows": int(len(returns)),
        "sku_count": int(len(sku)),
        "first_date": str(sales["InvoiceDate"].min().date()),
        "last_date": str(latest_date.date()),
        "recent_start": str(recent_start.date()),
        "prior_start": str(prior_start.date()),
    },
    "portfolio": {
        "gross_revenue": float(sku["gross_revenue"].sum()),
        "refund_value": float(sku["refund_value"].sum()),
        "net_revenue": float(sku["net_revenue"].sum()),
        "gross_units": int(sku["gross_units"].sum()),
        "return_units": int(sku["return_units"].sum()),
        "return_rate_units": float(sku["return_units"].sum() / sku["gross_units"].sum()),
        "revenue_q75": revenue_q75,
        "return_rate_q75": return_q75,
    },
    "decision_rules": {
        "top_revenue_cutoff": revenue_q75,
        "return_risk_cutoff": return_q75,
        "scale_protect": "Top-quartile net revenue and last-12-week revenue is at least prior-12-week revenue.",
        "fix_returns": "Top-quartile net revenue and return rate is at or above the SKU 75th percentile.",
        "investigate_decline": "Top-quartile net revenue and last-12-week revenue is below prior-12-week revenue.",
    },
    "action_summary": action_counts.to_dict(orient="records"),
    "top_skus": sku.head(25).replace({np.nan: None}).to_dict(orient="records"),
}
output_json.write_text(json.dumps(metrics, indent=2, default=str), encoding="utf-8")

print(json.dumps({"coverage": metrics["coverage"], "portfolio": metrics["portfolio"], "top_5": metrics["top_skus"][:5]}, indent=2, default=str))

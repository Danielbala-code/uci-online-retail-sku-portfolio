import json
from pathlib import Path

import pandas as pd


root = Path.cwd()
target_sku = "85099B"
raw_file = root / "data" / "uci_online_retail" / "Online Retail.xlsx"
metrics_file = root / "data" / "retail_sku_metrics.json"
output_file = root / "data" / "product_adjacency.json"

df = pd.read_excel(raw_file, dtype={"InvoiceNo": "string", "StockCode": "string"})
df["StockCode"] = df["StockCode"].str.strip()
df["Description"] = df["Description"].astype("string").str.strip()
product_code = df["StockCode"].str.fullmatch(r"\d{5}[A-Z]?", na=False)
sales = df.loc[product_code & (df["Quantity"] > 0) & (df["UnitPrice"] > 0)].copy()
sales["Revenue"] = sales["Quantity"] * sales["UnitPrice"]

invoice_products = sales[["InvoiceNo", "StockCode", "Description", "Revenue"]].drop_duplicates(["InvoiceNo", "StockCode"])
total_invoices = sales["InvoiceNo"].nunique()
target_invoices = invoice_products.loc[invoice_products["StockCode"] == target_sku, "InvoiceNo"].unique()
target_invoice_count = len(target_invoices)

co = invoice_products.loc[invoice_products["InvoiceNo"].isin(target_invoices) & (invoice_products["StockCode"] != target_sku)]
co_counts = co.groupby("StockCode", as_index=False).agg(
    co_purchase_invoices=("InvoiceNo", "nunique"),
    revenue_when_bundled=("Revenue", "sum"),
)
global_counts = invoice_products.groupby("StockCode", as_index=False).agg(
    all_invoices=("InvoiceNo", "nunique"),
    description=("Description", "first"),
)
co = co_counts.merge(global_counts, on="StockCode", how="left")
co["attach_rate"] = co["co_purchase_invoices"] / target_invoice_count
co["portfolio_penetration"] = co["all_invoices"] / total_invoices
co["lift"] = co["attach_rate"] / co["portfolio_penetration"]
co = co.loc[co["co_purchase_invoices"] >= 10].sort_values(["lift", "co_purchase_invoices"], ascending=[False, False])

metrics = pd.DataFrame(json.loads(metrics_file.read_text(encoding="utf-8")))
family = metrics.loc[metrics["Description"].str.contains("JUMBO BAG|RETROSPOT", case=False, na=False)].copy()
family = family.sort_values("net_revenue", ascending=False).head(20)

result = {
    "target_sku": target_sku,
    "target_description": metrics.loc[metrics["StockCode"] == target_sku, "Description"].iloc[0],
    "total_product_invoices": int(total_invoices),
    "target_invoice_count": int(target_invoice_count),
    "trend_definition": "Latest-12-week revenue divided by prior-12-week revenue minus 1; periods end at the final dataset date (2011-12-09).",
    "top_cross_sell_candidates": co.head(15).to_dict(orient="records"),
    "family_or_variant_candidates": family.to_dict(orient="records"),
    "limits": [
        "Co-purchase is association, not proof that a bundle or recommendation causes incremental revenue.",
        "The dataset contains no product margin, inventory, ad, product taxonomy, supplier, or bill-of-materials data.",
        "Text family matching identifies naming proximity, not true substitutability or raw-material relationship.",
    ],
}
output_file.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
print(json.dumps({k: result[k] for k in ["target_sku", "target_description", "total_product_invoices", "target_invoice_count", "top_cross_sell_candidates", "family_or_variant_candidates"]}, indent=2, default=str))

"""
Pipeline orchestrator -- The "dynamic" system
"""

import argparse
import json
from pathlib import Path

from . import config
from .clean import clean_data
from .dedup import detect_near_duplicates
from .insights import (
    customer_value_ranking, customer_concentration_summary,
    industry_profitability, product_type_profitability,
    customer_reorder_and_churn, churn_risk_summary,
    monthly_trend, seasonality_by_month,
)
from .visuals import (
    customer_value_pareto_chart, industry_quadrant_chart,
    product_type_margin_chart, churn_risk_scatter_chart,
    monthly_trend_chart, seasonality_chart,
)


def run(data_path, output_dir):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"Loading and cleaning: {data_path}")
    data = clean_data(data_path)
    print(f"  {len(data):,} job records, {data['CustomerID'].nunique()} customers, "
          f"date range {data['SalesIn'].min().date()} to {data['SalesIn'].max().date()}")

    near_dupes = detect_near_duplicates(data["Product Type"])
    if len(near_dupes):
        near_dupes.to_csv(output_dir / "product_type_review_candidates.csv", index=False)
        print(f"  NOTE: {len(near_dupes)} possible Product Type duplicate pair(s) "
              f"flagged for review -> product_type_review_candidates.csv")

    # Customer value ranking 
    full_customer_ranking = customer_value_ranking(data, top_n=None)
    full_customer_ranking.to_csv(output_dir / "customer_value_ranking.csv", index=False)
    concentration = customer_concentration_summary(full_customer_ranking)
    customer_value_pareto_chart(full_customer_ranking, top_n=15, save_path=output_dir / "chart_customer_value_pareto.png")

    # Industry / Product Type profitability 
    industry = industry_profitability(data)
    industry.to_csv(output_dir / "industry_profitability.csv", index=False)
    industry_quadrant_chart(industry, save_path=output_dir / "chart_industry_quadrant.png")

    product_type = product_type_profitability(data)
    product_type.to_csv(output_dir / "product_type_profitability.csv", index=False)
    product_type_margin_chart(product_type, save_path=output_dir / "chart_product_type_margin.png")

    # Reorder / churn 
    reorder = customer_reorder_and_churn(data)
    reorder.to_csv(output_dir / "reorder_churn.csv", index=False)
    churn_summary = churn_risk_summary(reorder)
    churn_risk_scatter_chart(reorder, save_path=output_dir / "chart_churn_risk_scatter.png")

    # Monthly trend / seasonality 
    monthly = monthly_trend(data)
    monthly.to_csv(output_dir / "monthly_trend.csv", index=False)
    monthly_trend_chart(monthly, save_path=output_dir / "chart_monthly_trend.png")

    season = seasonality_by_month(monthly)
    season.to_csv(output_dir / "seasonality.csv", index=False)
    seasonality_chart(season, save_path=output_dir / "chart_seasonality.png")

    # Headline summary 
    summary = {
        "data_path": str(data_path),
        "as_of_date": churn_summary["as_of_date"],
        "total_job_records": len(data),
        "total_customers": data["CustomerID"].nunique(),
        "date_range": [str(data["SalesIn"].min().date()), str(data["SalesIn"].max().date())],
        "concentration": concentration,
        "churn_risk": churn_summary,
        "top_5_customers_by_va": full_customer_ranking.head(5)[["Customer Name", "total_va_amount_gbp", "share_of_total_va_pct"]].to_dict("records"),
        "top_3_industries_by_va": industry.head(3)[["Industry", "total_va_amount_gbp", "va_pct"]].to_dict("records"),
        "fx_rate_note": config.FX_RATE_NOTE,
    }
    with open(output_dir / "summary.json", "w") as f:
        json.dump(summary, f, indent=2, default=str)

    print(f"Done. {len(list(output_dir.glob('*')))} files written to {output_dir}")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the W&G Baird sales analytics pipeline against any data file in the same schema.")
    parser.add_argument("--data-path", default=str(config.DEFAULT_DATA_PATH), help="Path to the Excel data file")
    parser.add_argument("--output-dir", default=str(config.OUTPUT_DIR), help="Directory to write results into")
    args = parser.parse_args()

    run(args.data_path, args.output_dir)
"""
Geospatial Business Expansion Analysis
=======================================
Analyzes location-based sales data to identify optimal areas for
business expansion. Detects regions with high demand but low presence.

Usage:
    python scripts/analyze.py

Outputs:
    - outputs/sales_heatmap.html
    - outputs/opportunity_map.html
    - outputs/gap_analysis_map.html
    - outputs/region_summary.html
    - outputs/summary_stats.csv
"""

import pandas as pd
import numpy as np
import folium
from folium.plugins import HeatMap, MarkerCluster
import os

OUTPUT_DIR = "outputs"
DATA_FILE = "data/sales_data.csv"

os.makedirs(OUTPUT_DIR, exist_ok=True)


# ─── 1. LOAD & ENRICH DATA ────────────────────────────────────────────────────

def load_data(filepath):
    df = pd.read_csv(filepath)

    # Opportunity score = high demand, low store presence per capita
    df["stores_per_million"] = (df["num_stores"] / df["population"]) * 1_000_000
    df["revenue_per_store"] = df["sales_revenue"] / df["num_stores"].replace(0, np.nan)

    # Gap score: high demand_score but low store density → high opportunity
    demand_norm = (df["demand_score"] - df["demand_score"].min()) / (df["demand_score"].max() - df["demand_score"].min())
    store_norm  = (df["stores_per_million"] - df["stores_per_million"].min()) / (df["stores_per_million"].max() - df["stores_per_million"].min())
    df["gap_score"] = (demand_norm - store_norm.fillna(0)).clip(lower=0) * 100

    df["gap_tier"] = pd.cut(
        df["gap_score"],
        bins=[-0.1, 20, 45, 70, 100],
        labels=["Low", "Medium", "High", "Critical"]
    )

    return df


# ─── 2. SALES HEATMAP ─────────────────────────────────────────────────────────

def make_heatmap(df):
    m = folium.Map(location=[20.5937, 78.9629], zoom_start=5, tiles="CartoDB positron")

    heat_data = [
        [row["latitude"], row["longitude"], row["sales_revenue"] / 1_000_000]
        for _, row in df.iterrows()
    ]
    HeatMap(heat_data, radius=35, blur=20, max_zoom=8,
            gradient={"0.2": "#4575b4", "0.4": "#74add1", "0.6": "#fee090",
                      "0.8": "#f46d43", "1.0": "#d73027"}).add_to(m)

    # City markers
    for _, row in df.iterrows():
        folium.CircleMarker(
            location=[row["latitude"], row["longitude"]],
            radius=5,
            color="white",
            weight=1.5,
            fill=True,
            fill_color="#1a1a2e",
            fill_opacity=0.8,
            tooltip=folium.Tooltip(
                f"<b>{row['city']}</b><br>"
                f"Region: {row['region']}<br>"
                f"Revenue: ₹{row['sales_revenue']:,.0f}<br>"
                f"Stores: {row['num_stores']}"
            )
        ).add_to(m)

    legend_html = """
    <div style="position:fixed;bottom:40px;left:40px;z-index:1000;
                background:white;padding:14px 18px;border-radius:10px;
                box-shadow:0 2px 10px rgba(0,0,0,0.15);font-family:sans-serif;font-size:13px;">
        <b style="font-size:14px;">Sales Revenue Intensity</b><br><br>
        <span style="background:linear-gradient(to right,#4575b4,#fee090,#d73027);
                     display:block;height:12px;width:140px;border-radius:4px;margin-bottom:6px;"></span>
        <span style="float:left">Low</span><span style="float:right">High</span>
        <div style="clear:both"></div>
    </div>"""
    m.get_root().html.add_child(folium.Element(legend_html))

    path = f"{OUTPUT_DIR}/sales_heatmap.html"
    m.save(path)
    print(f"✅ Saved: {path}")
    return path


# ─── 3. OPPORTUNITY GAP MAP ───────────────────────────────────────────────────

def make_opportunity_map(df):
    m = folium.Map(location=[20.5937, 78.9629], zoom_start=5, tiles="CartoDB positron")

    color_map = {"Critical": "#e63946", "High": "#f4a261",
                 "Medium": "#2a9d8f", "Low": "#264653"}

    for _, row in df.iterrows():
        tier = str(row["gap_tier"])
        color = color_map.get(tier, "#888")
        size = max(8, min(30, row["gap_score"] / 3))

        folium.CircleMarker(
            location=[row["latitude"], row["longitude"]],
            radius=size,
            color=color,
            weight=2,
            fill=True,
            fill_color=color,
            fill_opacity=0.6,
            tooltip=folium.Tooltip(
                f"<b>{row['city']}</b><br>"
                f"Opportunity Tier: <b>{tier}</b><br>"
                f"Gap Score: {row['gap_score']:.1f}/100<br>"
                f"Demand Score: {row['demand_score']}<br>"
                f"Stores: {row['num_stores']}<br>"
                f"Population: {row['population']:,}"
            )
        ).add_to(m)

    legend_html = """
    <div style="position:fixed;bottom:40px;left:40px;z-index:1000;
                background:white;padding:14px 18px;border-radius:10px;
                box-shadow:0 2px 10px rgba(0,0,0,0.15);font-family:sans-serif;font-size:13px;">
        <b style="font-size:14px;">Expansion Opportunity</b><br><br>
        <span style="color:#e63946">●</span> Critical &nbsp;
        <span style="color:#f4a261">●</span> High<br>
        <span style="color:#2a9d8f">●</span> Medium &nbsp;
        <span style="color:#264653">●</span> Low<br>
        <small style="color:#888;margin-top:6px;display:block;">
          Bubble size = gap score
        </small>
    </div>"""
    m.get_root().html.add_child(folium.Element(legend_html))

    path = f"{OUTPUT_DIR}/opportunity_map.html"
    m.save(path)
    print(f"✅ Saved: {path}")
    return path


# ─── 4. GAP ANALYSIS MAP (demand vs stores) ───────────────────────────────────

def make_gap_analysis_map(df):
    m = folium.Map(location=[20.5937, 78.9629], zoom_start=5, tiles="CartoDB dark_matter")

    cluster = MarkerCluster().add_to(m)

    for _, row in df.iterrows():
        tier = str(row["gap_tier"])
        icon_color = {"Critical": "red", "High": "orange",
                      "Medium": "green", "Low": "blue"}.get(tier, "gray")

        popup_html = f"""
        <div style="font-family:sans-serif;min-width:180px">
          <h4 style="margin:0 0 8px;font-size:15px">{row['city']}</h4>
          <table style="font-size:12px;width:100%">
            <tr><td><b>Region</b></td><td>{row['region']}</td></tr>
            <tr><td><b>Revenue</b></td><td>₹{row['sales_revenue']/1e6:.2f}M</td></tr>
            <tr><td><b>Stores</b></td><td>{row['num_stores']}</td></tr>
            <tr><td><b>Population</b></td><td>{row['population']/1e6:.2f}M</td></tr>
            <tr><td><b>Demand Score</b></td><td>{row['demand_score']}</td></tr>
            <tr><td><b>Gap Score</b></td><td style="color:{icon_color}">{row['gap_score']:.1f}</td></tr>
            <tr><td><b>Opportunity</b></td><td><b style="color:{icon_color}">{tier}</b></td></tr>
          </table>
        </div>"""

        folium.Marker(
            location=[row["latitude"], row["longitude"]],
            popup=folium.Popup(popup_html, max_width=220),
            tooltip=f"{row['city']} — {tier} Opportunity",
            icon=folium.Icon(color=icon_color, icon="info-sign")
        ).add_to(cluster)

    path = f"{OUTPUT_DIR}/gap_analysis_map.html"
    m.save(path)
    print(f"✅ Saved: {path}")
    return path


# ─── 5. REGION SUMMARY DASHBOARD (HTML) ──────────────────────────────────────

def make_summary_dashboard(df):
    region_stats = df.groupby("region").agg(
        total_revenue=("sales_revenue", "sum"),
        total_stores=("num_stores", "sum"),
        avg_demand=("demand_score", "mean"),
        avg_gap=("gap_score", "mean"),
        cities=("city", "count")
    ).reset_index().sort_values("avg_gap", ascending=False)

    rows_html = ""
    for _, r in region_stats.iterrows():
        gap = r["avg_gap"]
        color = "#e63946" if gap > 50 else "#f4a261" if gap > 30 else "#2a9d8f"
        tier  = "Critical" if gap > 50 else "High" if gap > 30 else "Medium/Low"
        rows_html += f"""
        <tr>
          <td><b>{r['region']}</b></td>
          <td>₹{r['total_revenue']/1e6:.1f}M</td>
          <td>{int(r['total_stores'])}</td>
          <td>{r['avg_demand']:.1f}</td>
          <td style="color:{color};font-weight:bold">{gap:.1f}</td>
          <td><span style="background:{color};color:white;padding:2px 8px;
                            border-radius:4px;font-size:12px">{tier}</span></td>
          <td>{int(r['cities'])}</td>
        </tr>"""

    critical_cities = df[df["gap_tier"] == "Critical"]["city"].tolist()
    high_cities     = df[df["gap_tier"] == "High"]["city"].tolist()

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Business Expansion — Region Summary</title>
<style>
  body {{ font-family: 'Segoe UI', sans-serif; background: #f4f6f9; color: #1a1a2e; margin: 0; padding: 24px; }}
  h1   {{ font-size: 24px; font-weight: 700; margin-bottom: 4px; }}
  p.sub {{ color: #666; margin: 0 0 28px; font-size: 14px; }}
  .cards {{ display: flex; gap: 16px; flex-wrap: wrap; margin-bottom: 28px; }}
  .card  {{ background: white; border-radius: 12px; padding: 16px 20px; flex: 1; min-width: 160px;
             box-shadow: 0 1px 4px rgba(0,0,0,0.08); }}
  .card .label {{ font-size: 12px; color: #888; margin-bottom: 4px; }}
  .card .value {{ font-size: 26px; font-weight: 700; }}
  table  {{ width: 100%; border-collapse: collapse; background: white;
             border-radius: 12px; overflow: hidden;
             box-shadow: 0 1px 4px rgba(0,0,0,0.08); }}
  th     {{ background: #1a1a2e; color: white; padding: 12px 14px;
             font-size: 13px; text-align: left; }}
  td     {{ padding: 11px 14px; font-size: 13px; border-bottom: 1px solid #f0f0f0; }}
  tr:last-child td {{ border-bottom: none; }}
  .alert {{ background: white; border-left: 4px solid #e63946; border-radius: 8px;
             padding: 14px 18px; margin-top: 24px; box-shadow: 0 1px 4px rgba(0,0,0,0.08); }}
  .alert h3 {{ margin: 0 0 8px; color: #e63946; font-size: 15px; }}
  .pill {{ display: inline-block; padding: 2px 10px; border-radius: 20px;
            font-size: 12px; margin: 3px; }}
  .p-red {{ background: #fde8e9; color: #e63946; }}
  .p-org {{ background: #fef3e2; color: #f4a261; }}
</style>
</head>
<body>
<h1>📊 Business Expansion — Region Summary</h1>
<p class="sub">Geospatial gap analysis · Demand vs Store Presence</p>

<div class="cards">
  <div class="card">
    <div class="label">Total Revenue</div>
    <div class="value" style="color:#1a1a2e">₹{df['sales_revenue'].sum()/1e6:.0f}M</div>
  </div>
  <div class="card">
    <div class="label">Total Stores</div>
    <div class="value" style="color:#264653">{int(df['num_stores'].sum())}</div>
  </div>
  <div class="card">
    <div class="label">Cities Analyzed</div>
    <div class="value" style="color:#2a9d8f">{len(df)}</div>
  </div>
  <div class="card">
    <div class="label">Critical Gaps</div>
    <div class="value" style="color:#e63946">{len(df[df['gap_tier']=='Critical'])}</div>
  </div>
</div>

<table>
  <thead>
    <tr>
      <th>Region</th><th>Revenue</th><th>Stores</th>
      <th>Avg Demand</th><th>Gap Score</th><th>Tier</th><th>Cities</th>
    </tr>
  </thead>
  <tbody>
    {rows_html}
  </tbody>
</table>

<div class="alert">
  <h3>🚨 Expansion Priority Cities</h3>
  <b>Critical opportunity:</b><br>
  {"".join(f'<span class="pill p-red">{c}</span>' for c in critical_cities)}
  <br><br>
  <b>High opportunity:</b><br>
  {"".join(f'<span class="pill p-org">{c}</span>' for c in high_cities)}
</div>
</body>
</html>"""

    path = f"{OUTPUT_DIR}/region_summary.html"
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"✅ Saved: {path}")
    return path


# ─── 6. SUMMARY CSV ───────────────────────────────────────────────────────────

def save_summary_csv(df):
    out = df[[
        "region", "city", "latitude", "longitude",
        "sales_revenue", "num_stores", "population",
        "demand_score", "gap_score", "gap_tier",
        "stores_per_million", "revenue_per_store"
    ]].sort_values("gap_score", ascending=False)
    path = f"{OUTPUT_DIR}/summary_stats.csv"
    out.to_csv(path, index=False)
    print(f"✅ Saved: {path}")
    return path


# ─── MAIN ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("\n🌍 Geospatial Business Expansion Analysis\n" + "─" * 42)
    df = load_data(DATA_FILE)

    print(f"\n📂 Loaded {len(df)} cities across {df['region'].nunique()} regions")
    print(f"   Critical gaps: {len(df[df['gap_tier']=='Critical'])} cities")
    print(f"   High gaps:     {len(df[df['gap_tier']=='High'])} cities\n")

    make_heatmap(df)
    make_opportunity_map(df)
    make_gap_analysis_map(df)
    make_summary_dashboard(df)
    save_summary_csv(df)

    print("\n✨ All outputs saved to /outputs/")
    print("   Open any .html file in your browser to view the maps.")
    print("─" * 42 + "\n")

# geospatial-analysis

A Python project that analyzes sales data on a map to find the best cities for business expansion.

---

## 📌 What This Project Does

- Shows sales revenue on an interactive map
- Finds cities with **high demand but few stores**
- Gives each city an **Opportunity Score**
- Creates visual maps and reports automatically

---

## 📁 Files

| File | Description |
|------|-------------|
| `analyze.py` | Main Python script — run this |
| `analysis.ipynb` | Jupyter notebook version |
| `sales_data.csv` | City data (sales, stores, population) |
| `requirements.txt` | Python packages needed |

---

## ▶️ How to Run

**1. Install packages:**
```bash
pip install -r requirements.txt
```

**2. Run the script:**
```bash
python analyze.py
```

**3. Open the maps** from the `outputs/` folder in your browser ✅

---

## 🗺️ Output Maps

| Map | What it shows |
|-----|---------------|
| `sales_heatmap.html` | Where sales are highest |
| `opportunity_map.html` | Best cities to expand into |
| `gap_analysis_map.html` | Demand vs store presence |
| `region_summary.html` | Full dashboard by region |

---

## 🛠️ Built With

- Python 3.9
- pandas
- folium
- numpy

---

*Project by Zeenath Uzma*

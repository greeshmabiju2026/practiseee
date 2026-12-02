# Shopper Signals

A Streamlit dashboard for exploring the shopping behavior survey in `data/G1_cleaned.csv`.
It includes filters, summary metrics, interactive charts, a response table, and CSV export.

## Run locally

From this folder:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## Project structure

```text
shopping_behavior_dashboard/
├── app.py
├── data/
│   └── G1_cleaned.csv
├── html/
│   └── data_note.html
├── static/
│   └── style.css
├── templates/
│   └── hero.html
└── requirements.txt
```

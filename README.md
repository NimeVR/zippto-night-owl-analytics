# Zippto Night Owl: are late-night orders making or losing money?
India AI Open, Round 2 (Data Analyst, Gen AI).

**Finding:** night orders earn Rs 48.7 each before store cost but lose Rs 21.5 per order after the Rs 20.6 lakh fixed night-store cost (day orders earn Rs 97.2). Bengaluru is near break-even, Gurugram and Hyderabad lose about Rs 50 per order. Free delivery lifts night orders per user 14.9% on average, but the lift fades from +37% (wk 9) to 0% (wk 16) and costs Rs 12.5 margin per user.

| File | What |
|---|---|
| `clean.py` | M1 cleaning, writes `data_quality_log.csv`, `orders_clean.csv`, `refunds_clean.csv` |
| `answers.py` | Q1-Q11 (pandas) |
| `sql/00_clean.sql`, `sql/01_answers.sql` | Same 12 answers in DuckDB SQL, verified equal |
| `experiment.py` | Q12 and M4: randomisation checks, CIs, novelty |
| `app.py` | M5 Streamlit dashboard (reads `data/orders_clean.csv.gz`) |
| `build_report.py` | Builds `Zippto_Night_Owl_Report.pdf` (report, CFO memo, AI judgment) |

Run: `pip install -r requirements.txt && bash run_all.sh`
Deploy dashboard: push to GitHub, then share.streamlit.io, main file `app.py`.

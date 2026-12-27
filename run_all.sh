#!/usr/bin/env bash
# Reproduce everything. Raw CSVs are in data/ (orders.csv etc.)
set -e
python clean.py          # cleaning + data_quality_log.csv  (Q1, Q10, Q11)
python answers.py        # Q2-Q9 -> answers.json
python experiment.py     # Q12 + M4 -> experiment.json, experiment_weekly.csv
python -c "import duckdb;con=duckdb.connect();con.execute(open('sql/00_clean.sql').read());[print(con.execute(q).fetchdf()) for q in open('sql/01_answers.sql').read().split(';') if 'SELECT' in q.upper()]"
python build_report.py   # report PDF with CFO memo
streamlit run app.py     # dashboard

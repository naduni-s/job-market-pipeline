# 📊 Smart Job Market Data Pipeline (Skill Demand Tracker)

An end-to-end data engineering pipeline that ingests job postings, cleans and
enriches them, extracts in-demand skills via NLP-style keyword matching,
loads structured data into a SQL database, and surfaces job-market insights
through SQL analytics, a PySpark alternative, and an interactive Streamlit
dashboard.

Think of it as a small, self-contained clone of the pipeline behind a tool
like **LinkedIn Talent Insights** — built to show the full lifecycle of a
real data platform, not just a single script.

---

## 🎯 Project Description

Modern hiring platforms need to answer questions like:

- *Which skills are most in demand right now?*
- *How much does a Data Engineer with AWS experience typically earn?*
- *Which companies and cities are hiring the most data talent?*

This project builds that capability from scratch: synthetic-but-realistic
job postings are generated, cleaned, and enriched with derived signals
(skills, role category, seniority), stored in a relational schema, and
queried through both **SQL** and **PySpark**, then visualized in a
**Streamlit** dashboard with live filters.

> **Note on data source:** the pipeline ships with a realistic synthetic
> data generator (`extract/generate_data.py`) so the whole project runs
> instantly with zero external dependencies or API keys. The
> `extract/` layer is intentionally isolated behind a single `run()`
> contract — swap in a Kaggle job-postings dataset or a real scraper/API
> client without touching transform, load, or analytics code.

---

## 🏗️ Architecture

```
                ┌──────────────┐
                │   EXTRACT    │   extract/generate_data.py
                │ (raw postings)│   -> data/raw_jobs.csv
                └──────┬───────┘
                       │
                ┌──────▼───────┐
                │  TRANSFORM   │   transform/transform.py
                │ clean, parse │   -> data/processed_jobs.csv
                │ salary, skill│
                │ extraction   │
                └──────┬───────┘
                       │
                ┌──────▼───────┐
                │     LOAD     │   load/load_to_db.py
                │ SQLite / PG /│   -> jobs, job_skills tables
                │    MySQL     │
                └──────┬───────┘
                       │
           ┌───────────┼────────────┐
           │                        │
    ┌──────▼───────┐        ┌───────▼────────┐
    │  SQL ANALYTICS│        │ PYSPARK ANALYTICS│
    │ run_analytics │        │ spark_analytics │
    │     .py       │        │      .py         │
    └──────┬────────┘        └──────────────────┘
           │
    ┌──────▼───────┐
    │  DASHBOARD   │   dashboard/app.py (Streamlit)
    │  (Streamlit) │   filters + charts
    └──────────────┘
```

**Design principles applied:**
- **Modularity** — each pipeline stage is an independent module with a single
  `run()` entrypoint, orchestrated by `main.py`. Any stage can be swapped
  (e.g. real scraper instead of synthetic generator) without touching the rest.
- **Database-agnostic loading** — `load_to_db.py` uses SQLAlchemy, defaulting
  to a zero-setup SQLite file for demos, but works against Postgres/MySQL by
  setting one environment variable.
- **Separation of transformation logic from storage** — skills are exploded
  into a normalized `job_skills` table so analytics never need to parse
  strings inside SQL.
- **Two analytics engines** — plain SQL for the common case, PySpark for the
  "what if this were 50M rows" case, both implementing identical logic so
  they can be validated against each other.

---

## 🛠️ Tools Used

| Layer | Tool |
|---|---|
| Language | Python 3.11+ |
| Data generation | Faker |
| Data wrangling | pandas |
| Database | SQLite (demo) / PostgreSQL / MySQL (via SQLAlchemy) |
| Big-data analytics | PySpark |
| Dashboard | Streamlit + Plotly |
| SQL | Standard ANSI SQL (PostgreSQL-flavored, MySQL notes included) |

---

## 📁 Project Structure

```
job-market-pipeline/
│
├── data/                       # generated at runtime (git-ignored in real repo)
│   ├── raw_jobs.csv
│   ├── processed_jobs.csv
│   ├── job_market.db           # SQLite demo database
│   └── analytics_output/       # CSV exports of each analytics query
│
├── extract/
│   └── generate_data.py        # EXTRACT: synthetic realistic job postings
│
├── transform/
│   └── transform.py            # TRANSFORM: cleaning, salary parsing,
│                                #   skill extraction, role/seniority tagging
│
├── load/
│   └── load_to_db.py           # LOAD: writes to SQLite/Postgres/MySQL
│
├── sql/
│   ├── schema.sql               # CREATE TABLE statements (Postgres)
│   └── analytics_queries.sql    # the 5 core analytics queries + bonuses
│
├── analytics/
│   ├── run_analytics.py         # executes SQL queries, saves CSV outputs
│   └── spark_analytics.py       # PySpark version of the same analytics
│
├── dashboard/
│   └── app.py                   # Streamlit interactive dashboard
│
├── main.py                      # orchestrates the full pipeline
├── requirements.txt
└── README.md
```

---

## 🚀 How to Run

### 1. Set up environment
```bash
git clone <your-repo-url>
cd job-market-pipeline
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Run the full pipeline (Extract → Transform → Load → Analytics)
```bash
python main.py
```
This uses a local SQLite database by default (`data/job_market.db`) — no
external database server required. Analytics results are printed to the
console and saved as CSVs in `data/analytics_output/`.

Optional flags:
```bash
python main.py --n 5000            # generate 5,000 synthetic postings
python main.py --skip-extract      # reuse existing data/raw_jobs.csv
```

### 3. (Optional) Point at a real PostgreSQL / MySQL database
```bash
# Postgres
export DATABASE_URL="postgresql+psycopg2://user:password@localhost:5432/job_market"

# MySQL
export DATABASE_URL="mysql+pymysql://user:password@localhost:3306/job_market"

python main.py
```
For Postgres/MySQL, you can also apply `sql/schema.sql` directly with your
DB client for full control over constraints:
```bash
psql -U user -d job_market -f sql/schema.sql
```

### 4. Run the SQL analytics queries directly
```bash
# against your DB client of choice
psql -U user -d job_market -f sql/analytics_queries.sql
```

### 5. (Optional) Run the PySpark analytics version
```bash
pip install pyspark
python analytics/spark_analytics.py
```

### 6. Launch the Streamlit dashboard
```bash
streamlit run dashboard/app.py
```
Open the URL Streamlit prints (typically `http://localhost:8501`) and use
the sidebar to filter by role, location, skill, and experience level.

---

## 📈 Sample Insights Produced

- **Top in-demand skills**: SQL, Python, Scala, Excel and Statistics
  consistently rank highest across postings.
- **Highest-paying skills**: postings mentioning NLP, Machine Learning and
  Deep Learning carry the highest average salaries.
- **Seniority premium**: Senior-level postings pay roughly 1.8–2x
  Junior-level postings across every role category.
- **Remote work**: "Remote" consistently ranks among the top locations for
  Data Engineer postings.

(Exact numbers vary per run since the dataset is synthetically generated —
see `data/analytics_output/*.csv` after running the pipeline for your
specific results.)

---

## 🔮 Extending This Project

- Swap `extract/generate_data.py` for a real Kaggle "Data Science Job
  Postings" dataset loader or a live job-board API/scraper.
- Add Apache Airflow DAGs to orchestrate the pipeline on a schedule.
- Replace keyword-matching skill extraction with a proper NER model
  (spaCy) or an LLM-based extractor for messier real-world text.
- Deploy the Streamlit dashboard to Streamlit Community Cloud and the
  database to a managed Postgres instance (Supabase/RDS) for a fully
  public, live portfolio demo.

---

## 📝 CV / Resume Description

> **Smart Job Market Data Pipeline (Skill Demand Tracker)** — Designed and
> built an end-to-end data pipeline (Python, SQL, PySpark, Streamlit) that
> ingests job postings, extracts in-demand skills and seniority signals via
> text processing, loads structured data into a relational database, and
> visualizes market trends through an interactive dashboard with 5+ SQL
> analytics reports.

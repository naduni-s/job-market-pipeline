"""
load/load_to_db.py
--------------------
LOAD stage of the Smart Job Market Data Pipeline.

Design
------
The pipeline is database-agnostic via SQLAlchemy. By default it loads
into a local SQLite file (`data/job_market.db`) so the whole project
runs end-to-end with zero infra setup — ideal for a portfolio demo/CI.

For a "production" deployment, point it at Postgres or MySQL by setting
the DATABASE_URL environment variable, e.g.:

    export DATABASE_URL="postgresql+psycopg2://user:pass@localhost:5432/job_market"
    export DATABASE_URL="mysql+pymysql://user:pass@localhost:3306/job_market"

The table structure mirrors sql/schema.sql:
    - jobs        : one row per cleaned job posting
    - job_skills  : exploded (job_id, skill) rows for clean skill analytics
"""

import ast
import os
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DEFAULT_SQLITE_URL = f"sqlite:///{DATA_DIR / 'job_market.db'}"

DATABASE_URL = os.environ.get("DATABASE_URL", DEFAULT_SQLITE_URL)

SQLITE_SCHEMA = """
DROP TABLE IF EXISTS job_skills;
DROP TABLE IF EXISTS jobs;

CREATE TABLE jobs (
    job_id            VARCHAR(16) PRIMARY KEY,
    job_title         VARCHAR(150) NOT NULL,
    job_role          VARCHAR(50) NOT NULL,
    company           VARCHAR(200) NOT NULL,
    location          VARCHAR(150),
    industry          VARCHAR(100),
    salary_raw        VARCHAR(100),
    min_salary        NUMERIC,
    max_salary        NUMERIC,
    avg_salary        NUMERIC,
    experience_level  VARCHAR(20),
    primary_skill     VARCHAR(50),
    skill_count       INTEGER DEFAULT 0,
    job_description   TEXT,
    posted_date       DATE,
    loaded_at         TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE job_skills (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id   VARCHAR(16) NOT NULL REFERENCES jobs(job_id),
    skill    VARCHAR(50) NOT NULL
);

CREATE INDEX idx_jobs_role        ON jobs (job_role);
CREATE INDEX idx_jobs_location    ON jobs (location);
CREATE INDEX idx_jobs_company     ON jobs (company);
CREATE INDEX idx_jobs_posted_date ON jobs (posted_date);
CREATE INDEX idx_job_skills_skill ON job_skills (skill);
CREATE INDEX idx_job_skills_jobid ON job_skills (job_id);
"""


def get_engine():
    return create_engine(DATABASE_URL)


def create_schema(engine):
    """Create tables. Uses the lightweight SQLite-compatible DDL for the
    default demo path; for Postgres/MySQL run sql/schema.sql directly
    with psql / mysql client instead (richer constraints, SERIAL, etc.)."""
    if DATABASE_URL.startswith("sqlite"):
        with engine.begin() as conn:
            for statement in SQLITE_SCHEMA.strip().split(";"):
                if statement.strip():
                    conn.execute(text(statement))
    else:
        schema_sql = (ROOT / "sql" / "schema.sql").read_text()
        with engine.begin() as conn:
            for statement in schema_sql.split(";"):
                if statement.strip():
                    conn.execute(text(statement))
    print(f"[LOAD] Schema created on {DATABASE_URL}")


def load_jobs(engine, processed_csv: Path):
    df = pd.read_csv(processed_csv)

    jobs_df = df.rename(columns={"salary": "salary_raw"}).drop(columns=["extracted_skills"])
    jobs_df.to_sql("jobs", engine, if_exists="append", index=False)

    # Explode skills into job_skills using the ORIGINAL column (pipe-delimited)
    skills_rows = []
    for _, row in df.iterrows():
        skills_str = row["extracted_skills"]
        if isinstance(skills_str, str) and skills_str:
            for skill in skills_str.split("|"):
                skills_rows.append({"job_id": row["job_id"], "skill": skill})

    skills_df = pd.DataFrame(skills_rows)
    skills_df.to_sql("job_skills", engine, if_exists="append", index=False)

    print(f"[LOAD] Inserted {len(jobs_df):,} rows into `jobs`")
    print(f"[LOAD] Inserted {len(skills_df):,} rows into `job_skills`")


def run(processed_csv: Path = DATA_DIR / "processed_jobs.csv"):
    engine = get_engine()
    create_schema(engine)
    load_jobs(engine, processed_csv)
    return engine


if __name__ == "__main__":
    run()

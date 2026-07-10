"""
analytics/run_analytics.py
----------------------------
Runs the SQL analytics from sql/analytics_queries.sql against whatever
database load/load_to_db.py populated, and saves each result set as a
CSV in data/analytics_output/ — handy evidence for a portfolio/README
and the exact data source the Streamlit dashboard reads from.
"""

from pathlib import Path

import pandas as pd
from sqlalchemy import text

import sys
sys.path.append(str(Path(__file__).resolve().parent.parent))
from load.load_to_db import get_engine  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "analytics_output"
OUT_DIR.mkdir(exist_ok=True, parents=True)

QUERIES = {
    "top_10_skills": """
        SELECT skill, COUNT(*) AS demand_count
        FROM job_skills
        GROUP BY skill
        ORDER BY demand_count DESC
        LIMIT 10;
    """,
    "avg_salary_per_role": """
        SELECT job_role,
               ROUND(AVG(avg_salary), 0) AS avg_salary,
               ROUND(MIN(min_salary), 0) AS min_salary,
               ROUND(MAX(max_salary), 0) AS max_salary,
               COUNT(*) AS job_count
        FROM jobs
        WHERE avg_salary IS NOT NULL
        GROUP BY job_role
        ORDER BY avg_salary DESC;
    """,
    "salary_by_skill": """
        SELECT js.skill,
               ROUND(AVG(j.avg_salary), 0) AS avg_salary,
               ROUND(MIN(j.avg_salary), 0) AS min_salary,
               ROUND(MAX(j.avg_salary), 0) AS max_salary,
               COUNT(*) AS postings_with_skill
        FROM job_skills js
        JOIN jobs j ON j.job_id = js.job_id
        WHERE j.avg_salary IS NOT NULL
        GROUP BY js.skill
        ORDER BY avg_salary DESC
        LIMIT 15;
    """,
    "top_hiring_companies": """
        SELECT company, COUNT(*) AS open_roles
        FROM jobs
        GROUP BY company
        ORDER BY open_roles DESC
        LIMIT 10;
    """,
    "location_demand": """
        SELECT location, job_role, COUNT(*) AS postings
        FROM jobs
        WHERE job_role IN ('Data Analyst', 'Data Engineer', 'Data Scientist')
        GROUP BY location, job_role
        ORDER BY postings DESC
        LIMIT 20;
    """,
    "experience_breakdown": """
        SELECT job_role, experience_level,
               COUNT(*) AS postings,
               ROUND(AVG(avg_salary), 0) AS avg_salary
        FROM jobs
        GROUP BY job_role, experience_level
        ORDER BY job_role, experience_level;
    """,
}


def run():
    engine = get_engine()
    with engine.connect() as conn:
        for name, query in QUERIES.items():
            df = pd.read_sql(text(query), conn)
            out_path = OUT_DIR / f"{name}.csv"
            df.to_csv(out_path, index=False)
            print(f"\n=== {name} ===")
            print(df.to_string(index=False))
            print(f"[ANALYTICS] Saved -> {out_path}")


if __name__ == "__main__":
    run()

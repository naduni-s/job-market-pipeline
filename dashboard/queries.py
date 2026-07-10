from typing import List, Optional, Sequence

import pandas as pd

from db import execute_query, execute_scalar

Params = Optional[Sequence]

# ---------------------------------------------------------------------------
# Filter options
# ---------------------------------------------------------------------------

def get_job_role_options() -> List[str]:
    """SELECT DISTINCT job_role for the sidebar Job Role filter."""
    sql = """
        SELECT DISTINCT job_role
        FROM jobs
        WHERE job_role IS NOT NULL
        ORDER BY job_role;
    """
    df = execute_query(sql)
    return df["job_role"].tolist()


def get_location_options() -> List[str]:
    """SELECT DISTINCT location for the sidebar Location filter."""
    sql = """
        SELECT DISTINCT location
        FROM jobs
        WHERE location IS NOT NULL
        ORDER BY location;
    """
    df = execute_query(sql)
    return df["location"].tolist()


def get_skill_options() -> List[str]:
    """SELECT DISTINCT skill for the sidebar Skill filter."""
    sql = """
        SELECT DISTINCT skill
        FROM job_skills
        WHERE skill IS NOT NULL
        ORDER BY skill;
    """
    df = execute_query(sql)
    return df["skill"].tolist()


def get_experience_level_options() -> List[str]:
    """SELECT DISTINCT experience_level for the sidebar Experience filter."""
    sql = """
        SELECT DISTINCT experience_level
        FROM jobs
        WHERE experience_level IS NOT NULL
        ORDER BY experience_level;
    """
    df = execute_query(sql)
    return df["experience_level"].tolist()


# ---------------------------------------------------------------------------
# KPI row
# ---------------------------------------------------------------------------

def get_kpis(conditions_sql: str, params: Params) -> pd.Series:
    """
    Job Postings   -> COUNT(DISTINCT job_id)
    Companies      -> COUNT(DISTINCT company)
    Average Salary -> AVG(avg_salary)
    Unique Skills  -> COUNT(DISTINCT skill)

    Returns a single-row pandas Series with keys:
    job_postings, companies, avg_salary, unique_skills
    """
    sql = f"""
        SELECT
            COUNT(DISTINCT j.job_id)   AS job_postings,
            COUNT(DISTINCT j.company)  AS companies,
            AVG(j.avg_salary)          AS avg_salary,
            COUNT(DISTINCT js.skill)   AS unique_skills
        FROM jobs j
        LEFT JOIN job_skills js ON js.job_id = j.job_id
        WHERE 1=1 {conditions_sql};
    """
    df = execute_query(sql, params)
    return df.iloc[0]


# ---------------------------------------------------------------------------
# Top In-Demand Skills
# ---------------------------------------------------------------------------

def get_top_skills(conditions_sql: str, params: Params, limit: int = 10) -> pd.DataFrame:
    """
    SELECT skill, COUNT(DISTINCT job_id) AS demand
    FROM job_skills JOIN jobs ...
    GROUP BY skill ORDER BY demand DESC LIMIT ?
    """
    sql = f"""
        SELECT
            js.skill        AS skill,
            COUNT(DISTINCT j.job_id) AS demand
        FROM job_skills js
        JOIN jobs j ON j.job_id = js.job_id
        WHERE 1=1 {conditions_sql}
        GROUP BY js.skill
        ORDER BY demand DESC
        LIMIT ?;
    """
    bound = list(params) if params else []
    bound.append(limit)
    return execute_query(sql, bound)


# ---------------------------------------------------------------------------
# Job Role Distribution
# ---------------------------------------------------------------------------

def get_role_distribution(conditions_sql: str, params: Params) -> pd.DataFrame:
    """
    SELECT job_role, COUNT(DISTINCT job_id) AS count
    FROM jobs GROUP BY job_role ORDER BY count DESC
    """
    sql = f"""
        SELECT
            j.job_role AS job_role,
            COUNT(DISTINCT j.job_id) AS count
        FROM jobs j
        WHERE 1=1 {conditions_sql}
        GROUP BY j.job_role
        ORDER BY count DESC;
    """
    return execute_query(sql, params)


# ---------------------------------------------------------------------------
# Salary Trends by Role & Experience Level
# ---------------------------------------------------------------------------

def get_salary_trends(conditions_sql: str, params: Params) -> pd.DataFrame:
    """
    SELECT job_role, experience_level, AVG(avg_salary)
    FROM jobs GROUP BY job_role, experience_level
    """
    sql = f"""
        SELECT
            j.job_role         AS job_role,
            j.experience_level AS experience_level,
            AVG(j.avg_salary)  AS avg_salary
        FROM jobs j
        WHERE 1=1 {conditions_sql}
          AND j.avg_salary IS NOT NULL
        GROUP BY j.job_role, j.experience_level
        ORDER BY j.job_role, j.experience_level;
    """
    return execute_query(sql, params)


# ---------------------------------------------------------------------------
# Location Demand
# ---------------------------------------------------------------------------

def get_location_demand(conditions_sql: str, params: Params, limit: int = 10) -> pd.DataFrame:
    """
    SELECT location, COUNT(DISTINCT job_id) AS count
    FROM jobs GROUP BY location ORDER BY count DESC LIMIT ?
    """
    sql = f"""
        SELECT
            j.location AS location,
            COUNT(DISTINCT j.job_id) AS count
        FROM jobs j
        WHERE 1=1 {conditions_sql}
        GROUP BY j.location
        ORDER BY count DESC
        LIMIT ?;
    """
    bound = list(params) if params else []
    bound.append(limit)
    return execute_query(sql, bound)


# ---------------------------------------------------------------------------
# Hiring Trend Over Time
# ---------------------------------------------------------------------------

def get_hiring_trend(conditions_sql: str, params: Params) -> pd.DataFrame:
    """
    SELECT strftime('%Y-%m', posted_date) AS month, COUNT(DISTINCT job_id)
    FROM jobs GROUP BY month ORDER BY month
    """
    sql = f"""
        SELECT
            strftime('%Y-%m', j.posted_date) AS month,
            COUNT(DISTINCT j.job_id) AS postings
        FROM jobs j
        WHERE 1=1 {conditions_sql}
          AND j.posted_date IS NOT NULL
        GROUP BY month
        ORDER BY month;
    """
    return execute_query(sql, params)


# ---------------------------------------------------------------------------
# Raw Data Explorer (paginated)
# ---------------------------------------------------------------------------

def get_raw_data(conditions_sql: str, params: Params, limit: int = 500, offset: int = 0) -> pd.DataFrame:
    """
    Retrieves only the columns the raw-data table displays, for the
    currently filtered slice, one page at a time. This never pulls the
    whole `jobs` table into pandas — only `limit` rows starting at
    `offset`, already filtered and ordered by the database.
    """
    sql = f"""
        SELECT
            j.job_title,
            j.job_role,
            j.company,
            j.location,
            j.industry,
            j.min_salary,
            j.max_salary,
            j.experience_level,
            j.primary_skill,
            j.posted_date
        FROM jobs j
        WHERE 1=1 {conditions_sql}
        ORDER BY j.posted_date DESC
        LIMIT ? OFFSET ?;
    """
    bound = list(params) if params else []
    bound.extend([limit, offset])
    return execute_query(sql, bound)


def get_raw_data_count(conditions_sql: str, params: Params) -> int:
    """Total row count for the current filter (drives pagination controls)."""
    sql = f"""
        SELECT COUNT(DISTINCT j.job_id) AS total
        FROM jobs j
        WHERE 1=1 {conditions_sql};
    """
    result = execute_scalar(sql, params)
    return int(result) if result is not None else 0
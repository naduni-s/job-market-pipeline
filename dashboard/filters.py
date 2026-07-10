from typing import List, Optional, Tuple

# Alias used for the `jobs` table by every query in queries.py.
JOBS_ALIAS = "j"

# Alias used *only* inside the skill EXISTS subquery below, deliberately
# different from the "js" alias queries.py uses when it joins job_skills
# directly (e.g. in get_top_skills) — this avoids alias collisions when
# conditions_sql gets spliced into a query that already has its own
# job_skills join.
SKILL_SUBQUERY_ALIAS = "jsf"


def _in_condition(column: str, values: List[str], params: list) -> str:
    """Build a single ' AND column IN (?, ?, ...)' fragment and append
    the corresponding values to `params` in place.

    Returns "" if `values` is empty (i.e. the filter is not active —
    an empty multiselect means "no restriction", matching how the
    dashboard's sidebar behaves).
    """
    if not values:
        return ""
    placeholders = ", ".join(["?"] * len(values))
    params.extend(values)
    return f" AND {column} IN ({placeholders})"


def _skill_exists_condition(skills: List[str], params: list) -> str:
    """Build an ' AND EXISTS (...)' fragment matching jobs that have AT
    LEAST ONE of the selected skills (OR semantics across skills),
    mirroring the original pandas filter:
        any(s in job_skills for s in selected_skills)

    Uses its own table alias for job_skills (see SKILL_SUBQUERY_ALIAS)
    so this condition is safe to splice into queries that already join
    job_skills under a different alias.
    """
    if not skills:
        return ""
    placeholders = ", ".join(["?"] * len(skills))
    params.extend(skills)
    return (
        f" AND EXISTS ("
        f"SELECT 1 FROM job_skills {SKILL_SUBQUERY_ALIAS} "
        f"WHERE {SKILL_SUBQUERY_ALIAS}.job_id = {JOBS_ALIAS}.job_id "
        f"AND {SKILL_SUBQUERY_ALIAS}.skill IN ({placeholders})"
        f")"
    )


def build_where_clause(
    roles: Optional[List[str]] = None,
    locations: Optional[List[str]] = None,
    experience_levels: Optional[List[str]] = None,
    skills: Optional[List[str]] = None,
) -> Tuple[str, list]:
    """
    Build the full dynamic WHERE-clause fragment for the current
    sidebar selection.

    Parameters
    ----------
    roles, locations, experience_levels, skills:
        Lists of selected values from the corresponding sidebar
        multiselect widgets. An empty (or None) list means that filter
        is inactive and contributes no condition — matching Streamlit's
        `st.multiselect` returning `[]` when nothing is picked.

    Returns
    -------
    (conditions_sql, params):
        conditions_sql is safe to splice directly after "WHERE 1=1" in
        any query in queries.py. params is the list of bound values in
        the exact order the `?` placeholders appear.

    Example
    -------
    >>> build_where_clause(
    ...     roles=["Data Engineer", "Data Analyst"],
    ...     locations=["Remote"],
    ...     experience_levels=[],
    ...     skills=["Python", "SQL"],
    ... )
    (
        " AND j.job_role IN (?, ?) AND j.location IN (?) "
        "AND EXISTS (SELECT 1 FROM job_skills jsf WHERE jsf.job_id = j.job_id "
        "AND jsf.skill IN (?, ?))",
        ["Data Engineer", "Data Analyst", "Remote", "Python", "SQL"],
    )
    """
    params: list = []
    conditions_sql = ""

    conditions_sql += _in_condition(f"{JOBS_ALIAS}.job_role", roles or [], params)
    conditions_sql += _in_condition(f"{JOBS_ALIAS}.location", locations or [], params)
    conditions_sql += _in_condition(f"{JOBS_ALIAS}.experience_level", experience_levels or [], params)
    conditions_sql += _skill_exists_condition(skills or [], params)

    return conditions_sql, params
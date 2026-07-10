"""
transform/transform.py
------------------------
TRANSFORM stage of the Smart Job Market Data Pipeline.

Responsibilities
-----------------
1. Clean missing values / duplicates
2. Standardize salary into min_salary / max_salary (numeric, USD)
3. Normalize free-text job descriptions
4. Extract skills via keyword matching -> extracted_skills, primary_skill
5. Categorize job role -> job_role (Data Analyst / Data Engineer /
   Data Scientist / Software Engineer / Other)
6. Infer experience_level (Junior / Mid / Senior) from description text

"""

import re
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# ---------------------------------------------------------------------------
# Reference dictionaries
# ---------------------------------------------------------------------------

# Canonical skill -> regex-safe list of surface forms to match in text.
SKILL_KEYWORDS = {
    "Python": ["python"],
    "SQL": [r"\bsql\b"],
    "AWS": [r"\baws\b", "amazon web services"],
    "Azure": [r"\bazure\b"],
    "GCP": [r"\bgcp\b", "google cloud"],
    "Spark": [r"\bspark\b", "pyspark"],
    "Hadoop": ["hadoop"],
    "Kafka": ["kafka"],
    "Airflow": ["airflow"],
    "Docker": ["docker"],
    "Kubernetes": ["kubernetes", r"\bk8s\b"],
    "Excel": ["excel"],
    "Power BI": ["power bi", "powerbi"],
    "Tableau": ["tableau"],
    "Machine Learning": ["machine learning", r"\bml\b"],
    "Deep Learning": ["deep learning"],
    "NLP": [r"\bnlp\b", "natural language processing"],
    "TensorFlow": ["tensorflow"],
    "PyTorch": ["pytorch"],
    "Java": [r"\bjava\b"],
    "Scala": ["scala"],
    "Git": [r"\bgit\b"],
    "Linux": ["linux"],
    "ETL": [r"\betl\b"],
    "NoSQL": ["nosql"],
    "MongoDB": ["mongodb"],
    "Snowflake": ["snowflake"],
    "Statistics": ["statistics", "statistical"],
    "R": [r"\br programming\b", r"\bR\b"],
}

ROLE_KEYWORDS = {
    "Data Engineer": ["data engineer", "etl developer", "big data engineer", "cloud data engineer"],
    "Data Scientist": ["data scientist", "machine learning scientist", "applied scientist"],
    "Data Analyst": ["data analyst", "business data analyst", "marketing data analyst", "bi consultant", "business intelligence"],
    "Software Engineer": ["software engineer", "backend developer", "full stack developer", "software development engineer"],
}

SENIOR_HINTS = ["senior", "10+ years", "5+ years", "extensive experience", "lead ", "leading projects"]
JUNIOR_HINTS = ["junior", "entry level", "0-2 years", "recent graduate", "graduate program"]
MID_HINTS = ["mid-level", "2-5 years", "solid hands-on experience"]


def normalize_text(text: str) -> str:
    if not isinstance(text, str):
        return ""
    text = text.lower().strip()
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[^a-z0-9\s\-\+\.,]", "", text)
    return text


def parse_salary(raw: str):
    """Convert a messy salary string into (min_salary, max_salary) in USD."""
    if not isinstance(raw, str) or not raw.strip():
        return None, None

    s = raw.replace(",", "").upper()
    nums = re.findall(r"(\d+(?:\.\d+)?)(K)?", s)
    values = []
    for num, k in nums:
        val = float(num)
        if k == "K":
            val *= 1000
        values.append(val)

    if not values:
        return None, None
    if len(values) == 1:
        return values[0], values[0]
    return min(values), max(values)


def extract_skills(description: str) -> list[str]:
    text = normalize_text(description)
    found = []
    for skill, patterns in SKILL_KEYWORDS.items():
        for pat in patterns:
            if re.search(pat, text):
                found.append(skill)
                break
    return found


def categorize_role(job_title: str) -> str:
    title = normalize_text(job_title)
    for role, keywords in ROLE_KEYWORDS.items():
        if any(kw in title for kw in keywords):
            return role
    return "Other"


def infer_experience_level(description: str) -> str:
    text = normalize_text(description)
    if any(hint in text for hint in SENIOR_HINTS):
        return "Senior"
    if any(hint in text for hint in JUNIOR_HINTS):
        return "Junior"
    if any(hint in text for hint in MID_HINTS):
        return "Mid"
    return "Unspecified"


def transform(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # --- 1. Deduplicate -----------------------------------------------------
    df = df.drop_duplicates(subset=["job_title", "company", "location", "posted_date"])

    # --- 2. Handle missing values --------------------------------------------
    df["location"] = df["location"].fillna("Not Specified")
    df["job_description"] = df["job_description"].fillna("")
    df["company"] = df["company"].fillna("Unknown Company")

    # --- 3. Salary standardization -------------------------------------------
    salaries = df["salary"].apply(parse_salary)
    df["min_salary"] = salaries.apply(lambda x: x[0])
    df["max_salary"] = salaries.apply(lambda x: x[1])
    df["avg_salary"] = df[["min_salary", "max_salary"]].mean(axis=1)

    # --- 4. Text normalization -------------------------------------------------
    df["clean_description"] = df["job_description"].apply(normalize_text)

    # --- 5. Skill extraction -----------------------------------------------
    df["extracted_skills"] = df["job_description"].apply(extract_skills)
    df["primary_skill"] = df["extracted_skills"].apply(lambda s: s[0] if s else "Unspecified")
    df["skill_count"] = df["extracted_skills"].apply(len)

    # --- 6. Role categorization -----------------------------------------------
    df["job_role"] = df["job_title"].apply(categorize_role)

    # --- 7. Experience level -----------------------------------------------
    df["experience_level"] = df["job_description"].apply(infer_experience_level)

    # --- 8. Final column ordering --------------------------------------------
    df["posted_date"] = pd.to_datetime(df["posted_date"], errors="coerce")

    ordered_cols = [
        "job_id", "job_title", "job_role", "company", "location", "industry",
        "salary", "min_salary", "max_salary", "avg_salary",
        "experience_level", "primary_skill", "skill_count", "extracted_skills",
        "job_description", "posted_date",
    ]
    return df[ordered_cols]


def run(in_path: Path = DATA_DIR / "raw_jobs.csv",
        out_path: Path = DATA_DIR / "processed_jobs.csv") -> Path:
    raw_df = pd.read_csv(in_path)
    clean_df = transform(raw_df)

    # store skills list as a pipe-delimited string for CSV friendliness
    export_df = clean_df.copy()
    export_df["extracted_skills"] = export_df["extracted_skills"].apply(lambda s: "|".join(s))
    export_df.to_csv(out_path, index=False)

    print(f"[TRANSFORM] Cleaned {len(export_df):,} rows -> {out_path}")
    print(f"[TRANSFORM] Missing salary rows: {export_df['min_salary'].isna().sum():,}")
    return out_path


if __name__ == "__main__":
    run()

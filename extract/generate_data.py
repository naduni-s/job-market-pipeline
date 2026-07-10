"""
extract/generate_data.py
-------------------------
EXTRACT stage of the Smart Job Market Data Pipeline.

Purpose
-------
In a production system this module would call a real job board API
(LinkedIn, Indeed, Glassdoor, Kaggle job-postings dataset, etc.) and
land the raw payload in `data/raw_jobs.csv`.

Because live scraping/API access is unreliable for a portfolio demo,
this script generates a large, *realistic* synthetic dataset that
mirrors the schema and messiness of a real job-postings dump:

    job_title, company, location, salary, job_description,
    industry, posted_date

The synthetic generator deliberately injects real-world noise
(missing salaries, inconsistent salary formats, missing locations,
duplicate rows) so the TRANSFORM stage has genuine cleaning work to do.

Swap this module out for a real extractor (Kaggle dataset loader,
API client, or Scrapy spider) without touching any downstream code —
the contract is simply "produce data/raw_jobs.csv with these columns".
"""

import random
import uuid
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
from faker import Faker

fake = Faker()
random.seed(42)
Faker.seed(42)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATA_DIR.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# Reference data used to build realistic postings
# ---------------------------------------------------------------------------

JOB_TITLES = {
    "Data Analyst": [
        "Data Analyst", "Junior Data Analyst", "Senior Data Analyst",
        "Business Data Analyst", "Marketing Data Analyst",
    ],
    "Data Engineer": [
        "Data Engineer", "Senior Data Engineer", "Big Data Engineer",
        "Cloud Data Engineer", "ETL Developer",
    ],
    "Data Scientist": [
        "Data Scientist", "Senior Data Scientist", "Machine Learning Scientist",
        "Applied Data Scientist", "Junior Data Scientist",
    ],
    "Software Engineer": [
        "Software Engineer", "Backend Developer", "Full Stack Developer",
        "Senior Software Engineer", "Software Development Engineer",
    ],
    "Other": [
        "Product Manager", "IT Support Specialist", "QA Engineer",
        "Business Intelligence Consultant", "Technical Writer",
    ],
}

SKILLS_BY_ROLE = {
    "Data Analyst": ["SQL", "Excel", "Power BI", "Tableau", "Python", "Statistics"],
    "Data Engineer": ["Python", "SQL", "Spark", "AWS", "Airflow", "Docker", "Kafka", "ETL"],
    "Data Scientist": ["Python", "Machine Learning", "SQL", "Deep Learning", "NLP", "TensorFlow", "Statistics"],
    "Software Engineer": ["Java", "Python", "Git", "Docker", "Kubernetes", "SQL", "Linux"],
    "Other": ["Excel", "Communication", "Project Management", "SQL"],
}

EXPERIENCE_PHRASES = {
    "Junior": ["entry level position", "0-2 years of experience", "recent graduates welcome", "junior role"],
    "Mid": ["2-5 years of experience", "mid-level position", "solid hands-on experience required"],
    "Senior": ["5+ years of experience", "senior role", "extensive experience leading projects", "10+ years"],
}

INDUSTRIES = [
    "Information Technology", "Finance & Banking", "Healthcare", "E-Commerce",
    "Telecommunications", "Manufacturing", "Education", "Retail", "Consulting",
    "Insurance", "Media & Entertainment", "Logistics",
]

LOCATIONS = [
    "New York, NY", "San Francisco, CA", "Austin, TX", "Seattle, WA",
    "Chicago, IL", "Boston, MA", "Remote", "London, UK", "Berlin, Germany",
    "Toronto, Canada", "Bangalore, India", "Colombo, Sri Lanka", "Dublin, Ireland",
    None,  # simulate missing location
]

SALARY_FORMATS = [
    lambda lo, hi: f"${lo:,} - ${hi:,}",
    lambda lo, hi: f"${lo // 1000}K-${hi // 1000}K",
    lambda lo, hi: f"{lo} to {hi} USD",
    lambda lo, hi: f"${lo:,}",
    lambda lo, hi: None,  # simulate missing salary
]


def _build_description(role: str, level: str, skills: list[str]) -> str:
    """Compose a realistic multi-sentence job description."""
    exp_phrase = random.choice(EXPERIENCE_PHRASES[level])
    skill_text = ", ".join(skills)
    templates = [
        f"We are looking for a {role} to join our growing team. "
        f"The ideal candidate has {exp_phrase} and is proficient in {skill_text}. "
        f"You will work closely with cross-functional stakeholders to deliver data-driven solutions.",

        f"Our company is hiring a {role} with {exp_phrase}. "
        f"Required skills include {skill_text}. Strong communication and problem-solving skills are a plus.",

        f"As a {role}, you will design, build and maintain scalable systems. "
        f"Requirements: {exp_phrase}, hands-on knowledge of {skill_text}, and a passion for solving business problems.",
    ]
    return random.choice(templates)


def generate_jobs(n: int = 1200) -> pd.DataFrame:
    rows = []
    start_date = datetime(2024, 1, 1)

    for _ in range(n):
        role = random.choice(list(JOB_TITLES.keys()))
        title = random.choice(JOB_TITLES[role])
        level = random.choice(list(EXPERIENCE_PHRASES.keys()))
        skills = random.sample(SKILLS_BY_ROLE[role], k=min(len(SKILLS_BY_ROLE[role]), random.randint(2, 5)))

        base = {"Junior": 45000, "Mid": 75000, "Senior": 110000}[level]
        lo = base + random.randint(-5000, 5000)
        hi = lo + random.randint(10000, 30000)
        salary_fmt = random.choice(SALARY_FORMATS)
        salary = salary_fmt(lo, hi)

        posted_date = start_date + timedelta(days=random.randint(0, 540))

        rows.append({
            "job_id": str(uuid.uuid4())[:8],
            "job_title": title,
            "company": fake.company(),
            "location": random.choice(LOCATIONS),
            "salary": salary,
            "job_description": _build_description(title, level, skills),
            "industry": random.choice(INDUSTRIES),
            "posted_date": posted_date.strftime("%Y-%m-%d"),
        })

    df = pd.DataFrame(rows)

    # Inject a bit of real-world messiness: duplicates + blank descriptions
    dupes = df.sample(frac=0.02, random_state=1)
    df = pd.concat([df, dupes], ignore_index=True)
    blank_idx = df.sample(frac=0.01, random_state=2).index
    df.loc[blank_idx, "job_description"] = None

    return df


def run(n: int = 1200, out_path: Path = DATA_DIR / "raw_jobs.csv") -> Path:
    df = generate_jobs(n)
    df.to_csv(out_path, index=False)
    print(f"[EXTRACT] Generated {len(df):,} raw job postings -> {out_path}")
    return out_path


if __name__ == "__main__":
    run()

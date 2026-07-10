import os
import random
from datetime import datetime, timedelta
import pandas as pd

os.makedirs("data", exist_ok=True)

# 1. Geographic Market Configurations
MARKET_CONFIGS = {
    "Colombo, Sri Lanka": {
        "currency": "LKR", 
        "base_monthly": 160000, 
        "spread_monthly": 50000,
        "is_monthly": True,
        "usd_rate": 0.0033 # 1 LKR to USD
    },
    "Bangalore, India": {
        "currency": "INR", 
        "base_monthly": 75000, 
        "spread_monthly": 20000,
        "is_monthly": True,
        "usd_rate": 0.012 
    },
    "Austin, TX": {
        "currency": "USD", 
        "base_monthly": 7500, 
        "spread_monthly": 1800,
        "is_monthly": False,
        "usd_rate": 1.0
    },
    "Boston, MA": {
        "currency": "USD", 
        "base_monthly": 8000, 
        "spread_monthly": 2200,
        "is_monthly": False,
        "usd_rate": 1.0
    },
    "Chicago, IL": {
        "currency": "USD", 
        "base_monthly": 7000, 
        "spread_monthly": 1500,
        "is_monthly": False,
        "usd_rate": 1.0
    },
    "London, UK": {
        "currency": "GBP", 
        "base_monthly": 4200, 
        "spread_monthly": 1000,
        "is_monthly": False,
        "usd_rate": 1.28
    },
    "Berlin, Germany": {
        "currency": "EUR", 
        "base_monthly": 4800, 
        "spread_monthly": 900,
        "is_monthly": False,
        "usd_rate": 1.09
    },
    "Dublin, Ireland": {
        "currency": "EUR", 
        "base_monthly": 5000, 
        "spread_monthly": 1100,
        "is_monthly": False,
        "usd_rate": 1.09
    }
}

ROLE_MULTIPLIERS = {
    "Data Analyst": 0.85,
    "Data Engineer": 1.15,
    "Machine Learning Engineer": 1.35,
    "Software Engineer": 1.10
}

EXP_MULTIPLIERS = {
    "Junior": 0.60,
    "Mid": 1.00,
    "Senior": 1.50
}

# 2. Completely Anonymous Corporate Nomenclature
COMPANY_PREFIXES = ["Apex", "Vertex", "Quantum", "CloudScale", "Core", "Nexus", "Elevate", "Integra", "Nova", "Synapse", "Aether", "Meridian"]
COMPANY_SUFFIXES = ["Solutions", "Technologies", "Analytics", "Systems", "Labs", "Digital", "Software", "Consulting"]
INDUSTRIES = ["Finance", "Healthcare", "E-commerce", "Telecommunications", "Logistics", "Cybersecurity"]

SKILLS_POOL = {
    "Data Analyst": ["SQL", "Excel", "Power BI", "Tableau", "Python"],
    "Data Engineer": ["Python", "SQL", "Spark", "Docker", "AWS"],
    "Machine Learning Engineer": ["Python", "Machine Learning", "PyTorch", "Docker", "SQL"],
    "Software Engineer": ["JavaScript", "Node.js", "Python", "SQL", "Docker"]
}

# Generate an explicit corporate pool to create realistic matching proportions (breaks 1:1 ratio)
company_pool = [f"{random.choice(COMPANY_PREFIXES)} {random.choice(COMPANY_SUFFIXES)}" for _ in range(75)]

records = []
start_date = datetime(2026, 1, 1)

for i in range(1, 1201):
    job_id = f"JOB_{i:04d}"
    location = random.choice(list(MARKET_CONFIGS.keys()))
    role = random.choice(list(ROLE_MULTIPLIERS.keys()))
    exp = random.choice(list(EXP_MULTIPLIERS.keys()))
    
    market = MARKET_CONFIGS[location]
    company = random.choice(company_pool)
    industry = random.choice(INDUSTRIES)
    job_title = f"{exp} {role}"
    
    # Base calculation in local monthly values
    base = market["base_monthly"] * ROLE_MULTIPLIERS[role] * EXP_MULTIPLIERS[exp]
    variance = random.randint(-int(market["spread_monthly"] * 0.4), int(market["spread_monthly"] * 0.6))
    
    min_local = round(base + variance, -3) if market["currency"] in ["LKR", "INR"] else round(base + variance, -2)
    max_local = round(min_local * random.uniform(1.18, 1.28), -3) if market["currency"] in ["LKR", "INR"] else round(min_local * random.uniform(1.18, 1.28), -2)
    
    # 3. Handle Formatting Logic for Raw Visuals vs DB Engineering Values
    if market["is_monthly"]:
        # South Asian standard: Monthly representation tags
        salary_raw = f"{market['currency']} {int(min_local):,} - {market['currency']} {int(max_local):,} /mo"
        # Standardize calculation variables into global USD Annual scalar base
        min_usd = (min_local * 12) * market["usd_rate"]
        max_usd = (max_local * 12) * market["usd_rate"]
    else:
        # Annualized Western representation tags
        min_annual = min_local * 12
        max_annual = max_local * 12
        sym = "$" if market["currency"] == "USD" else f"{market['currency']} "
        salary_raw = f"{sym}{int(min_annual):,} - {sym}{int(max_annual):,}"
        min_usd = min_annual * market["usd_rate"]
        max_usd = max_annual * market["usd_rate"]
        
    avg_usd = (min_usd + max_usd) / 2
    
    # Skill string compilation
    assigned_skills = random.sample(SKILLS_POOL[role], k=random.randint(3, len(SKILLS_POOL[role])))
    primary_skill = assigned_skills[0]
    extracted_skills_str = "|".join(assigned_skills)
    skill_count = len(assigned_skills)
    
    days_offset = random.randint(0, 180)
    posted_date = (start_date + timedelta(days=days_offset)).strftime("%Y-%m-%d")
    
    records.append({
        "job_id": job_id, "job_title": job_title, "job_role": role, "company": company,
        "location": location, "industry": industry, "salary": salary_raw,
        "min_salary": round(min_usd), "max_salary": round(max_usd), "avg_salary": round(avg_usd),
        "experience_level": exp, "primary_skill": primary_skill, "skill_count": skill_count,
        "job_description": f"Excellent opportunity for a {job_title} within our {industry} group.",
        "posted_date": posted_date, "extracted_skills": extracted_skills_str
    })

df = pd.DataFrame(records)
df.to_csv("data/processed_jobs.csv", index=False)
print("Dataset compiled with realistic regional constraints in 'data/processed_jobs.csv'")
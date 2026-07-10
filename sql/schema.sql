-- ===========================================================================
-- Smart Job Market Data Pipeline — Database Schema
-- Target: PostgreSQL (MySQL-compatible notes included where syntax differs)
-- ===========================================================================

DROP TABLE IF EXISTS job_skills;
DROP TABLE IF EXISTS jobs;

-- ---------------------------------------------------------------------------
-- Core fact table: one row per cleaned job posting
-- ---------------------------------------------------------------------------
CREATE TABLE jobs (
    job_id            VARCHAR(16)     PRIMARY KEY,
    job_title         VARCHAR(150)    NOT NULL,
    job_role          VARCHAR(50)     NOT NULL,       -- Data Analyst / Data Engineer / Data Scientist / Software Engineer / Other
    company           VARCHAR(200)    NOT NULL,
    location          VARCHAR(150),
    industry          VARCHAR(100),
    salary_raw        VARCHAR(100),                   -- original messy string, kept for audit
    min_salary         NUMERIC(12, 2),
    max_salary         NUMERIC(12, 2),
    avg_salary         NUMERIC(12, 2),
    experience_level  VARCHAR(20),                    -- Junior / Mid / Senior / Unspecified
    primary_skill     VARCHAR(50),
    skill_count       INTEGER         DEFAULT 0,
    job_description   TEXT,
    posted_date       DATE,
    loaded_at         TIMESTAMP       DEFAULT CURRENT_TIMESTAMP
);

-- ---------------------------------------------------------------------------
-- Normalized skill table: one row per (job, skill) pair.
-- This "explodes" the extracted_skills list so we can run clean
-- GROUP BY skill analytics without parsing strings in SQL.
-- ---------------------------------------------------------------------------
CREATE TABLE job_skills (
    id       SERIAL PRIMARY KEY,          -- MySQL: INT AUTO_INCREMENT PRIMARY KEY
    job_id   VARCHAR(16) NOT NULL REFERENCES jobs(job_id) ON DELETE CASCADE,
    skill    VARCHAR(50) NOT NULL
);

-- ---------------------------------------------------------------------------
-- Indexes to keep analytics queries fast at scale
-- ---------------------------------------------------------------------------
CREATE INDEX idx_jobs_role        ON jobs (job_role);
CREATE INDEX idx_jobs_location    ON jobs (location);
CREATE INDEX idx_jobs_company     ON jobs (company);
CREATE INDEX idx_jobs_posted_date ON jobs (posted_date);
CREATE INDEX idx_job_skills_skill ON job_skills (skill);
CREATE INDEX idx_job_skills_jobid ON job_skills (job_id);

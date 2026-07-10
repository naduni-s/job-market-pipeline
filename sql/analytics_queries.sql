-- ===========================================================================
-- Smart Job Market Data Pipeline — Analytics Queries
-- Run against the `jobs` + `job_skills` tables created by schema.sql
-- ===========================================================================

-- ---------------------------------------------------------------------------
-- 1. Top 10 most in-demand skills
-- ---------------------------------------------------------------------------
SELECT
    skill,
    COUNT(*) AS demand_count
FROM job_skills
GROUP BY skill
ORDER BY demand_count DESC
LIMIT 10;


-- ---------------------------------------------------------------------------
-- 2. Average salary per job role
-- ---------------------------------------------------------------------------
SELECT
    job_role,
    ROUND(AVG(avg_salary), 0)  AS avg_salary,
    ROUND(MIN(min_salary), 0) AS min_salary,
    ROUND(MAX(max_salary), 0) AS max_salary,
    COUNT(*)                  AS job_count
FROM jobs
WHERE avg_salary IS NOT NULL
GROUP BY job_role
ORDER BY avg_salary DESC;


-- ---------------------------------------------------------------------------
-- 3. Salary distribution by skill (which skills pay the most on average)
-- ---------------------------------------------------------------------------
SELECT
    js.skill,
    ROUND(AVG(j.avg_salary), 0) AS avg_salary,
    ROUND(MIN(j.avg_salary), 0) AS min_salary,
    ROUND(MAX(j.avg_salary), 0) AS max_salary,
    COUNT(*)                    AS postings_with_skill
FROM job_skills js
JOIN jobs j ON j.job_id = js.job_id
WHERE j.avg_salary IS NOT NULL
GROUP BY js.skill
ORDER BY avg_salary DESC
LIMIT 15;


-- ---------------------------------------------------------------------------
-- 4. Most active hiring companies
-- ---------------------------------------------------------------------------
SELECT
    company,
    COUNT(*) AS open_roles
FROM jobs
GROUP BY company
ORDER BY open_roles DESC
LIMIT 10;


-- ---------------------------------------------------------------------------
-- 5. Location-wise demand for data roles
--    (Data Analyst / Data Engineer / Data Scientist only)
-- ---------------------------------------------------------------------------
SELECT
    location,
    job_role,
    COUNT(*) AS postings
FROM jobs
WHERE job_role IN ('Data Analyst', 'Data Engineer', 'Data Scientist')
GROUP BY location, job_role
ORDER BY postings DESC
LIMIT 20;


-- ---------------------------------------------------------------------------
-- 6. Bonus: experience-level breakdown per role
-- ---------------------------------------------------------------------------
SELECT
    job_role,
    experience_level,
    COUNT(*) AS postings,
    ROUND(AVG(avg_salary), 0) AS avg_salary
FROM jobs
GROUP BY job_role, experience_level
ORDER BY job_role, experience_level;


-- ---------------------------------------------------------------------------
-- 7. Bonus: hiring trend over time (monthly postings volume)
-- ---------------------------------------------------------------------------
SELECT
    DATE_TRUNC('month', posted_date) AS month,   -- MySQL: DATE_FORMAT(posted_date, '%Y-%m-01')
    job_role,
    COUNT(*) AS postings
FROM jobs
GROUP BY 1, job_role
ORDER BY 1, job_role;

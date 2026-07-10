"""
analytics/spark_analytics.py
------------------------------
Optional PySpark version of the analytics layer.

Why include this?
------------------
The pandas/SQL pipeline is perfectly fine at the scale of a few thousand
rows. This module demonstrates the SAME analytics expressed with
PySpark's DataFrame API, showing the skillset needed once a dataset
grows into the millions of rows and no longer fits comfortably in
memory / a single-node SQL database.

Run:
    pip install pyspark
    python analytics/spark_analytics.py
"""

from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

ROOT = Path(__file__).resolve().parent.parent
PROCESSED_CSV = ROOT / "data" / "processed_jobs.csv"
OUT_DIR = ROOT / "data" / "spark_output"


def get_spark():
    return (
        SparkSession.builder
        .appName("SmartJobMarketPipeline")
        .master("local[*]")
        .getOrCreate()
    )


def main():
    spark = get_spark()

    df = spark.read.csv(str(PROCESSED_CSV), header=True, inferSchema=True)

    # extracted_skills was stored pipe-delimited in the CSV -> explode to rows
    skills_df = (
        df.withColumn("skill", F.explode(F.split(F.col("extracted_skills"), r"\|")))
          .filter(F.col("skill") != "")
    )

    print("\n=== Top 10 Most Demanded Skills (Spark) ===")
    top_skills = (
        skills_df.groupBy("skill")
        .agg(F.count("*").alias("demand_count"))
        .orderBy(F.desc("demand_count"))
        .limit(10)
    )
    top_skills.show(truncate=False)

    print("\n=== Average Salary per Role (Spark) ===")
    avg_salary_role = (
        df.filter(F.col("avg_salary").isNotNull())
        .groupBy("job_role")
        .agg(
            F.round(F.avg("avg_salary"), 0).alias("avg_salary"),
            F.round(F.min("min_salary"), 0).alias("min_salary"),
            F.round(F.max("max_salary"), 0).alias("max_salary"),
            F.count("*").alias("job_count"),
        )
        .orderBy(F.desc("avg_salary"))
    )
    avg_salary_role.show(truncate=False)

    print("\n=== Salary Distribution by Skill (Spark) ===")
    salary_by_skill = (
        skills_df.filter(F.col("avg_salary").isNotNull())
        .groupBy("skill")
        .agg(
            F.round(F.avg("avg_salary"), 0).alias("avg_salary"),
            F.count("*").alias("postings_with_skill"),
        )
        .orderBy(F.desc("avg_salary"))
        .limit(15)
    )
    salary_by_skill.show(truncate=False)

    print("\n=== Most Hiring Companies (Spark) ===")
    top_companies = (
        df.groupBy("company")
        .agg(F.count("*").alias("open_roles"))
        .orderBy(F.desc("open_roles"))
        .limit(10)
    )
    top_companies.show(truncate=False)

    print("\n=== Location-wise Demand for Data Roles (Spark) ===")
    location_demand = (
        df.filter(F.col("job_role").isin("Data Analyst", "Data Engineer", "Data Scientist"))
        .groupBy("location", "job_role")
        .agg(F.count("*").alias("postings"))
        .orderBy(F.desc("postings"))
        .limit(20)
    )
    location_demand.show(truncate=False)

    # Persist outputs as CSV (Spark writes a directory of part files)
    OUT_DIR.mkdir(exist_ok=True, parents=True)
    top_skills.coalesce(1).write.mode("overwrite").option("header", True).csv(str(OUT_DIR / "top_10_skills"))
    avg_salary_role.coalesce(1).write.mode("overwrite").option("header", True).csv(str(OUT_DIR / "avg_salary_per_role"))

    spark.stop()


if __name__ == "__main__":
    main()

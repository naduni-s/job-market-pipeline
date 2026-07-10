"""
main.py
--------
Orchestrates the full Smart Job Market Data Pipeline end-to-end:

    EXTRACT -> TRANSFORM -> LOAD -> ANALYTICS

Usage:
    python main.py                # run full pipeline (SQLite by default)
    python main.py --n 3000       # generate 3000 synthetic postings
    DATABASE_URL=postgresql+psycopg2://user:pass@host/db python main.py
"""

import argparse
import time
from pathlib import Path

from extract.generate_data import run as extract_run
from transform.transform import run as transform_run
from load.load_to_db import run as load_run
from analytics.run_analytics import run as analytics_run

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description="Smart Job Market Data Pipeline")
    parser.add_argument("--n", type=int, default=1200, help="Number of synthetic job postings to generate")
    parser.add_argument("--skip-extract", action="store_true", help="Reuse existing data/raw_jobs.csv")
    args = parser.parse_args()

    t0 = time.time()
    print("=" * 70)
    print("SMART JOB MARKET DATA PIPELINE — Skill Demand Tracker")
    print("=" * 70)

    if not args.skip_extract:
        print("\n[STAGE 1/4] EXTRACT")
        extract_run(n=args.n)
    else:
        print("\n[STAGE 1/4] EXTRACT — skipped (using existing raw_jobs.csv)")

    print("\n[STAGE 2/4] TRANSFORM")
    transform_run()

    print("\n[STAGE 3/4] LOAD")
    load_run()

    print("\n[STAGE 4/4] ANALYTICS")
    analytics_run()

    elapsed = time.time() - t0
    print("\n" + "=" * 70)
    print(f"PIPELINE COMPLETE in {elapsed:.1f}s")
    print("Next step: streamlit run dashboard/app.py")
    print("=" * 70)


if __name__ == "__main__":
    main()

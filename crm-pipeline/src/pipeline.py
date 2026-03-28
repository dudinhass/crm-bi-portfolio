"""
CRM Pipeline Orchestrator
Entry point: Extract → Transform → Load
"""

import asyncio
import logging
import sys
from pathlib import Path

from extractor import run_extraction
from transformer import summary_stats, transform
from database import DEFAULT_DB_PATH, initialize_schema, load_dataframe

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("/app/data/pipeline.log", mode="a"),
    ],
)
logger = logging.getLogger("pipeline")


async def run_pipeline(db_path: Path = DEFAULT_DB_PATH) -> dict:
    """
    Full ETL pipeline:
    1. Extract data from CRM via Playwright
    2. Transform & enrich with business rules
    3. Load into SQLite star schema
    """
    logger.info("=" * 60)
    logger.info("CRM PIPELINE STARTED")
    logger.info("=" * 60)

    # --- EXTRACT ---
    logger.info("[1/3] EXTRACT: Connecting to CRM...")
    raw_data = await run_extraction()
    logger.info(f"[1/3] EXTRACT: {len(raw_data)} raw records retrieved.")

    # --- TRANSFORM ---
    logger.info("[2/3] TRANSFORM: Applying business rules...")
    df = transform(raw_data)
    stats = summary_stats(df)
    logger.info(f"[2/3] TRANSFORM: Summary → {stats}")

    # --- LOAD ---
    logger.info("[3/3] LOAD: Persisting to SQLite...")
    initialize_schema(db_path)
    count = load_dataframe(df, db_path)
    logger.info(f"[3/3] LOAD: {count} records persisted to {db_path}")

    logger.info("=" * 60)
    logger.info("PIPELINE COMPLETED SUCCESSFULLY")
    logger.info("=" * 60)

    return {"records_processed": count, **stats}


if __name__ == "__main__":
    result = asyncio.run(run_pipeline())
    print("\n✅ Pipeline Summary:")
    for k, v in result.items():
        print(f"   {k}: {v}")

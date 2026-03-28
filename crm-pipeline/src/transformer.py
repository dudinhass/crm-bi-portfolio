"""
CRM Data Transformer
Cleans raw CRM data and applies business rules (commission calculation, KPIs).
"""

import logging
from datetime import datetime

import pandas as pd

logger = logging.getLogger("crm_transformer")

# Business rules
COMMISSION_RATES = {
    "Fechado": 0.05,      # 5% on closed deals
    "Em Negociação": 0.01, # 1% on deals in negotiation (pipeline incentive)
    "Perdido": 0.00,       # No commission on lost deals
}

STATUS_NORMALIZED = {
    "fechado": "Fechado",
    "em negociação": "Em Negociação",
    "perdido": "Perdido",
    "ganho": "Fechado",
}


def transform(raw_records: list[dict]) -> pd.DataFrame:
    """
    Apply full transformation pipeline to raw CRM records.

    Steps:
    1. Cast and validate types
    2. Normalize categorical fields
    3. Remove duplicates
    4. Calculate derived business metrics
    5. Add metadata columns
    """
    if not raw_records:
        logger.warning("No records to transform.")
        return pd.DataFrame()

    df = pd.DataFrame(raw_records)
    logger.info(f"Starting transformation for {len(df)} records.")

    # --- Step 1: Type casting ---
    df["id"] = pd.to_numeric(df["id"], errors="coerce").astype("Int64")
    df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
    df["data"] = pd.to_datetime(df["data"], errors="coerce")

    # --- Step 2: Normalize text fields ---
    df["status"] = (
        df["status"]
        .str.strip()
        .str.lower()
        .map(STATUS_NORMALIZED)
        .fillna("Desconhecido")
    )
    df["vendedor"] = df["vendedor"].str.strip().str.title()
    df["cliente"] = df["cliente"].str.strip()
    df["produto"] = df["produto"].str.strip()

    # --- Step 3: Drop invalid rows ---
    before = len(df)
    df.dropna(subset=["id", "valor", "data", "vendedor", "status"], inplace=True)
    df.drop_duplicates(subset=["id"], inplace=True)
    logger.info(f"Dropped {before - len(df)} invalid/duplicate rows.")

    # --- Step 4: Derived business metrics ---
    df["comissao_pct"] = df["status"].map(COMMISSION_RATES).fillna(0.0)
    df["comissao_valor"] = (df["valor"] * df["comissao_pct"]).round(2)

    df["mes"] = df["data"].dt.to_period("M").astype(str)
    df["trimestre"] = df["data"].dt.to_period("Q").astype(str)
    df["ano"] = df["data"].dt.year

    df["faixa_valor"] = pd.cut(
        df["valor"],
        bins=[0, 5000, 15000, 30000, float("inf")],
        labels=["Pequeno", "Médio", "Grande", "Enterprise"],
        right=True,
    )

    # --- Step 5: Metadata ---
    df["extracted_at"] = datetime.utcnow().isoformat()

    logger.info(f"Transformation complete. {len(df)} clean records ready.")
    return df


def summary_stats(df: pd.DataFrame) -> dict:
    """Generate quick summary statistics for logging/validation."""
    if df.empty:
        return {}

    closed = df[df["status"] == "Fechado"]
    return {
        "total_records": len(df),
        "total_revenue": round(df[df["status"] == "Fechado"]["valor"].sum(), 2),
        "total_commission": round(df["comissao_valor"].sum(), 2),
        "conversion_rate": round(len(closed) / len(df) * 100, 1),
        "avg_ticket": round(closed["valor"].mean(), 2) if not closed.empty else 0,
        "top_seller": df[df["status"] == "Fechado"]
        .groupby("vendedor")["valor"]
        .sum()
        .idxmax()
        if not closed.empty
        else "N/A",
    }

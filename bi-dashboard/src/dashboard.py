"""
CRM Business Intelligence Dashboard
Streamlit app that queries the SQLite database and displays decision-oriented KPIs.
"""

import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import os
import streamlit as st

DB_PATH = Path("/app/data/crm_pipeline.db")

if not DB_PATH.exists():
    st.error(f"❌ Database not found at {DB_PATH}. Run the pipeline first.")
    st.stop()

# ── Config ──────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="CRM Analytics | BI Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_PATH = Path("/app/data/crm_pipeline.db")


# ── Data Layer ───────────────────────────────────────────────────────────────
@st.cache_data(ttl=60)
def load_query(sql: str) -> pd.DataFrame:
    """Execute a SQL query and return results as a DataFrame."""
    if not DB_PATH.exists():
        st.error(f"❌ Database not found at `{DB_PATH}`. Run the pipeline first.")
        st.stop()
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query(sql, conn)


def load_all_data() -> dict[str, pd.DataFrame]:
    return {
        "facts": load_query("""
            SELECT f.*, v.nome AS vendedor, p.nome AS produto_nome
            FROM fato_negociacoes f
            JOIN dim_vendedores v ON f.vendedor_id = v.id
            JOIN dim_produtos p   ON f.produto_id  = p.id
        """),
        "ticket_medio": load_query("""
            WITH fechados AS (
                SELECT v.nome AS vendedor,
                       COUNT(*) AS total_neg, SUM(f.valor) AS fat_total,
                       ROUND(AVG(f.valor), 2) AS ticket_medio,
                       SUM(f.comissao_valor)  AS comissao_total
                FROM fato_negociacoes f
                JOIN dim_vendedores v ON f.vendedor_id = v.id
                WHERE f.status = 'Fechado' GROUP BY v.nome
            ),
            geral AS (SELECT ROUND(AVG(valor),2) AS avg_global FROM fato_negociacoes WHERE status='Fechado')
            SELECT *, ROUND(ticket_medio - avg_global, 2) AS delta_vs_media
            FROM fechados, geral ORDER BY ticket_medio DESC
        """),
        "conversao": load_query("""
            SELECT v.nome AS vendedor, f.mes,
                   COUNT(*) AS total,
                   SUM(CASE WHEN f.status='Fechado' THEN 1 ELSE 0 END) AS fechados,
                   SUM(CASE WHEN f.status='Perdido' THEN 1 ELSE 0 END) AS perdidos,
                   ROUND(CAST(SUM(CASE WHEN f.status='Fechado' THEN 1 ELSE 0 END) AS REAL)/COUNT(*)*100,1) AS taxa_pct
            FROM fato_negociacoes f
            JOIN dim_vendedores v ON f.vendedor_id = v.id
            GROUP BY v.nome, f.mes ORDER BY f.mes
        """),
        "forecast": load_query("""
            WITH hist AS (
                SELECT v.nome AS vendedor,
                       ROUND(CAST(SUM(CASE WHEN f.status='Fechado' THEN 1 ELSE 0 END) AS REAL)/COUNT(*)*100,1) AS taxa_conv
                FROM fato_negociacoes f JOIN dim_vendedores v ON f.vendedor_id=v.id GROUP BY v.nome
            ),
            pipe AS (
                SELECT v.nome AS vendedor, SUM(f.valor) AS valor_pipeline
                FROM fato_negociacoes f JOIN dim_vendedores v ON f.vendedor_id=v.id
                WHERE f.status='Em Negociação' GROUP BY v.nome
            ),
            conf AS (
                SELECT v.nome AS vendedor, SUM(f.valor) AS receita_fechada
                FROM fato_negociacoes f JOIN dim_vendedores v ON f.vendedor_id=v.id
                WHERE f.status='Fechado' GROUP BY v.nome
            )
            SELECT h.vendedor,
                   COALESCE(c.receita_fechada,0) AS receita_confirmada,
                   COALESCE(p.valor_pipeline,0) AS valor_pipeline,
                   h.taxa_conv AS prob_conversao_pct,
                   ROUND(COALESCE(p.valor_pipeline,0)*(h.taxa_conv/100),2) AS receita_prevista,
                   ROUND(COALESCE(c.receita_fechada,0)+COALESCE(p.valor_pipeline,0)*(h.taxa_conv/100),2) AS projecao_total
            FROM hist h LEFT JOIN pipe p ON h.vendedor=p.vendedor LEFT JOIN conf c ON h.vendedor=c.vendedor
            ORDER BY projecao_total DESC
        """),
    }


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/combo-chart.png", width=60)
    st.title("CRM Analytics")
    st.caption("Business Intelligence Dashboard")
    st.divider()

    data = load_all_data()
    facts = data["facts"]

    vendedores = ["Todos"] + sorted(facts["vendedor"].unique().tolist())
    sel_vendedor = st.selectbox("👤 Filtrar Vendedor", vendedores)

    meses = ["Todos"] + sorted(facts["mes"].dropna().unique().tolist())
    sel_mes = st.selectbox("📅 Filtrar Mês", meses)

    st.divider()
    st.caption(f"🔄 Dados atualizados a cada 60s")
    if st.button("🔃 Recarregar Dados"):
        st.cache_data.clear()
        st.rerun()

# ── Apply Filters ─────────────────────────────────────────────────────────────
df = facts.copy()
if sel_vendedor != "Todos":
    df = df[df["vendedor"] == sel_vendedor]
if sel_mes != "Todos":
    df = df[df["mes"] == sel_mes]

fechados = df[df["status"] == "Fechado"]

# ── Header ────────────────────────────────────────────────────────────────────
st.title("📊 CRM — Business Intelligence Dashboard")
st.caption("Decisões baseadas em dados | Data-Driven Sales Performance")
st.divider()

# ── KPI Row ───────────────────────────────────────────────────────────────────
k1, k2, k3, k4, k5 = st.columns(5)

k1.metric(
    "💰 Faturamento",
    f"R$ {fechados['valor'].sum():,.0f}",
    help="Total de negócios fechados"
)
k2.metric(
    "🎯 Taxa de Conversão",
    f"{len(fechados)/len(df)*100:.1f}%" if len(df) > 0 else "0%",
    help="Fechados / Total de oportunidades"
)
k3.metric(
    "🏷️ Ticket Médio",
    f"R$ {fechados['valor'].mean():,.0f}" if not fechados.empty else "R$ 0",
    help="Valor médio dos negócios fechados"
)
k4.metric(
    "📋 Oportunidades",
    len(df),
    help="Total de oportunidades no período"
)
k5.metric(
    "💼 Comissões",
    f"R$ {df['comissao_valor'].sum():,.0f}",
    help="Total de comissões geradas"
)

st.divider()

# ── Charts Row 1 ──────────────────────────────────────────────────────────────
col1, col2 = st.columns([1.2, 0.8])

with col1:
    st.subheader("🏆 Ticket Médio & Faturamento por Vendedor")
    tm = data["ticket_medio"]
    if sel_vendedor != "Todos":
        tm = tm[tm["vendedor"] == sel_vendedor]

    fig = go.Figure()
    fig.add_bar(
        x=tm["vendedor"], y=tm["fat_total"],
        name="Faturamento Total", marker_color="#0068C9", opacity=0.85
    )
    fig.add_scatter(
        x=tm["vendedor"], y=tm["ticket_medio"],
        name="Ticket Médio", mode="markers+lines",
        marker=dict(size=12, color="#FF4B4B"), line=dict(dash="dash"),
        yaxis="y2"
    )
    fig.update_layout(
        yaxis=dict(title="Faturamento (R$)"),
        yaxis2=dict(title="Ticket Médio (R$)", overlaying="y", side="right"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        height=350, margin=dict(t=10),
    )
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.subheader("📦 Distribuição por Status")
    status_counts = df["status"].value_counts().reset_index()
    status_counts.columns = ["Status", "Quantidade"]
    colors = {"Fechado": "#00C49A", "Em Negociação": "#FFB347", "Perdido": "#FF4B4B", "Desconhecido": "#AAAAAA"}
    fig2 = px.pie(
        status_counts, values="Quantidade", names="Status",
        color="Status", color_discrete_map=colors,
        hole=0.45
    )
    fig2.update_layout(height=350, margin=dict(t=10))
    fig2.update_traces(textposition="inside", textinfo="percent+label")
    st.plotly_chart(fig2, use_container_width=True)

# ── Charts Row 2 ──────────────────────────────────────────────────────────────
col3, col4 = st.columns(2)

with col3:
    st.subheader("📈 Taxa de Conversão Mensal")
    conv = data["conversao"]
    if sel_vendedor != "Todos":
        conv = conv[conv["vendedor"] == sel_vendedor]

    fig3 = px.line(
        conv, x="mes", y="taxa_pct", color="vendedor",
        markers=True, labels={"taxa_pct": "Taxa (%)", "mes": "Mês"},
    )
    fig3.update_layout(height=320, margin=dict(t=10), yaxis=dict(range=[0, 105]))
    fig3.add_hline(y=conv["taxa_pct"].mean(), line_dash="dot",
                   annotation_text=f"Média: {conv['taxa_pct'].mean():.1f}%",
                   annotation_position="bottom right", line_color="gray")
    st.plotly_chart(fig3, use_container_width=True)

with col4:
    st.subheader("🔮 Previsão de Faturamento")
    fc = data["forecast"]
    if sel_vendedor != "Todos":
        fc = fc[fc["vendedor"] == sel_vendedor]

    fig4 = go.Figure()
    fig4.add_bar(x=fc["vendedor"], y=fc["receita_confirmada"],
                 name="Confirmado", marker_color="#00C49A")
    fig4.add_bar(x=fc["vendedor"], y=fc["receita_prevista"],
                 name="Projetado (pipeline)", marker_color="#FFB347",
                 opacity=0.8)
    fig4.update_layout(
        barmode="stack", height=320, margin=dict(t=10),
        yaxis_title="Receita (R$)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02)
    )
    st.plotly_chart(fig4, use_container_width=True)

# ── Table: Detail ─────────────────────────────────────────────────────────────
st.divider()
st.subheader("🔍 Projeção Detalhada por Vendedor")
fc_display = data["forecast"].copy()
for col in ["receita_confirmada", "valor_pipeline", "receita_prevista", "projecao_total"]:
    fc_display[col] = fc_display[col].apply(lambda x: f"R$ {x:,.2f}")
fc_display["prob_conversao_pct"] = fc_display["prob_conversao_pct"].apply(lambda x: f"{x:.1f}%")
st.dataframe(fc_display, use_container_width=True, hide_index=True)

st.divider()
st.caption("🔗 CRM Data-Extractor & BI Dashboard | Portfolio Project | Built with Python, Playwright, SQLite & Streamlit")

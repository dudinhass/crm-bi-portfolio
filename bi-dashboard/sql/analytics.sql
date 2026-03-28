-- ============================================================
-- CRM Analytics Queries — Business Intelligence Layer
-- Database: crm_pipeline.db (SQLite)
-- Author: Portfolio Project
-- ============================================================


-- ──────────────────────────────────────────────────────────
-- 1. TICKET MÉDIO POR VENDEDOR (Average Deal Size by Seller)
--    Filtrado apenas por negócios fechados.
--    Inclui ranking e comparação com a média geral.
-- ──────────────────────────────────────────────────────────
WITH vendas_fechadas AS (
    SELECT
        v.nome                          AS vendedor,
        COUNT(*)                        AS total_negociacoes,
        SUM(f.valor)                    AS faturamento_total,
        ROUND(AVG(f.valor), 2)          AS ticket_medio,
        SUM(f.comissao_valor)           AS comissao_total
    FROM fato_negociacoes f
    JOIN dim_vendedores v ON f.vendedor_id = v.id
    WHERE f.status = 'Fechado'
    GROUP BY v.nome
),
media_geral AS (
    SELECT ROUND(AVG(valor), 2) AS avg_global
    FROM fato_negociacoes
    WHERE status = 'Fechado'
)
SELECT
    vendedor,
    total_negociacoes,
    ROUND(faturamento_total, 2)                                      AS faturamento_total,
    ticket_medio,
    comissao_total,
    ROUND(ticket_medio - mg.avg_global, 2)                           AS delta_vs_media,
    CASE
        WHEN ticket_medio > mg.avg_global THEN '▲ Acima da média'
        WHEN ticket_medio < mg.avg_global THEN '▼ Abaixo da média'
        ELSE '= Na média'
    END                                                              AS performance,
    RANK() OVER (ORDER BY ticket_medio DESC)                         AS ranking_ticket,
    RANK() OVER (ORDER BY faturamento_total DESC)                    AS ranking_faturamento
FROM vendas_fechadas, media_geral mg
ORDER BY ticket_medio DESC;


-- ──────────────────────────────────────────────────────────
-- 2. TAXA DE CONVERSÃO POR VENDEDOR E POR MÊS
--    Mostra eficiência individual e tendência temporal.
-- ──────────────────────────────────────────────────────────
WITH pipeline AS (
    SELECT
        v.nome                                      AS vendedor,
        f.mes,
        COUNT(*)                                    AS total_oportunidades,
        SUM(CASE WHEN f.status = 'Fechado' THEN 1 ELSE 0 END)  AS fechados,
        SUM(CASE WHEN f.status = 'Perdido' THEN 1 ELSE 0 END)  AS perdidos,
        SUM(CASE WHEN f.status = 'Em Negociação' THEN 1 ELSE 0 END) AS em_andamento
    FROM fato_negociacoes f
    JOIN dim_vendedores v ON f.vendedor_id = v.id
    GROUP BY v.nome, f.mes
)
SELECT
    vendedor,
    mes,
    total_oportunidades,
    fechados,
    perdidos,
    em_andamento,
    ROUND(CAST(fechados AS REAL) / NULLIF(total_oportunidades, 0) * 100, 1) AS taxa_conversao_pct,
    ROUND(CAST(perdidos AS REAL) / NULLIF(total_oportunidades, 0) * 100, 1) AS taxa_perda_pct
FROM pipeline
ORDER BY mes, taxa_conversao_pct DESC;


-- ──────────────────────────────────────────────────────────
-- 3. PREVISÃO DE FATURAMENTO (Revenue Forecast)
--    Usa média móvel dos últimos 2 meses como base preditiva.
--    Lógica: deals em negociação têm probabilidade de conversão
--    baseada na taxa histórica de cada vendedor.
-- ──────────────────────────────────────────────────────────
WITH historico_vendedor AS (
    SELECT
        v.nome AS vendedor,
        ROUND(AVG(f.valor), 2) AS ticket_medio_historico,
        ROUND(
            CAST(SUM(CASE WHEN f.status = 'Fechado' THEN 1 ELSE 0 END) AS REAL)
            / NULLIF(COUNT(*), 0) * 100, 1
        )                      AS taxa_conversao_historica
    FROM fato_negociacoes f
    JOIN dim_vendedores v ON f.vendedor_id = v.id
    GROUP BY v.nome
),
pipeline_ativo AS (
    SELECT
        v.nome  AS vendedor,
        COUNT(*) AS oportunidades_ativas,
        SUM(f.valor) AS valor_pipeline
    FROM fato_negociacoes f
    JOIN dim_vendedores v ON f.vendedor_id = v.id
    WHERE f.status = 'Em Negociação'
    GROUP BY v.nome
),
receita_confirmada AS (
    SELECT
        v.nome   AS vendedor,
        SUM(f.valor) AS receita_fechada
    FROM fato_negociacoes f
    JOIN dim_vendedores v ON f.vendedor_id = v.id
    WHERE f.status = 'Fechado'
    GROUP BY v.nome
)
SELECT
    h.vendedor,
    COALESCE(r.receita_fechada, 0)                                      AS receita_confirmada,
    COALESCE(p.valor_pipeline, 0)                                       AS valor_em_pipeline,
    COALESCE(p.oportunidades_ativas, 0)                                 AS oportunidades_ativas,
    h.taxa_conversao_historica                                           AS prob_conversao_pct,
    ROUND(
        COALESCE(p.valor_pipeline, 0) * (h.taxa_conversao_historica / 100), 2
    )                                                                    AS receita_prevista_pipeline,
    ROUND(
        COALESCE(r.receita_fechada, 0)
        + COALESCE(p.valor_pipeline, 0) * (h.taxa_conversao_historica / 100), 2
    )                                                                    AS faturamento_total_projetado
FROM historico_vendedor h
LEFT JOIN pipeline_ativo p ON h.vendedor = p.vendedor
LEFT JOIN receita_confirmada r ON h.vendedor = r.vendedor
ORDER BY faturamento_total_projetado DESC;


-- ──────────────────────────────────────────────────────────
-- 4. BÔNUS: KPI SUMMARY — visão executiva em uma query só
-- ──────────────────────────────────────────────────────────
SELECT
    'Total de Oportunidades'  AS kpi, CAST(COUNT(*) AS TEXT)                        AS valor FROM fato_negociacoes
UNION ALL
SELECT 'Negócios Fechados',         CAST(SUM(CASE WHEN status='Fechado' THEN 1 ELSE 0 END) AS TEXT) FROM fato_negociacoes
UNION ALL
SELECT 'Faturamento Total (R$)',    CAST(ROUND(SUM(CASE WHEN status='Fechado' THEN valor ELSE 0 END), 2) AS TEXT) FROM fato_negociacoes
UNION ALL
SELECT 'Ticket Médio Geral (R$)',   CAST(ROUND(AVG(CASE WHEN status='Fechado' THEN valor END), 2) AS TEXT) FROM fato_negociacoes
UNION ALL
SELECT 'Taxa de Conversão (%)',     CAST(ROUND(CAST(SUM(CASE WHEN status='Fechado' THEN 1 ELSE 0 END) AS REAL)/COUNT(*)*100,1) AS TEXT) FROM fato_negociacoes
UNION ALL
SELECT 'Comissões Totais (R$)',     CAST(ROUND(SUM(comissao_valor), 2) AS TEXT) FROM fato_negociacoes
UNION ALL
SELECT 'Valor em Pipeline (R$)',    CAST(ROUND(SUM(CASE WHEN status='Em Negociação' THEN valor ELSE 0 END), 2) AS TEXT) FROM fato_negociacoes;

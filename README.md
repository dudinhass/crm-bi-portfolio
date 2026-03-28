# 📊 CRM Intelligence Platform — Automated Pipeline & BI Dashboard

> **Portfolio Profissional · Professional Portfolio**
> Python · Playwright · Pandas · SQLite · Streamlit · Docker

<div align="center">

[![CI](https://img.shields.io/badge/build-passing-brightgreen?style=flat-square&logo=github-actions)](https://github.com/dudinhass/crm-bi-portfolio/actions)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![Playwright](https://img.shields.io/badge/Playwright-1.44_official_image-45BA4B?style=flat-square&logo=playwright&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.35-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-star--schema-003B57?style=flat-square&logo=sqlite&logoColor=white)

**[🇧🇷 Português](#-português) · [🇬🇧 English](#-english)**

</div>

---

## 🇧🇷 Português

### 🎯 Problema de Negócio

Equipas comerciais B2B perdem entre **3 a 5 horas por semana** a consolidar dados do CRM manualmente em folhas de cálculo. O resultado são relatórios desatualizados, reuniões de pipeline baseadas em perceções subjetivas e decisões de alocação de recursos sem fundamento em dados.

**Este projeto elimina esse processo manual** e entrega, em tempo real, as respostas às perguntas que bloqueiam decisões críticas:

| Pergunta | Impacto na Decisão |
|----------|--------------------|
| Qual consultor tem o maior ticket médio? | Alocação estratégica de contas |
| A nossa taxa de conversão está a cair? | Deteção antecipada de problemas |
| Quanto vamos faturar com o pipeline ativo? | Planeamento de caixa e metas |

---

### 🏗️ Arquitetura do Sistema

```
┌───────────────────────────────────────────────────────────┐
│                  CONTAINER: crm-pipeline                  │
│                                                           │
│  [CRM Web UI]  →  [Playwright Extractor]  →  [Pandas]     │
│  (headless)        extractor.py             transformer.py│
│                                                   ↓       │
│                                           [SQLite DB]     │
│                                           database.py     │
│                                      (star schema + WAL)  │
└───────────────────────────┬───────────────────────────────┘
                            │  volume partilhado /app/data
┌───────────────────────────▼───────────────────────────────┐
│                  CONTAINER: bi-dashboard                  │
│                                                           │
│  [SQLite Views]  →  [Streamlit + Plotly]  →  Browser      │
│  analytics.sql      dashboard.py              :8501       │
└───────────────────────────────────────────────────────────┘
```

**Fluxo de dados:** O `crm-pipeline` extrai, transforma e persiste os dados. O `bi-dashboard` aguarda a conclusão do pipeline antes de arrancar (`depends_on: service_completed_successfully`), garantindo que o dashboard nunca serve dados em falta.

---

### 📁 Estrutura do Repositório

```
crm-bi-portfolio/
│
├── crm-pipeline/
│   ├── src/
│   │   ├── extractor.py      # Playwright async — extração headless do CRM
│   │   ├── transformer.py    # Pandas — limpeza, comissões, dimensões temporais
│   │   ├── database.py       # SQLite — star schema + WAL mode + audit log
│   │   └── pipeline.py       # Orquestrador ETL (entry point do container)
│   ├── Dockerfile            # Baseado na imagem oficial Microsoft Playwright
│   └── requirements.txt
│
├── bi-dashboard/
│   ├── src/
│   │   └── dashboard.py      # Streamlit — 5 KPIs + 4 gráficos + explorador
│   ├── sql/
│   │   └── analytics.sql     # CTEs + Window Functions (ticket médio, conversão, forecast)
│   ├── Dockerfile
│   └── requirements.txt
│
└── docker-compose.yml        # Orquestração completa — 1 comando, 2 serviços
```

---

### ⚙️ Stack Tecnológica

| Camada | Tecnologia | Decisão de Arquitetura |
|--------|-----------|----------------------|
| **Extração** | Playwright async (imagem oficial Microsoft) | Imagem `mcr.microsoft.com/playwright/python:v1.44.0-jammy` inclui Chromium, dependências de sistema e Python pré-configurados — elimina inconsistências de ambiente e reduz o Dockerfile a menos de 15 linhas |
| **Transformação** | Pandas 2.2 + NumPy | Pipeline em camadas: cast de tipos → normalização → deduplicação → métricas derivadas. Responsabilidades separadas da camada de persistência |
| **Persistência** | SQLite — star schema | `fato_negociacoes` + `dim_vendedores` + `dim_produtos` — modelo dimensional (OLAP) com WAL mode para leituras concorrentes sem bloqueio durante a escrita |
| **Analytics** | SQL puro — CTEs + Window Functions | Lógica de negócio na base de dados, não no código Python. `RANK() OVER`, `NULLIF`, subqueries correlacionadas para previsão probabilística |
| **Visualização** | Streamlit 1.35 + Plotly | Cache de query com TTL de 60 s; filtros dinâmicos por consultor e mês; dual-axis charts para comparação de métricas heterogéneas |
| **Infraestrutura** | Docker Compose | Volume partilhado `crm_data` entre os dois serviços simula padrão de data lake; `depends_on: service_completed_successfully` garante ordem de arranque determinística |

---

### 🚀 Como Executar

#### Pré-requisitos

| Ferramenta | Versão mínima | Verificar |
|------------|---------------|-----------|
| Docker Engine | ≥ 24.0 | `docker --version` |
| Docker Compose | ≥ 2.20 | `docker compose version` |

> **Nota:** Não é necessário instalar Python, Playwright, Chromium ou qualquer dependência de sistema no teu computador. A imagem oficial da Microsoft contém tudo. Basta ter o Docker.

#### ▶️ Arranque Completo (recomendado)

```bash
# 1. Clonar o repositório
git clone https://github.com/dudinhass/crm-bi-portfolio.git
cd crm-bi-portfolio

# 2. Construir e arrancar os dois serviços
docker compose up --build

# 3. Aceder ao dashboard (após o pipeline terminar — ~30 segundos)
open http://localhost:8501
```

O que acontece por ordem:
1. `crm-pipeline` arranca, executa a extração via Playwright headless, transforma os dados com Pandas e persiste no SQLite com star schema
2. Após conclusão bem-sucedida, `bi-dashboard` arranca automaticamente e serve o Streamlit na porta 8501
3. O dashboard lê o SQLite através de views analíticas e apresenta os KPIs em tempo real

#### ⏹️ Parar os serviços

```bash
docker compose down          # Para os containers
docker compose down -v       # Para e remove o volume de dados (reset completo)
```

#### 💻 Execução Local (sem Docker)

```bash
# Pré-requisito: Python 3.12+ e pip

# Pipeline
cd crm-pipeline
pip install -r requirements.txt
# Playwright já instalado via pip — não é necessário 'playwright install'
python src/pipeline.py

# Dashboard (terminal separado)
cd ../bi-dashboard
pip install -r requirements.txt
streamlit run src/dashboard.py
```

---

### 📈 KPIs e Análises Disponíveis

| KPI | Lógica SQL | Decisão Suportada |
|-----|-----------|-------------------|
| **Ticket Médio por Vendedor** | `AVG(valor)` com `RANK() OVER` e delta vs média de equipa | Identificar perfil de cliente ideal por consultor |
| **Taxa de Conversão Mensal** | Fechados ÷ total com tendência temporal | Deteção antecipada de queda de performance |
| **Previsão de Faturamento** | `valor_pipeline × taxa_histórica_individual` | Planeamento financeiro baseado em probabilidade real |
| **KPI Executive Summary** | Query UNION para visão consolidada | Dashboard de liderança em reuniões de pipeline |

---

### 🧠 Decisões Técnicas Relevantes

**Por que a imagem oficial `mcr.microsoft.com/playwright/python`?**
A instalação manual do Playwright em imagens Alpine ou Debian-slim exige resolução de dezenas de dependências de sistema (`libnss3`, `libatk`, `libgbm`, etc.) que variam entre distribuições. A imagem oficial da Microsoft resolve isso de forma determinística, reduz o Dockerfile a menos de 15 linhas e elimina a classe de erros mais comum em automação headless em produção.

**Por que star schema no SQLite e não uma tabela flat?**
O modelo dimensional (`fato + dimensões`) permite adicionar novas dimensões (ex: `dim_regioes`, `dim_segmentos`) sem reestruturar a tabela de factos. As queries analíticas com `GROUP BY` tornam-se mais eficientes e as views SQL encapsulam a lógica de negócio de forma reutilizável por qualquer ferramenta de BI.

**Por que WAL mode?**
Write-Ahead Logging permite que o Streamlit leia o banco de dados enquanto o pipeline escreve, sem bloqueios. Em produção, isto evita erros `database is locked` quando o pipeline é agendado durante o horário de uso do dashboard.

---

## 🇬🇧 English

### 🎯 Business Problem

B2B commercial teams waste between **3 to 5 hours per week** consolidating CRM data manually into spreadsheets. The result: stale reports, pipeline meetings driven by gut feeling, and resource allocation decisions made without data.

**This project eliminates that manual process** and delivers real-time answers to the questions that block critical decisions:

| Question | Business Decision |
|----------|------------------|
| Which consultant has the highest average deal size? | Strategic account allocation |
| Is our conversion rate declining? | Early performance warning |
| How much will we close from the active pipeline? | Cash flow planning and target-setting |

---

### 🏗️ System Architecture

```
┌───────────────────────────────────────────────────────────┐
│                  CONTAINER: crm-pipeline                  │
│                                                           │
│  [CRM Web UI]  →  [Playwright Extractor]  →  [Pandas]     │
│  (headless)        extractor.py             transformer.py│
│                                                   ↓       │
│                                           [SQLite DB]     │
│                                           database.py     │
│                                      (star schema + WAL)  │
└───────────────────────────┬───────────────────────────────┘
                            │  shared volume /app/data
┌───────────────────────────▼───────────────────────────────┐
│                  CONTAINER: bi-dashboard                  │
│                                                           │
│  [SQLite Views]  →  [Streamlit + Plotly]  →  Browser      │
│  analytics.sql      dashboard.py              :8501       │
└───────────────────────────────────────────────────────────┘
```

**Data flow:** `crm-pipeline` extracts, transforms and persists the data. `bi-dashboard` waits for successful pipeline completion (`depends_on: service_completed_successfully`) before starting — the dashboard never serves incomplete data.

---

### ⚙️ Tech Stack

| Layer | Technology | Architectural Decision |
|-------|-----------|----------------------|
| **Extraction** | Playwright async (Microsoft official image) | `mcr.microsoft.com/playwright/python:v1.44.0-jammy` ships Chromium, system dependencies and Python pre-configured — eliminates environment inconsistencies and keeps the Dockerfile under 15 lines |
| **Transformation** | Pandas 2.2 + NumPy | Layered pipeline: type casting → normalisation → deduplication → derived metrics. Responsibilities are cleanly separated from the persistence layer |
| **Persistence** | SQLite — star schema | `fato_negociacoes` + `dim_vendedores` + `dim_produtos` — dimensional (OLAP) model with WAL mode for non-blocking concurrent reads during writes |
| **Analytics** | Pure SQL — CTEs + Window Functions | Business logic lives in the database, not scattered across Python code. `RANK() OVER`, `NULLIF`, correlated subqueries for probabilistic forecasting |
| **Visualisation** | Streamlit 1.35 + Plotly | 60-second query cache; dynamic filters by consultant and month; dual-axis charts for heterogeneous metric comparison |
| **Infrastructure** | Docker Compose | Shared volume `crm_data` between both services simulates a data lake pattern; `depends_on: service_completed_successfully` enforces deterministic startup order |

---

### 🚀 How to Run

#### Prerequisites

| Tool | Minimum Version | Check |
|------|-----------------|-------|
| Docker Engine | ≥ 24.0 | `docker --version` |
| Docker Compose | ≥ 2.20 | `docker compose version` |

> **Note:** No Python, Playwright, Chromium or system dependencies need to be installed on your machine. The Microsoft official image contains everything. Docker is sufficient.

#### ▶️ Full Stack (recommended)

```bash
# 1. Clone the repository
git clone https://github.com/dudinhass/crm-bi-portfolio.git
cd crm-bi-portfolio

# 2. Build and start both services
docker compose up --build

# 3. Open the dashboard (after pipeline completes — ~30 seconds)
open http://localhost:8501
```

What happens in order:
1. `crm-pipeline` runs: Playwright headless extraction → Pandas transformation → SQLite star schema persistence
2. Upon successful completion, `bi-dashboard` starts automatically and serves Streamlit on port 8501
3. The dashboard reads the SQLite database through analytical views and renders KPIs in real time

#### ⏹️ Stopping services

```bash
docker compose down          # Stop containers
docker compose down -v       # Stop and remove data volume (full reset)
```

#### 💻 Local Execution (without Docker)

```bash
# Prerequisite: Python 3.12+ and pip

# Pipeline
cd crm-pipeline
pip install -r requirements.txt
# Playwright already installed via pip — 'playwright install' is not required
python src/pipeline.py

# Dashboard (separate terminal)
cd ../bi-dashboard
pip install -r requirements.txt
streamlit run src/dashboard.py
```

---

### 📈 KPIs and Analytics

| KPI | SQL Logic | Supported Decision |
|-----|-----------|-------------------|
| **Average Ticket by Consultant** | `AVG(value)` with `RANK() OVER` and delta vs team average | Identify ideal customer profile per consultant |
| **Monthly Conversion Rate** | Closed ÷ total with time-series trend | Early detection of performance decline |
| **Revenue Forecast** | `pipeline_value × individual_historical_rate` | Evidence-based financial planning |
| **Executive KPI Summary** | UNION query for consolidated view | Leadership dashboard for pipeline meetings |

---

### 🧠 Key Technical Decisions

**Why the official `mcr.microsoft.com/playwright/python` image?**
Manual Playwright installation on Alpine or Debian-slim images requires resolving dozens of system dependencies (`libnss3`, `libatk`, `libgbm`, etc.) that vary across distributions. The Microsoft official image resolves this deterministically, reduces the Dockerfile to under 15 lines and eliminates the most common failure class in headless automation on production containers.

**Why star schema in SQLite instead of a flat table?**
The dimensional model (`fact + dimensions`) allows adding new dimensions (e.g. `dim_regions`, `dim_segments`) without restructuring the fact table. Analytical `GROUP BY` queries become more efficient and SQL views encapsulate business logic in a way that's reusable by any BI tool.

**Why WAL mode?**
Write-Ahead Logging allows Streamlit to read the database while the pipeline writes, without locks. In production, this prevents `database is locked` errors when the pipeline is scheduled during dashboard usage hours.

---

### 🤝 Contributing

Pull requests are welcome. For major changes, please open an issue first to discuss the proposed change.

### 📄 License

[MIT](LICENSE)

---

<div align="center">
  Built with precision as a professional data engineering portfolio.<br/>
  <sub>Python · Playwright · Pandas · SQLite · Streamlit · Docker</sub>
</div>
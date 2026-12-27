# NEXUS Agentic AI

**Enterprise Multi-Agent AI Orchestration Platform**

[![CI and Security](https://github.com/Anilreddyveeraiahgari/NEXUS-Agentic-AI/actions/workflows/ci-security.yml/badge.svg?branch=main)](https://github.com/Anilreddyveeraiahgari/NEXUS-Agentic-AI/actions/workflows/ci-security.yml)
![Python](https://img.shields.io/badge/Python-3.12-blue)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

NEXUS is an end-to-end agentic AI platform that integrates
supervisor-directed agent workflows, Model Context Protocol
(MCP), live API integrations, conversation memory, security
guardrails, and structured document generation.

[Live Demo](https://nexus-agentic-ai.streamlit.app) ·
[GitHub Actions](https://github.com/Anilreddyveeraiahgari/NEXUS-Agentic-AI/actions)

## Application Preview

![NEXUS Agentic AI](docs/images/nexus-preview.png)

## Capabilities

- Intelligent routing across research, analysis, and task-planning agents.
- MCP-powered tool execution and live information retrieval.
- Web research, weather, flight information, and hotel discovery.
- Multi-turn conversation memory and optional authentication.
- Human-in-the-loop review for sensitive requests.
- Structured report generation with editable drafts and PDF, DOCX, and Markdown exports.

## System Architecture

```mermaid
flowchart TD
    U[User] <--> UI[Streamlit]
    UI <--> API[FastAPI]
    API --> G[Guardrails and Access Control]
    G --> S[LangGraph Supervisor]

    S --> R[Research Agent]
    S --> A[Analysis Agent]
    S --> T[Task Agent]

    R --> M[FastMCP Server]
    A --> M
    T --> M

    M --> E[External APIs and Utilities]

    R --> S
    A --> S
    T --> S

    S --> Y[Synthesis]
    Y --> API

    S -.-> L[Groq or Ollama]
    API <--> DB[(SQLite and Checkpoints)]
    UI --> D[Report Generator]
    D --> X[PDF / DOCX / Markdown]
```

## Technology Stack

| Layer | Technology |
|---|---|
| Language | Python 3.12 |
| Agent Orchestration | LangGraph, LangChain |
| Language Models | GPT-OSS-20B, Qwen3:4B |
| LLM Providers | Groq, Ollama |
| Tool Integration | MCP, FastMCP |
| Backend | FastAPI, Uvicorn, Pydantic |
| Frontend | Streamlit |
| Persistence | SQLite, SQLAlchemy, aiosqlite |
| Authentication | JWT, Argon2 |
| Document Generation | ReportLab, python-docx |
| Containerization | Docker, Docker Compose |
| Reverse Proxy | Caddy |
| Observability | Prometheus, Grafana, Uptime Kuma, Dozzle, Structlog |
| CI and Security | GitHub Actions, Gitleaks, Trivy |
| Cloud Deployment | Streamlit Community Cloud |

## MCP Tools

| Tool | Function |
|---|---|
| `calculate` | Arithmetic operations |
| `current_datetime` | System date and time |
| `analyze_numbers` | Statistical analysis |
| `web_search` | Live research via Tavily |
| `get_weather` | Weather data via Open-Meteo |
| `get_flight_info` | Flight information via AviationStack |
| `search_hotels` | Hotel discovery via Tavily |
| `plan_trip` | Combined travel planning brief |

## Repository Structure

```text
NEXUS-Agentic-AI/
├── app/             # Backend, agents, graphs and services
├── mcp_servers/     # MCP tools and external integrations
├── frontend/        # Chat, authentication and reports
├── cloud/           # Public deployment configuration
├── infra/           # Containers and observability
├── evals/           # Agent evaluation suite
├── scripts/         # Verification utilities
├── .github/         # CI and security workflows
└── compose.yaml     # Container orchestration
```

## Local Development

### Prerequisites

- Python 3.12
- Git
- Docker Desktop
- Ollama

### Setup

```bash
git clone https://github.com/Anilreddyveeraiahgari/NEXUS-Agentic-AI.git
cd NEXUS-Agentic-AI

cp .env.example .env
mkdir -p data logs

ollama pull qwen3:4b
```

Configure a strong `JWT_SECRET_KEY` in `.env`.
Set the required API keys and enable external integrations
as needed.

Ensure Ollama is running and the container runtime has
write access to the local data and logs directories.

```bash
docker compose up -d --build --wait
```

| Service | URL |
|---|---|
| Application | http://localhost:8501 |
| Backend | http://localhost:8002 |
| API Documentation | http://localhost:8002/docs |
| Reverse Proxy | http://localhost:8082 |

## Evaluation

The evaluation suite covers calculator accuracy, date and time,
numerical analysis, task planning, conversation memory,
prompt injection filtering, and sensitive request protection.

A previous local core evaluation passed all eight test cases.

```bash
python -m pip install -r requirements.txt
python evals/run_evaluation.py
```

Live integration checks:

```bash
python evals/run_evaluation.py --live
```

## Security

NEXUS implements JWT authentication, Argon2 password hashing,
role-based access control, conversation isolation, request
validation, tool permissions, rate limiting, and approval
workflows.

GitHub Actions performs dependency checks, Gitleaks secret
scanning, Trivy filesystem scanning and Docker build validation.

Container vulnerability scanning operates in advisory mode.
Security findings remain visible in CI logs without blocking
builds solely because of those findings.

See [SECURITY.md](SECURITY.md) for the vulnerability management policy.

Current verification results are available in
[GitHub Actions](https://github.com/Anilreddyveeraiahgari/NEXUS-Agentic-AI/actions).

## Deployment

The public demo uses Streamlit Community Cloud with Groq
inference. Local deployment supports Ollama and Docker-based
observability.

The demo is rate limited. External information depends on
provider availability, and cloud storage is not guaranteed
to be permanent. Hotel discovery and travel planning do not
perform booking transactions.

## Author

**Anil Reddy**

[GitHub](https://github.com/Anilreddyveeraiahgari)

# Synthetic Persona Sandbox

> **Rehearse an ad with simulated customers before spending money on real ones.**

[![CI](https://github.com/OctavioPB/Synthetic_Persona_Sandbox/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/OctavioPB/Synthetic_Persona_Sandbox/actions/workflows/ci.yml)
![Status: Experimental](https://img.shields.io/badge/status-Experimental-C8982A?style=flat-square)
![Python 3.11+](https://img.shields.io/badge/Python%203.11%2B-003366?style=flat-square)
![FastAPI](https://img.shields.io/badge/FastAPI-003366?style=flat-square)
![React 18](https://img.shields.io/badge/React%2018-003366?style=flat-square)
![Kafka](https://img.shields.io/badge/Kafka-003366?style=flat-square)
![Airflow](https://img.shields.io/badge/Airflow-003366?style=flat-square)
![Claude](https://img.shields.io/badge/Claude-003366?style=flat-square)
![License: Proprietary](https://img.shields.io/badge/license-Proprietary-555555?style=flat-square)

A marketing simulation platform. You describe a customer segment, write two or more versions of an ad, and an AI model reacts as that customer would. You get a score, the sentiment and the reaction in words.

## The problem

Testing an ad with real people costs money and takes days, so teams test few ideas and often choose by opinion. An inexpensive rehearsal could help generate and discuss more ideas before the real test.

## What it does

| Feature | What it gives you |
|---|---|
| **Segment builder** | Audiences by age, location, interests and purchase history |
| **Variant comparison** | Several versions of an ad, a price change or an offer, side by side |
| **Reactions in words** | What the simulated customer liked and what stopped them |
| **Conversion score** | One number per variant, for ranking |
| **Analytics** | Results by campaign and segment |
| **Team controls** | Roles, separate data per organization and an audit log |

## See it in action

The data shown is randomly generated.

| | |
|---|---|
| ![Dashboard](docs/screenshots/dashboard.png)<br>**Dashboard** | ![Analytics](docs/screenshots/analytics.png)<br>**Analytics** |
| ![Segment builder](docs/screenshots/segment-builder.png)<br>**Segment builder** | ![Campaign launcher](docs/screenshots/campaign-launcher.png)<br>**Campaign launcher** |

## How it works

```mermaid
flowchart LR
    A[Customer<br/>segment] --> C[AI model reacts<br/>as that customer]
    B[Ad<br/>variants] --> C
    C --> D[Score, sentiment<br/>and comments]
    D --> E[Variants to test<br/>with real people]
```

## Quick start

You need Docker, Python 3.11+, [uv](https://docs.astral.sh/uv/), Node.js 20 and an Anthropic API key.

```bash
git clone https://github.com/OctavioPB/Synthetic_Persona_Sandbox.git
cd Synthetic_Persona_Sandbox
cp .env.example .env          # add ANTHROPIC_API_KEY
uv sync --extra dev
docker compose up -d
```

Continue with migrations, API and dashboard in [Setup](docs/SETUP.md), then try your [first simulation](docs/guides/first_simulation.md).

## Built with

Python · FastAPI · React · TypeScript · Apache Kafka · Apache Airflow · PostgreSQL · Redis · Qdrant · Claude · Kubernetes

## Status and limits

- **Experimental: its scores do not yet predict real results reliably.** On 200 real headline tests with a local model, the persona prompt picked the winner 28% of the time, the same as chance (29%). Rewording it raised that to 30–36%. A plain prompt without a persona reached 40%.
- Claude has been checked on only 10 tests, too few to draw a conclusion.
- Use it to generate and discuss ideas, not to replace a live A/B test.

The method and all results are in [Evaluation](docs/EVALUATION.md). The [academic review](docs/thesis/Thesis.pdf) ([Spanish](docs/thesis/Thesis-esp.pdf)) discusses them in depth.

## Documentation

| Document | What you will find |
|---|---|
| [Business value](docs/BUSINESS_VALUE.md) | Where it fits, and how to prove its value |
| [Evaluation](docs/EVALUATION.md) | Tests against real campaigns |
| [User guide](docs/USAGE.md) | Access, roles and running a simulation |
| [Setup](docs/SETUP.md) | Installation and troubleshooting · [Deployment](docs/DEPLOYMENT.md) |
| [Architecture](docs/ARCHITECTURE.md) | Components and data flow · [Technical reference](docs/TECHNICAL_REFERENCE.md) |
| [Applied AI](docs/APPLIED_AI.md) | Prompts, scoring and limits · [Research roadmap](docs/RESEARCH.md) |
| [API](docs/api/README.md) | Endpoint reference |
| [Engineering](docs/ENGINEERING.md) | Conventions · [Development](docs/DEVELOPMENT.md) · [Lessons learned](docs/LESSONS_LEARNED.md) |
| [Academic review](docs/thesis/Thesis.pdf) | 19-page review of the design and the evaluation · [Spanish](docs/thesis/Thesis-esp.pdf) |

## License

Proprietary. See [LICENSE](LICENSE). Use requires prior written approval.

---

<div align="center">

**OPB** · *From Pipeline to Decision*

[Octavio Pérez Bravo](https://github.com/OctavioPB) · Data & AI Strategy Architect

</div>

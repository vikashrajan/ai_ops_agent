ai-ops-sql-guardian/
│
├── app/
│   ├── main.py
│   ├── agents/
│   ├── tools/
│   ├── email/
│   ├── rag/
│
├── requirements.txt
├── .env.example
└── README.md

# AI Ops SQL Guardian 🚀

An AI-powered SQL Server Operations Agent built with:
- FastAPI
- Ollama (SQLCoder / Llama)
- Schema-aware RAG
- Email-based SQL automation
- Safe auto-remediation approval workflow

# AI Ops SQL Guardian 🚀

An AI-powered SQL Server Operations Agent built with:
- FastAPI
- Ollama (SQLCoder / Llama)
- Schema-aware RAG
- Email-based SQL automation
- Safe auto-remediation approval workflow

## Problem

Database teams spend significant time:
- Monitoring blocking sessions
- Checking index fragmentation
- Generating ad-hoc reports
- Writing SQL manually for business users

This project automates:
- Database health monitoring
- Risk scoring
- Controlled remediation
- Email-driven SQL reporting

User Email → Intent → SQL Generator (RAG) → Validator → SQL Server → Email Response

## Features

- 🔍 Database health monitoring (blocking, fragmentation)
- 🧠 AI risk scoring engine
- 🔐 Safe approval-based execution model
- 📧 Email-driven SQL reporting
- 🗄 Schema-aware SQL generation using DDL injection
- 🛑 SQL validation layer (SELECT-only enforcement)
- 🔄 Auto-correction retry mechanism
- 📜 Full audit trail logging

## Tech Stack

- Python 3.x
- FastAPI
- Microsoft SQL Server
- Ollama (SQLCoder / Llama 3)
- pyodbc
- IMAP + SMTP (Email integration)


## Setup Instructions

1. Clone the repository
2. Create virtual environment

    python -m venv venv
    venv\Scripts\activate

3. Install dependencies

    pip install -r requirements.txt

4. Configure environment variables (.env)

5. Start server

    uvicorn app.main:app --reload

6. Build schema index

    http://127.0.0.1:8000/build-schema-index


    ## Setup Instructions

1. Clone the repository
2. Create virtual environment

    python -m venv venv
    venv\Scripts\activate

3. Install dependencies

    pip install -r requirements.txt

4. Configure environment variables (.env)

5. Start server

    uvicorn app.main:app --reload

6. Build schema index

    http://127.0.0.1:8000/build-schema-index


    ## Safety Mechanisms

- Only SELECT allowed via email
- No DDL/DML execution
- SQL validation layer
- Table & column existence checks
- Manual approval required for DB remediation
- Full execution audit logging

## Limitations

- Smaller LLM models may hallucinate columns
- Large schema injection may require selective DDL retrieval
- Requires SQL Server ODBC driver installed

## Roadmap

- Move to larger SQL-optimized models
- Add RBAC for approval endpoint
- Add Slack / Teams integration
- Add vector DB for selective schema retrieval
- Add query cost estimation before execution

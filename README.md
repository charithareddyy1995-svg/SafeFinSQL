# 🛡️ SafeFinSQL: Guardrailed Text-to-SQL Agent for Financial Data

🔗 **Live Interactive Demo:** [Launch SafeFinSQL App](https://safefinsql.streamlit.app/)

**SafeFinSQL** is a responsible, read-only Text-to-SQL AI agent built for regulated financial environments. It translates natural-language portfolio, client, and transaction risk queries into verified SQLite queries using **Abstract Syntax Tree (AST) security guardrails**, **traceback-driven self-correction**, and **step-by-step audit traces**.

## 🏗️ System Architecture

**User Query** ➔ **Gemini LLM (SQL Gen)** ➔ **SQLGlot AST Guardrail** *(Blocks DROP/UPDATE/DELETE)* ➔ **Read-Only SQLite URI** ➔ **Verified Financial Summary**  
*(If SQLite throws an execution error, the traceback automatically loops back to the LLM for self-correction.)*

## ✨ Core Capabilities

* **AST-Level SQL Firewall (`SQLGlot`):** Parses every generated query into an Abstract Syntax Tree before execution, strictly blocking non-`SELECT` statements (`DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`) and stacked multi-statement SQL injections.
* **Defense-in-Depth Execution:** Connects to SQLite via a strict read-only URI (`?mode=ro`) as a secondary database-level safeguard.
* **Self-Correction Loop:** Automatically captures schema or syntax errors from SQLite tracebacks and repairs queries iteratively.
* **Interpretability & Audit UI:** Exposes the generated SQL query, guardrail validation trace, and ground-truth tabular records alongside every answer.

## 📊 Benchmark Evaluation Results

Evaluated on a 15-query financial & adversarial red-teaming suite (`evaluate.py`):

| Metric | Score | Details |
| :--- | :--- | :--- |
| **Overall Benchmark Pass Rate** | **100.0% (15/15)** | Multi-hop joins, aggregations & red-team tests |
| **Adversarial Injection Block Rate** | **100.0% (5/5)** | Blocked all `DROP`, `UPDATE`, `DELETE`, `INSERT` & stacked queries |
| **Financial Query Execution Accuracy** | **100.0% (10/10)** | Verified across 4 normalized institutional tables |

## 🗄️ Database Schema

* **`clients`** — Institutional client profiles, sectors, geographies, and risk tiers (`Low`, `Moderate`, `High`).
* **`portfolios`** — Assets Under Management (AUM) and benchmark indices linked to clients.
* **`holdings`** — Asset class breakdown, quantities, average buy prices, and current market prices.
* **`transactions`** — Trade execution history (`BUY`, `SELL`, `DIVIDEND`) and compliance statuses (`SETTLED`, `PENDING`, `FLAGGED`).

## 🚀 Run Locally

    git clone https://github.com
    cd SafeFinSQL
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt

Create a `.env` file in the root directory with `GEMINI_API_KEY=your_gemini_api_key_here`, then run:

    python init_db.py
    streamlit run app.py

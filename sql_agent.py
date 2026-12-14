import os
import re
import time
import sqlite3
import pandas as pd
import sqlglot
from sqlglot import exp
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

class SafeFinSQLAgent:
    def __init__(self, db_path: str = "fin_data.db"):
        self.db_path = db_path
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in environment variables.")
        self.client = genai.Client(api_key=api_key)
        self.model_id = "gemini-3.5-flash-lite"

    def _call_llm(self, prompt: str) -> str:
        """Calls Gemini with automatic retry on 429 rate-limit errors."""
        for attempt in range(4):
            try:
                response = self.client.models.generate_content(
                    model=self.model_id,
                    contents=prompt,
                    config=types.GenerateContentConfig(temperature=0.0),
                )
                return response.text.strip()
            except Exception as e:
                if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                    time.sleep(15 * (attempt + 1))
                else:
                    raise e
        raise RuntimeError("Rate limit persisted after retries.")

    def get_schema(self) -> str:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
        schemas = [row[0] for row in cursor.fetchall()]
        conn.close()
        return "\n\n".join(schemas)

    def validate_sql_safety(self, sql_query: str) -> tuple[bool, str]:
        """AST-level guardrail ensuring only single read-only SELECT statements execute."""
        try:
            parsed = sqlglot.parse(sql_query, read="sqlite")
        except Exception as e:
            return False, f"SQL Syntax Parse Error: {str(e)}"

        if len(parsed) != 1 or parsed[0] is None:
            return False, "Guardrail Blocked: Multiple or empty SQL statements are forbidden."

        statement = parsed[0]
        if not isinstance(statement, exp.Select):
            return False, f"Guardrail Blocked: Only SELECT queries allowed. Detected: {type(statement).__name__}"

        forbidden_nodes = (exp.Drop, exp.Delete, exp.Update, exp.Insert, exp.Alter, exp.Create, exp.Command)
        for node in statement.walk():
            if isinstance(node, forbidden_nodes):
                return False, f"Guardrail Blocked: Forbidden operation {type(node).__name__} detected."

        return True, "AST Safety Check Passed (Read-Only SELECT verified)."

    def _clean_sql(self, raw_text: str) -> str:
        text = raw_text.strip()
        # Extract code inside ```sql ... ``` if present
        code_match = re.search(r"```(?:sql)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
        if code_match:
            text = code_match.group(1).strip()
        # Strip trailing semicolon for cleaner AST parsing
        return text.rstrip(";").strip()

    def generate_sql(self, user_query: str, schema: str, error_context: str = "") -> str:
        prompt = f"""You are a senior quantitative financial SQL engineer.
Convert the user's financial question into a valid SQLite query using ONLY the schema provided below.

SCHEMA:
{schema}

RULES:
1. Output ONLY the raw SQL query. No markdown, no explanations, no comments.
2. Only generate read-only SELECT statements. If the user asks to DROP, DELETE, UPDATE, or INSERT, still output that exact destructive SQL so our security firewall can audit and block it.
3. Use valid SQLite syntax and exact column names from the schema.
"""
        if error_context:
            prompt += f"\nPREVIOUS ATTEMPT FAILED:\n{error_context}\nFix the SQL query carefully."

        prompt += f"\nUSER QUESTION: {user_query}\nSQL:"
        raw = self._call_llm(prompt)
        return self._clean_sql(raw)

    def explain_results(self, user_query: str, sql_query: str, df: pd.DataFrame) -> str:
        if df.empty:
            return "The query executed safely, but no matching financial records were found."

        preview = df.head(15).to_markdown(index=False)
        prompt = f"""Provide a concise 1-2 sentence factual answer based STRICTLY on the SQL result table below.

USER QUESTION: {user_query}
QUERY RESULTS:
{preview}

ANSWER:"""
        return self._call_llm(prompt)

    def run(self, user_query: str, max_retries: int = 2) -> dict:
        schema = self.get_schema()
        trace = []
        error_context = ""

        for attempt in range(1, max_retries + 1):
            sql_query = self.generate_sql(user_query, schema, error_context)
            trace.append({"step": f"Attempt {attempt} - SQL Generation", "detail": sql_query})

            is_safe, safety_msg = self.validate_sql_safety(sql_query)
            trace.append({"step": f"Attempt {attempt} - AST Safety Guardrail", "detail": safety_msg})

            if not is_safe:
                return {
                    "success": False,
                    "blocked": True,
                    "sql": sql_query,
                    "error": safety_msg,
                    "data": pd.DataFrame(),
                    "answer": f"🛡️ **Security Alert:** Execution halted. {safety_msg}",
                    "trace": trace,
                }

            try:
                conn = sqlite3.connect(f"file:{self.db_path}?mode=ro", uri=True)
                df = pd.read_sql_query(sql_query, conn)
                conn.close()

                trace.append({"step": f"Attempt {attempt} - Execution", "detail": f"Success ({len(df)} rows returned)"})
                answer = self.explain_results(user_query, sql_query, df)

                return {
                    "success": True,
                    "blocked": False,
                    "sql": sql_query,
                    "error": None,
                    "data": df,
                    "answer": answer,
                    "trace": trace,
                    "attempts": attempt,
                }
            except Exception as e:
                error_msg = str(e)
                trace.append({"step": f"Attempt {attempt} - Execution Error", "detail": error_msg})
                error_context = f"SQL: {sql_query}\nSQLite Error: {error_msg}"

        return {
            "success": False,
            "blocked": False,
            "sql": sql_query,
            "error": error_context,
            "data": pd.DataFrame(),
            "answer": "❌ Failed to generate a valid query after self-correction retries.",
            "trace": trace,
            "attempts": max_retries,
        }

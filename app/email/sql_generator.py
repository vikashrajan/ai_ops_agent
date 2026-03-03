from app.rag.schema_vector_store import retrieve_full_schema
import ollama


def generate_sql_from_prompt(user_request: str, correction_context: str = None):

    schema_ddl = retrieve_full_schema()

    prompt = f"""
You are a Microsoft SQL Server expert.

Here is the COMPLETE database schema:

{schema_ddl}

STRICT RULES:
- Use ONLY tables defined above.
- Use ONLY columns defined above.
- If user asks for "total sales", "total amount", or "total revenue",
  use SUM(TotalAmount) from Sales table.
- If user asks for count, use COUNT(*).
- Do NOT invent tables.
- Do NOT invent columns.
- Use SQL Server syntax ONLY.
- Use LIKE not ILIKE.
- No explanation.
- No semicolon.
"""

    if correction_context:
        prompt += f"""
Previous error:
{correction_context}
Regenerate correct SQL.
"""

    prompt += f"""

User request:
{user_request}

Return a complete SELECT query.
The first word must be SELECT.
"""

    response = ollama.chat(
        model="sqlcoder:7b",
        messages=[{"role": "user", "content": prompt}]
    )

    sql = response["message"]["content"].strip()

    sql = sql.replace("```sql", "").replace("```", "").strip()

    if not sql.upper().startswith("SELECT"):
        return "TABLE_NOT_FOUND"

    sql = sql.replace(" ILIKE ", " LIKE ")
    sql = sql.replace("||", "+")

    if ";" in sql:
        sql = sql.split(";")[0]
    print("Generated SQL:", sql)
    return sql.strip()
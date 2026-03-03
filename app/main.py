import json
import re
from fastapi import FastAPI

from app.tools.db_tools import (
    basic_health_check,
    log_ai_event,
    get_connection,
    execute_safe_action
)

from app.agents.analyzer import analyze_db_health
from app.rag.schema_vector_store import build_schema_embeddings
from app.email.email_listener import fetch_unread_reports
from app.email.email_sender import send_email_reply
from app.email.sql_generator import generate_sql_from_prompt
from app.email.sql_validator import validate_sql
from app.email.sql_executor import execute_select_query


app = FastAPI(title="AI Ops SQL Guardian")


# ============================================================
# 1️⃣ DB HEALTH ENDPOINT
# ============================================================

@app.get("/db-health")
def db_health():
    health = basic_health_check()
    analysis = analyze_db_health(health)
    event_id = log_ai_event(health, analysis)

    return {
        "event_id": event_id,
        "metrics": health,
        "analysis": analysis
    }


# ============================================================
# 2️⃣ BUILD SCHEMA INDEX
# ============================================================

@app.get("/build-schema-index")
def build_schema():
    return build_schema_embeddings()


# ============================================================
# 3️⃣ CHECK EMAIL
# ============================================================

@app.get("/check-email")
def check_email():
    return fetch_unread_reports()


# ============================================================
# 4️⃣ PROCESS EMAIL (SELF-HEALING SQL AGENT)
# ============================================================

@app.get("/process-email")
def process_email():
    
    emails = fetch_unread_reports()
    processed = []

    for mail in emails:

        user_query = mail["body"]

        # 1️⃣ Generate SQL
        sql = generate_sql_from_prompt(user_query)

        # 2️⃣ Handle TABLE_NOT_FOUND
        if sql == "TABLE_NOT_FOUND":
            send_email_reply(
                to_email=mail["from"],
                subject="CompanyDB Report - Schema Mismatch",
                body="Requested data does not match available schema."
            )
            continue

        # 3️⃣ Validate SQL Structure
        is_valid, message = validate_sql(sql)
        if not is_valid:
            send_email_reply(
                to_email=mail["from"],
                subject="CompanyDB Report - Validation Failed",
                body=f"SQL Validation Failed:\n{message}\n\n{sql}"
            )
            continue

        # 4️⃣ Validate Table Existence
        is_table_valid, table_message = validate_tables_exist(sql)
        if not is_table_valid:
            send_email_reply(
                to_email=mail["from"],
                subject="CompanyDB Report - Invalid Table",
                body=f"Table Validation Failed:\n{table_message}\n\n{sql}"
            )
            continue

        # ============================================================
        # 5️⃣ Multi-Pass Column Auto-Healing (Max 3 Attempts)
        # ============================================================

        max_retries = 3
        attempt = 0

        while True:

            is_column_valid, column_message = validate_columns_exist(sql)

            if is_column_valid:
                break  # SQL is clean

            if attempt >= max_retries:
                send_email_reply(
                    to_email=mail["from"],
                    subject="CompanyDB Report - Auto Correction Failed",
                    body=f"""
SQL Auto-Correction Failed after {max_retries} attempts.

Last Attempt:
{sql}

Reason:
{column_message}
"""
                )
                sql = None
                break

            tables = extract_tables_from_sql(sql)
            table_columns = get_table_columns(tables)

            correction_context = f"""
The previous SQL used invalid columns.

Available columns:
{table_columns}

Error:
{column_message}

Regenerate SQL using ONLY valid column names.
"""

            sql = generate_sql_from_prompt(
                user_query,
                correction_context=correction_context
            )

            # Revalidate structure + tables after regeneration
            is_valid, _ = validate_sql(sql)
            is_table_valid, _ = validate_tables_exist(sql)

            if not (is_valid and is_table_valid):
                attempt += 1
                continue

            attempt += 1

        # If correction completely failed
        if sql is None:
            continue

        # ============================================================
        # 6️⃣ Execute Query
        # ============================================================

        try:
            data = execute_select_query(sql)
            formatted_table = format_result_as_table(data)

            reply_body = f"""
IT OPS AGENT REPORT

Generated SQL:
{sql}

Rows Returned: {data['row_count']}

Result:
{formatted_table}
"""
        except Exception as e:
            reply_body = f"""
Execution Error:
{str(e)}

SQL:
{sql}
"""

        # ============================================================
        # 7️⃣ Send Response
        # ============================================================

        send_email_reply(
            to_email=mail["from"],
            subject="CompanyDB Report",
            body=reply_body
        )

        processed.append({
            "email": mail["from"],
            "sql": sql
        })

    return processed

# ============================================================
# 5️⃣ PENDING ACTIONS
# ============================================================

@app.get("/pending-actions")
def pending_actions():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT Id, RecommendedActions
        FROM AI_Audit_Log
        WHERE Status IN ('Pending', 'Logged')
    """)

    rows = cursor.fetchall()
    conn.close()

    return [
        {"Id": r[0], "RecommendedActions": json.loads(r[1])}
        for r in rows
    ]


# ============================================================
# 6️⃣ APPROVE ACTION
# ============================================================

@app.post("/approve-action/{event_id}")
def approve_action(event_id: int):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT RecommendedActions
        FROM AI_Audit_Log
        WHERE Id = ? AND Status IN ('Pending', 'Logged')
    """, event_id)

    row = cursor.fetchone()

    if not row:
        conn.close()
        return {"status": "No pending action found"}

    actions = json.loads(row[0])
    execution_data = execute_safe_action(actions)

    cursor.execute("""
        UPDATE AI_Audit_Log
        SET Status = 'Executed',
            Approved = 1,
            Executed = 1,
            ExecutionTime = GETDATE(),
            ExecutionResult = ?,
            ExecutedQuery = ?
        WHERE Id = ?
    """,
        json.dumps(execution_data["execution_results"]),
        json.dumps(execution_data["executed_queries"]),
        event_id
    )

    conn.commit()
    conn.close()

    return {
        "status": "Approved and Executed",
        "execution": execution_data
    }


# ============================================================
# 🔧 HELPER FUNCTIONS
# ============================================================

def format_result_as_table(result):

    if not result["data"]:
        return "No records found."

    columns = result["columns"]
    rows = result["data"]

    output = " | ".join(columns) + "\n"
    output += "-" * 80 + "\n"

    for row in rows:
        output += " | ".join(str(row[col]) for col in columns) + "\n"

    return output


def validate_tables_exist(sql: str):

    conn = get_connection()
    cursor = conn.cursor()

    tables = extract_tables_from_sql(sql)

    for table in tables:
        cursor.execute("""
            SELECT COUNT(*)
            FROM INFORMATION_SCHEMA.TABLES
            WHERE TABLE_NAME = ?
        """, table)

        if cursor.fetchone()[0] == 0:
            conn.close()
            return False, f"Table '{table}' does not exist."

    conn.close()
    return True, "Tables valid"

def validate_columns_exist(sql: str):
    
    conn = get_connection()
    cursor = conn.cursor()

    tables = extract_tables_from_sql(sql)

    valid_columns = set()

    for table in tables:
        cursor.execute("""
            SELECT COLUMN_NAME
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_NAME = ?
        """, table)

        valid_columns.update(
            [row[0].lower() for row in cursor.fetchall()]
        )

    conn.close()

    # Extract SELECT part only
    select_part = sql.split("FROM")[0]

    # Remove aggregates
    select_part = re.sub(r'SUM\(|COUNT\(|AVG\(|MIN\(|MAX\(', '', select_part, flags=re.IGNORECASE)

    # Remove aliases
    select_part = re.sub(r'AS\s+\w+', '', select_part, flags=re.IGNORECASE)

    # Remove table prefixes
    select_part = re.sub(r'\b\w+\.', '', select_part)

    column_tokens = re.findall(r'\b\w+\b', select_part)

    keywords = {"SELECT", "TOP", "DISTINCT"}

    column_tokens = [
        col.lower()
        for col in column_tokens
        if col.upper() not in keywords
    ]

    invalid_columns = [
        col for col in column_tokens
        if col not in valid_columns
    ]

    if invalid_columns:
        return False, f"Invalid columns detected: {invalid_columns}"

    return True, "Columns valid"

def extract_tables_from_sql(sql):
    tables = re.findall(r'\bFROM\s+(\w+)|\bJOIN\s+(\w+)', sql, re.IGNORECASE)
    return [t for pair in tables for t in pair if t]


def get_table_columns(table_names):

    conn = get_connection()
    cursor = conn.cursor()

    table_columns = {}

    for table in table_names:
        cursor.execute("""
            SELECT COLUMN_NAME
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_NAME = ?
        """, table)

        table_columns[table] = [row[0] for row in cursor.fetchall()]

    conn.close()
    return table_columns
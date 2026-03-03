import os
import json
import pyodbc
from dotenv import load_dotenv

load_dotenv()


# ==========================================
# DATABASE CONNECTION (Windows Auth)
# ==========================================
def get_connection():
    return pyodbc.connect(
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={os.getenv('DB_SERVER')};"
        f"DATABASE={os.getenv('DB_DATABASE')};"
        f"Trusted_Connection=yes;"
    )


# ==========================================
# ADVANCED TELEMETRY
# ==========================================
def basic_health_check():
    conn = get_connection()
    cursor = conn.cursor()

    health_data = {}

    # System info
    cursor.execute("SELECT cpu_count, physical_memory_kb FROM sys.dm_os_sys_info")
    row = cursor.fetchone()
    health_data["cpu_count"] = row.cpu_count
    health_data["physical_memory_gb"] = round(row.physical_memory_kb / 1024 / 1024, 2)

    # Blocking details
    cursor.execute("""
        SELECT blocking_session_id, session_id, wait_type, wait_time
        FROM sys.dm_exec_requests
        WHERE blocking_session_id <> 0
    """)
    health_data["blocking_details"] = [
        {
            "blocking_session_id": r.blocking_session_id,
            "session_id": r.session_id,
            "wait_type": r.wait_type,
            "wait_time_ms": r.wait_time
        }
        for r in cursor.fetchall()
    ]

    # Fragmented indexes (>10%)
    cursor.execute("""
        SELECT 
            OBJECT_NAME(ps.object_id) AS table_name,
            i.name AS index_name,
            ps.avg_fragmentation_in_percent
        FROM sys.dm_db_index_physical_stats(DB_ID(), NULL, NULL, NULL, 'LIMITED') ps
        JOIN sys.indexes i 
            ON ps.object_id = i.object_id 
            AND ps.index_id = i.index_id
        WHERE ps.avg_fragmentation_in_percent > 10
    """)
    health_data["fragmented_indexes"] = [
        {
            "table_name": r.table_name,
            "index_name": r.index_name,
            "fragmentation_percent": r.avg_fragmentation_in_percent
        }
        for r in cursor.fetchall()
    ]

    conn.close()
    return health_data


# ==========================================
# AUDIT LOGGING
# ==========================================
def log_ai_event(metrics: dict, analysis: dict):
    conn = get_connection()
    cursor = conn.cursor()

    requires_action = analysis.get("requires_immediate_action", False)
    requires_action_int = 1 if requires_action else 0

    cursor.execute("""
        INSERT INTO AI_Audit_Log
        (RiskLevel, RequiresImmediateAction, RecommendedActions, MetricsSnapshot, Status)
        OUTPUT INSERTED.Id
        VALUES (?, ?, ?, ?, ?)
    """,
        analysis.get("risk_level"),
        requires_action_int,
        json.dumps(analysis.get("recommended_actions")),
        json.dumps(metrics),
        "Pending" if requires_action_int else "Logged"
    )

    inserted_id = cursor.fetchone()[0]

    conn.commit()
    conn.close()

    return inserted_id


# ==========================================
# SAFE SESSION TERMINATION
# ==========================================
def kill_session(session_id: int):

    # Validate session exists
    conn_check = get_connection()
    cursor_check = conn_check.cursor()

    cursor_check.execute("""
        SELECT COUNT(*)
        FROM sys.dm_exec_requests
        WHERE session_id = ?
    """, session_id)

    exists = cursor_check.fetchone()[0]
    conn_check.close()

    if exists == 0:
        return f"Session {session_id} not active"

    # Autocommit connection for KILL
    conn = pyodbc.connect(
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={os.getenv('DB_SERVER')};"
        f"DATABASE={os.getenv('DB_DATABASE')};"
        f"Trusted_Connection=yes;",
        autocommit=True
    )

    cursor = conn.cursor()
    sql_command = f"KILL {session_id};"
    cursor.execute(sql_command)
    conn.close()

    return sql_command


# ==========================================
# SAFE EXECUTION ENGINE
# ==========================================
def execute_safe_action(actions: list):

    conn = get_connection()
    cursor = conn.cursor()

    executed_queries = []
    execution_results = []

    for action in actions:

        action_type = action.get("type")
        target = action.get("target")

        # ----------------------------
        # Kill Session
        # ----------------------------
        if action_type == "kill_session":

            try:
                sql = kill_session(int(target))
                executed_queries.append(sql)
                execution_results.append(f"Killed session {target}")
            except Exception as e:
                execution_results.append(f"Failed to kill session {target}: {str(e)}")

        # ----------------------------
        # Rebuild / Reorganize Index
        # ----------------------------
        elif action_type in ["rebuild_index", "reorganize_index"]:

            index_name = target

            # Find table name dynamically
            cursor.execute("""
                SELECT OBJECT_NAME(object_id)
                FROM sys.indexes
                WHERE name = ?
            """, index_name)

            row = cursor.fetchone()

            if not row:
                execution_results.append(f"Index {index_name} not found")
                continue

            table_name = row[0]

            if action_type == "rebuild_index":
                sql = f"ALTER INDEX [{index_name}] ON [{table_name}] REBUILD;"
            else:
                sql = f"ALTER INDEX [{index_name}] ON [{table_name}] REORGANIZE;"

            try:
                cursor.execute(sql)
                executed_queries.append(sql)
                execution_results.append(f"{action_type} executed on {table_name}.{index_name}")
            except Exception as e:
                execution_results.append(f"Failed to modify index {index_name}: {str(e)}")

    conn.commit()
    conn.close()

    return {
        "executed_queries": executed_queries,
        "execution_results": execution_results
    }
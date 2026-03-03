from app.tools.db_tools import get_connection


def run_blocking_report():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT blocking_session_id, session_id, wait_type, wait_time
        FROM sys.dm_exec_requests
        WHERE blocking_session_id <> 0
    """)

    rows = cursor.fetchall()
    conn.close()

    return [
        {
            "blocking_session_id": r.blocking_session_id,
            "session_id": r.session_id,
            "wait_type": r.wait_type,
            "wait_time_ms": r.wait_time
        }
        for r in rows
    ]


def run_fragmentation_report():
    conn = get_connection()
    cursor = conn.cursor()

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

    rows = cursor.fetchall()
    conn.close()

    return [
        {
            "table": r.table_name,
            "index": r.index_name,
            "fragmentation_percent": r.avg_fragmentation_in_percent
        }
        for r in rows
    ]


def run_cpu_report():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT cpu_count, physical_memory_kb
        FROM sys.dm_os_sys_info
    """)

    row = cursor.fetchone()
    conn.close()

    return {
        "cpu_count": row.cpu_count,
        "physical_memory_gb": round(row.physical_memory_kb / 1024 / 1024, 2)
    }
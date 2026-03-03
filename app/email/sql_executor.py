from app.tools.db_tools import get_connection


def execute_select_query(sql: str, max_rows=50):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(sql)

    columns = [column[0] for column in cursor.description]
    rows = cursor.fetchmany(max_rows)

    conn.close()

    results = []
    for row in rows:
        results.append(dict(zip(columns, row)))

    return {
        "columns": columns,
        "row_count": len(results),
        "data": results
    }
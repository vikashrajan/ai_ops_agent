from app.tools.db_tools import get_connection


def extract_schema():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT 
            TABLE_NAME,
            COLUMN_NAME,
            DATA_TYPE
        FROM INFORMATION_SCHEMA.COLUMNS
        ORDER BY TABLE_NAME
    """)

    rows = cursor.fetchall()
    conn.close()

    schema = {}

    for r in rows:
        table = r.TABLE_NAME
        column = r.COLUMN_NAME
        dtype = r.DATA_TYPE

        if table not in schema:
            schema[table] = []

        schema[table].append(f"{column} ({dtype})")

    return schema
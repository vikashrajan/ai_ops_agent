from app.tools.db_tools import get_connection

# In-memory storage
FULL_SCHEMA_DDL = ""


def build_schema_embeddings():
    """
    Build full database schema in CREATE TABLE DDL format.
    Stores it in memory.
    """

    global FULL_SCHEMA_DDL

    conn = get_connection()
    cursor = conn.cursor()

    # Get all tables
    cursor.execute("""
        SELECT TABLE_NAME
        FROM INFORMATION_SCHEMA.TABLES
        WHERE TABLE_TYPE = 'BASE TABLE'
    """)

    tables = [row[0] for row in cursor.fetchall()]

    ddl_output = ""

    for table in tables:

        ddl_output += f"CREATE TABLE {table} (\n"

        cursor.execute("""
            SELECT COLUMN_NAME, DATA_TYPE
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_NAME = ?
            ORDER BY ORDINAL_POSITION
        """, table)

        columns = cursor.fetchall()

        for col_name, data_type in columns:
            ddl_output += f"    {col_name} {data_type.upper()},\n"

        ddl_output = ddl_output.rstrip(",\n") + "\n);\n\n"

    conn.close()

    FULL_SCHEMA_DDL = ddl_output

    return {
        "status": "Full schema DDL loaded",
        "tables_indexed": len(tables)
    }


def retrieve_full_schema():
    """
    Return entire schema DDL.
    No similarity filtering.
    """
    return FULL_SCHEMA_DDL
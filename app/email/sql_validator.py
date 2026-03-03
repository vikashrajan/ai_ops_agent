def validate_sql(sql: str):
    
    forbidden = ["DELETE", "UPDATE", "INSERT", "DROP", "ALTER", "TRUNCATE", ";"]

    sql_upper = sql.upper()

    if not sql_upper.startswith("SELECT"):
        return False, "Only SELECT statements are allowed."

    for word in forbidden:
        if word in sql_upper:
            return False, f"Forbidden keyword detected: {word}"

    return True, "Valid"
def generate_action_plan(analysis: dict):
    if analysis.get("risk_level") in ["Medium", "High"]:
        return {
            "action_id": "update_stats",
            "description": "Update statistics on database",
            "sql_command": "EXEC sp_updatestats;"
        }

    return None
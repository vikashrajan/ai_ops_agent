import ollama
import json


def clean_and_fix_json(text: str):
    """
    Extract JSON from LLM output and auto-fix missing braces.
    """

    start = text.find("{")
    if start == -1:
        return None

    json_candidate = text[start:].strip()

    # Count braces
    open_braces = json_candidate.count("{")
    close_braces = json_candidate.count("}")

    # If braces are unbalanced, auto-fix
    if close_braces < open_braces:
        json_candidate += "}" * (open_braces - close_braces)

    return json_candidate


def analyze_db_health(health_data: dict):

    prompt = f"""
You are a Microsoft SQL Server diagnostics engine.

Return ONLY valid JSON.
No explanation.
No markdown.

Rules:
- If blocking wait_time_ms > 60000 → kill_session
- If fragmentation > 30 → rebuild_index
- If fragmentation 10–30 → reorganize_index

Telemetry:
{health_data}

Format:
{{
  "risk_level": "Low|Medium|High",
  "recommended_actions": [
    {{
      "type": "kill_session | rebuild_index | reorganize_index",
      "target": "value"
    }}
  ],
  "requires_immediate_action": true/false
}}
"""

    response = ollama.chat(
        model="sqlcoder:7b",
        messages=[{"role": "user", "content": prompt}]
    )

    content = response["message"]["content"]

    print("\n===== RAW LLM OUTPUT =====")
    print(content)
    print("===== END RAW OUTPUT =====\n")

    json_text = clean_and_fix_json(content)

    if not json_text:
        return {
            "risk_level": "Unknown",
            "recommended_actions": [],
            "requires_immediate_action": False
        }

    try:
        parsed = json.loads(json_text)
    except Exception as e:
        print("JSON Parse Error:", e)
        print("Attempted JSON:", json_text)
        return {
            "risk_level": "Unknown",
            "recommended_actions": [],
            "requires_immediate_action": False
        }

    # Deterministic safety override
    if health_data.get("blocking_details"):
        parsed["risk_level"] = "High"
        parsed["requires_immediate_action"] = True

    parsed.setdefault("risk_level", "Low")
    parsed.setdefault("recommended_actions", [])
    parsed.setdefault("requires_immediate_action", False)

    return parsed
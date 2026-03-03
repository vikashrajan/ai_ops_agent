import ollama
import json


def detect_email_intent(subject: str, body: str):

    prompt = f"""
You are an IT Operations intent classifier.

Subject:
{subject}

Body:
{body}

Classify intent into ONE of these:

- blocking_report
- fragmentation_report
- cpu_report
- unknown

Return STRICT JSON:

{{
  "intent": "blocking_report | fragmentation_report | cpu_report | unknown"
}}
"""

    response = ollama.chat(
        model="sqlcoder",
        messages=[{"role": "user", "content": prompt}]
    )

    content = response["message"]["content"]

    # Simple JSON extraction
    start = content.find("{")
    if start == -1:
        return {"intent": "unknown"}

    json_text = content[start:].strip()

    if not json_text.endswith("}"):
        json_text += "}"

    try:
        return json.loads(json_text)
    except:
        return {"intent": "unknown"}
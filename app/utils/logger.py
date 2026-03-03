import os
from datetime import datetime

LOG_FILE = "logs/agent_audit.log"

def log_event(event_type: str, data: dict):
    os.makedirs("logs", exist_ok=True)

    with open(LOG_FILE, "a") as f:
        f.write(f"\n{'='*50}\n")
        f.write(f"Timestamp: {datetime.now()}\n")
        f.write(f"Event Type: {event_type}\n")
        f.write(f"Data: {data}\n")
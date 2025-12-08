import sqlite3
import json
from datetime import datetime, timezone

DB_FILE = "webops_state.db"

def init_db():
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS workflow_state (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id TEXT,
                state_json TEXT,
                created_at TEXT,
                task_type TEXT
            )
        """)
        conn.commit()

def save_state(request_id, state):
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute(
            "INSERT INTO workflow_state (request_id, state_json, created_at, task_type) VALUES (?, ?, ?, ?)",
            (
                request_id,
                json.dumps(state),
                datetime.now(timezone.utc).isoformat(),
                state.get("task_type", ""),
            )
        )
        conn.commit()

def load_state(request_id):
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.execute(
            "SELECT state_json FROM workflow_state WHERE request_id = ? ORDER BY id DESC LIMIT 1",
            (request_id,)
        )
        row = cursor.fetchone()
        return json.loads(row[0]) if row else None

def load_history(request_id):
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.execute(
            "SELECT state_json FROM workflow_state WHERE request_id = ? ORDER BY id ASC",
            (request_id,)
        )
        return [json.loads(row[0]) for row in cursor.fetchall()]

def get_deployment_history():
    """Get all previous deployments with their services and ports for history awareness"""
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.execute(
            "SELECT state_json FROM workflow_state WHERE task_type = 'DEPLOY_SERVICE' ORDER BY id DESC LIMIT 50"
        )
        deployments = []
        for row in cursor.fetchall():
            try:
                state = json.loads(row[0])
                service = state.get("service")
                port = state.get("port")
                if service and port:
                    deployments.append({"service": service, "port": port})
            except:
                continue
        return deployments

def get_service_list():
    """Get list of all deployed services for context awareness"""
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.execute(
            "SELECT DISTINCT state_json FROM workflow_state WHERE task_type IN ('DEPLOY_SERVICE', 'ROLLBACK_VERSION', 'UPDATE_ENV') ORDER BY id DESC"
        )
        services = set()
        for row in cursor.fetchall():
            try:
                state = json.loads(row[0])
                service = state.get("service")
                if service:
                    services.add(service)
            except:
                continue
        return list(services)

def get_service_versions(service_name):
    """Get version history for a specific service"""
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.execute(
            "SELECT state_json FROM workflow_state WHERE task_type IN ('DEPLOY_SERVICE', 'ROLLBACK_VERSION') AND state_json LIKE ? ORDER BY id DESC LIMIT 10",
            (f'%"service": "{service_name}"%',)
        )
        versions = []
        for row in cursor.fetchall():
            try:
                state = json.loads(row[0])
                version = state.get("version")
                if version:
                    versions.append(version)
            except:
                continue
        return versions

init_db()

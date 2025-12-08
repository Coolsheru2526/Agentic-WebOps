from fastapi import FastAPI, Request
from langgraph.graph import StateGraph
from pydantic import BaseModel
from webops_agents.router_agent import router_fn
from webops_agents.devops_agent import devops_fn
from webops_agents.log_fetcher_agent import log_fetcher_fn
from webops_agents.gitops_fixer_agent import gitops_fixer_fn
from webops_agents.deployment_agent import deployment_fn
from webops_agents.final_summary_agent import summary_fn
from webops_agents.feedback_loop_agent import feedback_fn
from webops_agents.yaml_agent import k8s_yaml_agent_fn
from webops_orchestrator.state_db import save_state, load_state
from uuid import uuid4
import logging
import os
from dotenv import load_dotenv, set_key
from pathlib import Path

logging.basicConfig(level=logging.INFO)
app = FastAPI()
ENV_PATH = Path(__file__).parent / ".env"
if ENV_PATH.exists():
    load_dotenv(ENV_PATH)

class ProcessRequest(BaseModel):
    user_input: str

class BackendEnvConfig(BaseModel):
    GROQ_API_KEY: str | None = None
    GITHUB_API_KEY: str | None = None
    GITHUB_REPO: str | None = None
    DOCKERHUB_USERNAME: str | None = None
    DOCKERHUB_PASSWORD: str | None = None
    DOCKERHUB_REPO: str | None = None
    DOCKERFILE_DIR: str | None = None
    REPO_PATH: str | None = None


def make_serializable(obj):
    """Recursively convert state to JSON-serializable format"""
    if isinstance(obj, dict):
        return {k: make_serializable(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [make_serializable(item) for item in obj]
    elif isinstance(obj, (str, int, float, bool, type(None))):
        return obj
    else:
        # Convert non-serializable objects to string
        return str(obj)

# Pydantic model for request body
class ProcessRequest(BaseModel):
    user_input: str
    
    class Config:
        schema_extra = {
            "example": {
                "user_input": "Create and deploy new service named payment-service. Expose port 8000. Add to Kubernetes deployment files."
            }
        }

def memory_append_fn(agent_fn):
    # Decorator: wraps each agent to append input/output to history
    def wrapper(state: dict):
        # Before - create a serializable snapshot
        input_snapshot = make_serializable(state)
        state.setdefault('history', []).append({'input': input_snapshot})
        result = agent_fn(state)
        # After - create a serializable snapshot
        output_snapshot = make_serializable(result)
        state.setdefault('history', []).append({'output': output_snapshot})
        return result
    return wrapper

def build_graph():
    graph = StateGraph(state_schema=dict)

    graph.add_node('router', memory_append_fn(router_fn))
    graph.add_node('devops', memory_append_fn(devops_fn))
    graph.add_node('logfetch', memory_append_fn(log_fetcher_fn))
    graph.add_node('gitfixer', memory_append_fn(gitops_fixer_fn))
    graph.add_node('deploy', memory_append_fn(deployment_fn))
    graph.add_node('summary', memory_append_fn(summary_fn))
    graph.add_node('feedback', memory_append_fn(feedback_fn))
    graph.add_node('yaml', memory_append_fn(k8s_yaml_agent_fn))

    # Set entry point
    graph.set_entry_point('router')
    
    graph.add_edge('router', 'yaml')
    graph.add_edge('yaml', 'devops')
    graph.add_edge('devops', 'logfetch')
    graph.add_edge('logfetch', 'gitfixer')
    graph.add_edge('gitfixer', 'deploy')
    graph.add_edge('deploy', 'summary')
    graph.add_edge('summary', 'feedback')
    
    # Set exit point
    graph.set_finish_point('feedback')
    
    return graph.compile()

graph = build_graph()

@app.post('/process')
async def process(request_body: ProcessRequest):
    try:
        user_input = request_body.user_input
        
        if not user_input:
            return {'error': 'user_input is required', 'state': None}
        
        # Generate unique request ID for tracking
        request_id = str(uuid4())
        
        # Initialize state with user input and required fields
        state = {
            'user_input': user_input,
            'request_id': request_id,
            'history': [],
            'task_type': None,
            'service': None,
            'port': None,
            'env_key': None,
            'env_value': None,
            'version': None,
            'workflow_run_id': None,
            'current_logs': None,
            'analysis': None,
            'pr_url': None,
            'deployment_status': None,
            'final_summary': None,
            'retry_count': 0,
            'ask_user_approval': False
        }
        
        logging.info(f"Processing request {request_id}: {user_input}")
        
        # Invoke the graph with initial state
        result = graph.invoke(state)
        
        # Save state to database for persistence
        save_state(request_id, result)
        
        logging.info(f"Request {request_id} completed successfully")
        
        # Make state JSON-serializable to avoid recursion errors
        serializable_state = make_serializable(result)
        
        return {
            'request_id': request_id,
            'result': result.get('final_summary', 'No summary available'),
            'state': serializable_state
        }
    except Exception as e:
        logging.error(f"Error processing request: {str(e)}", exc_info=True)
        return {
            'error': str(e),
            'state': state if 'state' in locals() else None
        }

@app.post("/config")
async def update_config(cfg: BackendEnvConfig):
    """
    Create .env file if missing, and update keys received from frontend.
    """
    ENV_PATH = Path(".") / ".env"

    # Create file if missing
    if not ENV_PATH.exists():
        ENV_PATH.touch()
        logging.info("Created new .env file in project root")

    # Pydantic v2 replacement for cfg.dict(exclude_none=True)
    data = cfg.model_dump(exclude_none=True)

    # Write/update keys
    for key, value in data.items():
        set_key(str(ENV_PATH), key, value)
        os.environ[key] = value
        logging.info(f"Updated ENV: {key}")

    return {
        "ok": True,
        "updated_keys": list(data.keys())
    }

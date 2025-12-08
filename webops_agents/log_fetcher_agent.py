from langchain_groq import ChatGroq
from webops_agents.tools import fetch_logs_tool, analyze_logs
from dotenv import load_dotenv
import os
import logging
import yaml

load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
llm = ChatGroq(model="qwen/qwen3-32b", api_key=GROQ_API_KEY)

def log_fetcher_fn(state: dict) -> dict:
    logging.info("[LOG_FETCHER_AGENT] Starting log fetcher agent")
    runid = state.get("workflow_run_id")
    logging.info(f"[LOG_FETCHER_AGENT] Workflow run ID: {runid}")
    
    if not runid:
        logging.warning("[LOG_FETCHER_AGENT] No workflow_run_id found in state - cannot fetch logs")
        state["analysis"] = "No run id."
        return state
    
    logging.info(f"[LOG_FETCHER_AGENT] Fetching logs for workflow_run_id: {runid}")
    logs = fetch_logs_tool(runid)
    state["current_logs"] = logs
    logging.info(f"[LOG_FETCHER_AGENT] Logs fetched successfully, length: {len(logs)} characters")

    logging.info("[LOG_FETCHER_AGENT] Analyzing logs using LLM...")
    
    # Include context from state history
    history_context = ""
    if state.get("history"):
        recent_steps = state["history"][-3:]  # Last 3 steps for context
        history_context = f"\n\nRecent workflow steps for context:\n"
        for step in recent_steps:
            if isinstance(step, dict):
                step_info = step.get("output", step.get("input", {}))
                if isinstance(step_info, dict):
                    task = step_info.get("task_type", "")
                    service = step_info.get("service", "")
                    if task or service:
                        history_context += f"- {task}: {service}\n"
    
    prompt = (
        f"Analyze the following logs and return either 'success' or an error summary.\n"
        f"{history_context}\n"
        f"Logs:\n{logs}"
    )
    completion = llm.invoke(prompt)
    analysis = completion.content.strip()
    state["analysis"] = analysis
    logging.info(f"[LOG_FETCHER_AGENT] Log analysis completed: {analysis[:200]}...")
    
    # If error detected, read the workflow YAML file for GitOps fixer
    if "error" in analysis.lower():
        workflow_file = state.get("workflow_file", "deploy.yml")
        repo_path = os.getenv("REPO_PATH", ".")
        repo_path = repo_path.strip().strip('"').strip("'").strip()
        if repo_path.startswith('r"') or repo_path.startswith("r'"):
            repo_path = repo_path[2:-1] if repo_path.endswith('"') or repo_path.endswith("'") else repo_path[2:]
        repo_path = os.path.normpath(repo_path)
        
        workflow_path = os.path.join(repo_path, ".github", "workflows", workflow_file)
        logging.info(f"[LOG_FETCHER_AGENT] Error detected - reading workflow YAML from: {workflow_path}")
        
        if os.path.exists(workflow_path):
            try:
                with open(workflow_path, "r") as f:
                    workflow_yaml_content = f.read()
                state["workflow_yaml"] = workflow_yaml_content
                logging.info(f"[LOG_FETCHER_AGENT] Workflow YAML read successfully, length: {len(workflow_yaml_content)} characters")
            except Exception as e:
                logging.error(f"[LOG_FETCHER_AGENT] Failed to read workflow YAML: {str(e)}")
                state["workflow_yaml"] = "# Error reading workflow YAML"
        else:
            logging.warning(f"[LOG_FETCHER_AGENT] Workflow file not found: {workflow_path}")
            state["workflow_yaml"] = "# Workflow file not found"
    
    logging.info("[LOG_FETCHER_AGENT] Log fetcher agent completed")
    return state
from webops_agents.tools import trigger_workflow_tool
import logging

def devops_fn(state: dict) -> dict:
    logging.info("[DEVOPS_AGENT] Starting DevOps agent")
    task_type = state.get("task_type")
    logging.info(f"[DEVOPS_AGENT] Current task_type: {task_type}")
    
    # Task types that require workflow triggers
    workflow_trigger_tasks = [
        "RUN_PIPELINE",
        "DEPLOY",
        "DEPLOY_SERVICE",  # Deploying a new service
        "UPDATE_ENV",  # Updating environment variables requires rebuild
        "ROLLBACK_VERSION",  # Rolling back requires rollback workflow
        "FIX_PIPELINE",  # Fixing pipeline requires fix workflow
    ]
    
    # Task types that don't need workflow triggers
    no_trigger_tasks = [
        "CHECK_LOGS",  # Just fetches logs, no trigger needed
    ]
    
    if task_type in workflow_trigger_tasks:
        logging.info(f"[DEVOPS_AGENT] Task type '{task_type}' requires workflow trigger - calling trigger_workflow_tool")
        
        # Map task types to workflow files (same mapping as in tools.py)
        workflow_mapping = {
            "DEPLOY": "deploy.yml",
            "DEPLOY_SERVICE": "deploy.yml",
            "RUN_PIPELINE": "pipeline.yml",
            "FIX_PIPELINE": "fix_pipeline.yml",
            "ROLLBACK": "rollback.yml",
            "ROLLBACK_VERSION": "rollback.yml",
            "UPDATE_ENV": "pipeline.yml",
        }
        
        # Set workflow_file in state so GitOps fixer knows which file to fix
        workflow_file = workflow_mapping.get(task_type, "deploy.yml")
        state["workflow_file"] = workflow_file
        logging.info(f"[DEVOPS_AGENT] Set workflow_file to: {workflow_file}")
        
        try:
            workflow_run_id = trigger_workflow_tool(task_type)
            state["workflow_run_id"] = workflow_run_id
            logging.info(f"[DEVOPS_AGENT] Workflow triggered successfully, run_id: {workflow_run_id}")
        except Exception as e:
            logging.error(f"[DEVOPS_AGENT] Failed to trigger workflow for '{task_type}': {str(e)}")
            state["workflow_trigger_error"] = str(e)
    elif task_type in no_trigger_tasks:
        logging.info(f"[DEVOPS_AGENT] Task type '{task_type}' does not require workflow trigger - skipping")
    else:
        logging.warning(f"[DEVOPS_AGENT] Unknown task_type '{task_type}' - no workflow trigger configured")
    
    logging.info("[DEVOPS_AGENT] DevOps agent completed")
    return state
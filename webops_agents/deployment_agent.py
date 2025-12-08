from webops_agents.tools import deploy_service_tool
from dotenv import load_dotenv
import logging

load_dotenv()

def deployment_fn(state: dict) -> dict:
    logging.info("[DEPLOYMENT_AGENT] Starting deployment agent")
    task_type = state.get("task_type")
    analysis = state.get("analysis")
    logging.info(f"[DEPLOYMENT_AGENT] Current state - task_type: {task_type}, analysis: {analysis}")
    
    if task_type == "DEPLOY" and analysis == "success":
        logging.info("[DEPLOYMENT_AGENT] Conditions met for deployment - calling deploy_service_tool")
        status = deploy_service_tool()
        state["deployment_status"] = status
        logging.info(f"[DEPLOYMENT_AGENT] Deployment completed with status: {status[:100]}...")
    else:
        if task_type != "DEPLOY":
            logging.info(f"[DEPLOYMENT_AGENT] Skipping deployment - task_type is '{task_type}', not 'DEPLOY'")
        elif analysis != "success":
            logging.warning(f"[DEPLOYMENT_AGENT] Skipping deployment - analysis is '{analysis}', not 'success'")
    
    logging.info("[DEPLOYMENT_AGENT] Deployment agent completed")
    return state
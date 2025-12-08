from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from webops_orchestrator.state_db import get_deployment_history, get_service_list, get_service_versions
import os
import json
import re
import logging
import dotenv
dotenv.load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
llm = ChatGroq(model="qwen/qwen3-32b", api_key=GROQ_API_KEY)

def extract_json_from_text(text: str) -> dict:
    """Extract JSON from text, handling markdown code blocks and extra text."""
    if not text:
        return {}
    
    # Try to find JSON in markdown code blocks
    json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
    if json_match:
        text = json_match.group(1)
    
    # Try to find JSON object directly
    json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', text, re.DOTALL)
    if json_match:
        text = json_match.group(0)
    
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        logging.warning(f"Failed to parse JSON from: {text[:200]}")
        return {}

def router_fn(state: dict) -> dict:
    logging.info("[ROUTER_AGENT] Starting router agent with history-aware parameter extraction")
    
    # Get deployment history and service list for context awareness
    deployment_history = get_deployment_history()
    service_list = get_service_list()
    
    # Build comprehensive history context
    history_context = ""
    
    # Deployment history (ports)
    if deployment_history:
        history_list = [f"{d['service']}:{d['port']}" for d in deployment_history[:10]]
        history_context += f"\nPrevious deployments (service:port): {', '.join(history_list)}\n"
        used_ports = [d['port'] for d in deployment_history if d.get('port')]
        if used_ports:
            history_context += f"Used ports: {sorted(set(used_ports))}\n"
    
    # Service list for UPDATE_ENV and ROLLBACK_VERSION
    if service_list:
        history_context += f"\nExisting services: {', '.join(service_list[:20])}\n"
    
    print(f"[ROUTER_AGENT] History context: {history_context}")
    # Task-specific instructions
    task_instructions = """
Task-specific parameter extraction rules:
- DEPLOY_SERVICE: Extract service name and port. If port missing, assign new port (8000+) avoiding conflicts.
- UPDATE_ENV: Extract service name, env_key, and env_value. Service must exist in existing services list.
- ROLLBACK_VERSION: Extract service name and version. If version missing, use 'latest' or infer from context.
- RUN_PIPELINE: No specific parameters needed.
- FIX_PIPELINE: No specific parameters needed.
- CHECK_LOGS: No specific parameters needed.
"""
    
    logging.info(f"[ROUTER_AGENT] History context prepared: {len(history_context)} chars")
    
    PROMPT = (
        "You are an intelligent DevOps router. Analyze the user's request and extract all relevant parameters.\n\n"
        "Task types: DEPLOY_SERVICE, UPDATE_ENV, ROLLBACK_VERSION, RUN_PIPELINE, FIX_PIPELINE, CHECK_LOGS\n\n"
        f"{history_context}\n"
        f"{task_instructions}\n"
        "Extract parameters intelligently:\n"
        "- For service names: Look for service names in the request, match against existing services if applicable\n"
        "- For ports: Extract explicit port numbers, or infer from context (e.g., 'port 8000' = 8000)\n"
        "- For versions: Extract version tags (v1.0, 1.2.3, latest, etc.) or infer from context\n"
        "- For env vars: Extract key=value pairs or KEY and VALUE separately\n"
        "- If parameters are missing, use null in JSON but try to infer from context when possible\n\n"
        "Respond ONLY with valid JSON, no additional text. Example formats:\n"
        "DEPLOY_SERVICE: {{ \"task_type\": \"DEPLOY_SERVICE\", \"service\": \"payment-service\", \"port\":, \"env_key\": null, \"env_value\": null, \"version\": null }}\n"
        "UPDATE_ENV: {{ \"task_type\": \"UPDATE_ENV\", \"service\": \"user-service\", \"port\": null, \"env_key\": \"USER_LIMIT\", \"env_value\": \"500\", \"version\": null }}\n"
        "ROLLBACK_VERSION: {{ \"task_type\": \"ROLLBACK_VERSION\", \"service\": \"api-gateway\", \"port\": null, \"env_key\": null, \"env_value\": null, \"version\": \"v0.9\" }}\n\n"
        "User input: {user_input}"
    )
    
    prompt = ChatPromptTemplate.from_template(PROMPT)
    chain = prompt | llm
    
    try:
        result = chain.invoke({"user_input": state["user_input"]}).content
        logging.info(f"[ROUTER_AGENT] Router LLM response: {result[:200]}")
        
        info = extract_json_from_text(result)
        task_type = info.get("task_type")
        
        # Post-process based on task type with intelligent fallbacks
        if task_type == "DEPLOY_SERVICE":
            # Auto-assign port if missing
            if not info.get("port"):
                used_ports = [d['port'] for d in deployment_history if d.get('port') and isinstance(d.get('port'), (int, str))]
                used_ports_int = [int(p) for p in used_ports if str(p).isdigit()]
                next_port = 8000
                while next_port in used_ports_int:
                    next_port += 1
                info["port"] = next_port
                logging.info(f"[ROUTER_AGENT] Auto-assigned port {next_port} for service {info.get('service')}")
        
        elif task_type == "UPDATE_ENV":
            # Validate service exists, suggest if missing
            service = info.get("service")
            if service and service not in service_list:
                logging.warning(f"[ROUTER_AGENT] Service '{service}' not found in existing services. Available: {service_list[:5]}")
                # Try to find similar service name
                for existing_service in service_list:
                    if service.lower() in existing_service.lower() or existing_service.lower() in service.lower():
                        info["service"] = existing_service
                        logging.info(f"[ROUTER_AGENT] Matched '{service}' to existing service '{existing_service}'")
                        break
        
        elif task_type == "ROLLBACK_VERSION":
            # If version is missing, try to infer or use 'latest'
            service = info.get("service")
            if service and not info.get("version"):
                # Try to get version history for this service
                versions = get_service_versions(service)
                if versions:
                    # Suggest latest version from history
                    info["version"] = versions[0] if versions else "latest"
                    logging.info(f"[ROUTER_AGENT] Inferred version '{info['version']}' for service '{service}' from history")
                else:
                    info["version"] = "latest"
                    logging.info(f"[ROUTER_AGENT] No version history found, using 'latest' for service '{service}'")
            
            # Validate service exists
            if service and service not in service_list:
                logging.warning(f"[ROUTER_AGENT] Service '{service}' not found in existing services for rollback")
        
        # Set defaults for missing fields
        defaults = {
            "task_type": None,
            "service": None,
            "port": None,
            "env_key": None,
            "env_value": None,
            "version": None
        }
        
        # Update state with extracted info, keeping defaults for missing values
        for key, default_value in defaults.items():
            state[key] = info.get(key, default_value)
        
        logging.info(
            f"[ROUTER_AGENT] Router extracted - task_type={state.get('task_type')}, "
            f"service={state.get('service')}, port={state.get('port')}, "
            f"env_key={state.get('env_key')}, env_value={state.get('env_value')}, "
            f"version={state.get('version')}"
        )
        
    except Exception as e:
        logging.error(f"[ROUTER_AGENT] Error in router agent: {str(e)}")
        # Set defaults on error
        state["task_type"] = None
    
    return state
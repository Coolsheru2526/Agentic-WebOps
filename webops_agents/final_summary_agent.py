from langchain_groq import ChatGroq
import os
from dotenv import load_dotenv
import logging

load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
llm = ChatGroq(model="qwen/qwen3-32b", api_key=GROQ_API_KEY)

import re

def clean_llm_output(text: str) -> str:

    if not isinstance(text, str):
        text = str(text)

    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)

    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)

    return text.strip()


def summary_fn(state: dict) -> dict:
    logging.info("[SUMMARY_AGENT] Starting final summary agent")
    
    analysis = state.get('analysis')
    logs = state.get('current_logs')
    pr_url = state.get('pr_url')
    deployment_status = state.get('deployment_status')
    
    logging.info(f"[SUMMARY_AGENT] Gathering summary data - analysis: {analysis}, PR: {pr_url}, deployment: {deployment_status}")
    logging.info(f"[SUMMARY_AGENT] Logs length: {len(str(logs))} characters")
    
    # Include workflow history for context
    history_summary = ""
    if state.get("history"):
        key_steps = []
        for step in state["history"]:
            if isinstance(step, dict):
                step_info = step.get("output", step.get("input", {}))
                if isinstance(step_info, dict):
                    task = step_info.get("task_type", "")
                    service = step_info.get("service", "")
                    if task:
                        key_steps.append(f"{task}" + (f" ({service})" if service else ""))
        if key_steps:
            history_summary = f"\nWorkflow steps executed: {' -> '.join(key_steps[-5:])}\n"
    
    prompt = (
        "Summarize the following workflow execution in a clear, user-friendly way:\n"
        f"{history_summary}"
        f"Status: {analysis}\n"
        f"Logs preview: {str(logs)[:500] if logs else 'No logs'}\n"
        f"PR: {pr_url if pr_url else 'No PR created'}\n"
        f"Deployment: {deployment_status if deployment_status else 'Not deployed'}\n"
        "Provide a comprehensive summary of what was done, any issues encountered, and the final status."
    )
    
    logging.info("[SUMMARY_AGENT] Invoking LLM to generate final summary...")
    completion = llm.invoke(prompt)
    raw_text = getattr(completion, "content", str(completion))
    final_summary = clean_llm_output(raw_text)
    state["final_summary"] = final_summary
    logging.info(f"[SUMMARY_AGENT] Final summary generated, length: {len(final_summary)} characters")
    logging.info(f"[SUMMARY_AGENT] Summary preview: {final_summary[:200]}...")
    logging.info("[SUMMARY_AGENT] Final summary agent completed")
    return state

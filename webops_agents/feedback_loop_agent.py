import logging

def feedback_fn(state: dict) -> dict:
    logging.info("[FEEDBACK_LOOP_AGENT] Starting feedback loop agent")
    retry_count = state.get("retry_count", 0)
    analysis = state.get("analysis", "")
    logging.info(f"[FEEDBACK_LOOP_AGENT] Current state - retry_count: {retry_count}, analysis: {analysis[:100]}...")
    
    if "error" in analysis and retry_count < 2:
        logging.warning(f"[FEEDBACK_LOOP_AGENT] Error detected and retry_count ({retry_count}) < 2 - requesting user approval")
        state["ask_user_approval"] = True
    else:
        if "error" not in analysis:
            logging.info("[FEEDBACK_LOOP_AGENT] No error in analysis - no approval needed")
        else:
            logging.info(f"[FEEDBACK_LOOP_AGENT] Error detected but retry_count ({retry_count}) >= 2 - max retries reached")
    
    logging.info("[FEEDBACK_LOOP_AGENT] Feedback loop agent completed")
    return state
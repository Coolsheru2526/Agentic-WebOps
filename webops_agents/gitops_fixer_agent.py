from langchain_groq import ChatGroq
from webops_agents.tools import create_pr
from dotenv import load_dotenv
import os
import logging
import re
import yaml

load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
llm = ChatGroq(model="qwen/qwen3-32b", api_key=GROQ_API_KEY)

def extract_yaml_from_text(text: str) -> str:
    """Extract YAML from text, handling markdown code blocks, reasoning text, and extra content."""
    if not text:
        return ""
    
    # Remove any reasoning/thinking blocks (like <think> or similar patterns)
    # Handle various formats: <think>...</think>, [redacted_reasoning]...[/redacted_reasoning], etc.
    # Also handle cases where there's no closing tag - remove everything from <think> until we find YAML
    
    # First, try to remove complete blocks with closing tags
    text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'\[redacted_reasoning\].*?\[/redacted_reasoning\]', '', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<reasoning>.*?</reasoning>', '', text, flags=re.DOTALL | re.IGNORECASE)
    
    # Handle <think> without closing tag - remove from that point until YAML starts
    if '<think>' in text.lower():
        # Find the position of <think> and remove everything from there until we find YAML
        lines = text.split('\n')
        cleaned_lines = []
        skip_until_yaml = False
        for line in lines:
            if '<think>' in line.lower():
                skip_until_yaml = True
                continue
            if skip_until_yaml:
                # Check if this line starts YAML content
                stripped = line.strip()
                if stripped.startswith('name:') or stripped.startswith('on:') or stripped.startswith('jobs:') or stripped.startswith('```'):
                    skip_until_yaml = False
                    cleaned_lines.append(line)
                # Otherwise skip this line
            else:
                cleaned_lines.append(line)
        text = '\n'.join(cleaned_lines)
    
    # Remove any remaining standalone reasoning tags (but preserve YAML content)
    text = re.sub(r'<think>', '', text, flags=re.IGNORECASE)
    
    # Try to find YAML in markdown code blocks (```yaml or ```)
    yaml_match = re.search(r'```(?:yaml)?\s*(.*?)\s*```', text, re.DOTALL)
    if yaml_match:
        text = yaml_match.group(1)
    
    # If no code block found, try to find YAML content starting with common YAML patterns
    # Look for lines starting with 'name:', 'on:', 'jobs:', etc. (common GitHub Actions patterns)
    lines = text.split('\n')
    yaml_start = None
    for i, line in enumerate(lines):
        stripped = line.strip()
        # Common YAML workflow patterns
        if stripped.startswith('name:') or stripped.startswith('on:') or stripped.startswith('jobs:'):
            yaml_start = i
            break
    
    if yaml_start is not None:
        lines = lines[yaml_start:]
    
    # Clean up the text - remove any leading/trailing non-YAML content (like explanations)
    # Keep only lines that look like YAML (start with key: or are indented)
    cleaned_lines = []
    in_yaml = False
    for line in lines:
        stripped = line.strip()
        # Skip empty lines at the start
        if not in_yaml and not stripped:
            continue
        # Start capturing when we see YAML-like content
        if not in_yaml and (stripped.startswith('name:') or stripped.startswith('on:') or 
                           stripped.startswith('jobs:') or stripped.startswith('workflow_dispatch:')):
            in_yaml = True
        if in_yaml:
            cleaned_lines.append(line)
    
    if cleaned_lines:
        text = '\n'.join(cleaned_lines)
    else:
        # Fallback: use the original text if we couldn't find YAML patterns
        text = '\n'.join(lines)
    
    return text.strip()

def clean_yaml_quotes(yaml_content: str) -> str:
    """Remove unnecessary quotes from YAML values while preserving required ones."""
    lines = yaml_content.split('\n')
    cleaned_lines = []
    
    for line in lines:
        # Skip comment lines
        if line.strip().startswith('#'):
            cleaned_lines.append(line)
            continue
        
        # Pattern to match key: "value" or key: 'value' (handles both single and double quotes)
        # Match lines like: key: "value" or key: 'value' or key: "value" # comment
        match = re.match(r'^(\s*)([^:]+):\s*(["\'])(.*?)\3(\s*(?:#.*)?)$', line)
        if match:
            indent = match.group(1)
            key = match.group(2).strip()
            quote = match.group(3)
            value = match.group(4)
            trailing = match.group(5)
            
            # Check if value needs quotes (contains special chars, spaces, or reserved words)
            # YAML requires quotes for values containing: :, {, }, [, ], |, >, &, *, ?, #, @, `, !, %, etc.
            needs_quotes = (
                # Special characters that require quotes
                ':' in value or '{' in value or '}' in value or 
                '[' in value or ']' in value or '|' in value or 
                '>' in value or '&' in value or '*' in value or 
                '?' in value or '#' in value or '@' in value or
                '`' in value or '!' in value or '%' in value or
                # Spaces require quotes
                ' ' in value or '\t' in value or
                # Reserved words that might be interpreted as booleans/null
                value.lower() in ('true', 'false', 'null', 'yes', 'no', 'on', 'off') or
                # Numbers (keep quotes if they're meant to be strings)
                (value.replace('.', '').replace('-', '').replace('+', '').isdigit() and 
                 not value.replace('.', '').replace('-', '').replace('+', '').isdigit()) or
                # GitHub Actions expressions
                value.startswith('${{') or '{{' in value or '}}' in value or
                # Paths and URLs (often have special chars)
                '/' in value or '\\' in value or '://' in value
            )
            
            # Simple string values (alphanumeric, hyphens, underscores) don't need quotes
            is_simple_string = re.match(r'^[a-zA-Z0-9_-]+$', value)
            
            if is_simple_string and not needs_quotes:
                # Remove quotes for simple strings
                cleaned_lines.append(f"{indent}{key}: {value}{trailing}")
            else:
                # Keep quotes for complex values
                cleaned_lines.append(line)
        else:
            # No quotes to remove, keep line as is
            cleaned_lines.append(line)
    
    return '\n'.join(cleaned_lines)

def gitops_fixer_fn(state: dict) -> dict:
    logging.info("[GITOPS_FIXER_AGENT] Starting GitOps fixer agent")
    analysis = state.get("analysis", "")
    logging.info(f"[GITOPS_FIXER_AGENT] Current analysis: {analysis[:200]}...")
    
    if "error" not in analysis:
        logging.info("[GITOPS_FIXER_AGENT] No error detected in analysis - skipping fix")
        return state  # skip if no error

    logging.info("[GITOPS_FIXER_AGENT] Error detected - generating fix using LLM")
    old_yaml = state.get("workflow_yaml", "# old GitHub Actions YAML")
    logging.info(f"[GITOPS_FIXER_AGENT] Original YAML length: {len(old_yaml)} characters")
    
    # Determine which workflow file needs fixing (default to deploy.yml)
    workflow_file = state.get("workflow_file", "deploy.yml")
    logging.info(f"[GITOPS_FIXER_AGENT] Target workflow file: {workflow_file}")
    
    # Include context from logs and history
    logs_context = state.get("current_logs", "")
    if logs_context:
        logs_preview = logs_context[:500] if len(logs_context) > 500 else logs_context
    
    history_context = ""
    if state.get("history"):
        recent_steps = state["history"][-2:]  # Last 2 steps
        history_context = "\n\nRecent workflow context:\n"
        for step in recent_steps:
            if isinstance(step, dict):
                step_info = step.get("output", step.get("input", {}))
                if isinstance(step_info, dict):
                    service = step_info.get("service", "")
                    task = step_info.get("task_type", "")
                    if service or task:
                        history_context += f"- {task}: {service}\n"
    
    prompt = (
        f"The following YAML workflow has an error. Error details: {state['analysis']}\n"
        f"{history_context}\n"
        f"Relevant log excerpt: {logs_preview if 'logs_preview' in locals() else 'N/A'}\n\n"
        f"Workflow YAML to fix:\n{old_yaml}\n\n"
        f"Fix the YAML workflow based on the error and context provided.\n"
        f"IMPORTANT: Return ONLY the corrected YAML content. Do NOT include any explanations, reasoning, or markdown formatting. "
        f"Start directly with the YAML (e.g., 'name:' or 'on:'). Do not use quotes around simple string values unless necessary."
    )
    logging.info("[GITOPS_FIXER_AGENT] Invoking LLM to generate fixed YAML...")
    completion = llm.invoke(prompt)
    raw_response = completion.content.strip()
    logging.info(f"[GITOPS_FIXER_AGENT] LLM raw response length: {len(raw_response)} characters")
    logging.info(f"[GITOPS_FIXER_AGENT] LLM raw response preview: {raw_response[:300]}...")
    
    # Extract YAML from response (removes reasoning, markdown, etc.)
    fixed_yaml = extract_yaml_from_text(raw_response)
    logging.info(f"[GITOPS_FIXER_AGENT] Extracted YAML length: {len(fixed_yaml)} characters")
    
    # Clean unnecessary quotes from YAML
    fixed_yaml = clean_yaml_quotes(fixed_yaml)
    logging.info(f"[GITOPS_FIXER_AGENT] Cleaned YAML length: {len(fixed_yaml)} characters")
    
    # Validate YAML is parseable
    try:
        yaml.safe_load(fixed_yaml)
        logging.info("[GITOPS_FIXER_AGENT] YAML validation passed")
    except yaml.YAMLError as e:
        logging.warning(f"[GITOPS_FIXER_AGENT] YAML validation warning: {str(e)}")
        # Continue anyway, let GitHub Actions validate it
    
    state["fixed_yaml"] = fixed_yaml
    logging.info(f"[GITOPS_FIXER_AGENT] Final fixed YAML length: {len(fixed_yaml)} characters")
    
    logging.info("[GITOPS_FIXER_AGENT] Creating pull request with fixed YAML...")
    pr_url = create_pr(fixed_yaml, workflow_file=workflow_file)  # Pass workflow_file
    state["pr_url"] = pr_url
    logging.info(f"[GITOPS_FIXER_AGENT] PR created successfully: {pr_url}")
    logging.info("[GITOPS_FIXER_AGENT] GitOps fixer agent completed")
    return state
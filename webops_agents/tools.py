import requests
import os
import subprocess
import logging
import time
import zipfile
import io
from dotenv import load_dotenv
try:
    import git
    from git import Repo
except ImportError:
    logging.error("[TOOLS] GitPython not installed. Install with: uv pip install GitPython")
    raise
load_dotenv()

# Config (place your real secrets here or, better, use environment variables!)
GITHUB_API_KEY = os.getenv("GITHUB_API_KEY")
GITHUB_REPO = os.getenv("GITHUB_REPO")
# PIPELINE_API is no longer used - we use GitHub Actions API directly

def trigger_workflow_tool(task_type):
    """
    Triggers CI/CD workflows for different high-level WebOps tasks via GitHub Actions API.
    Supported: DEPLOY, RUN_PIPELINE, CHECK_LOGS, FIX_PIPELINE, ROLLBACK.
    Assumes you have workflows named accordingly (e.g. deploy.yml, pipeline.yml, fix_pipeline.yml, rollback.yml).
    """
    logging.info(f"[TOOLS] trigger_workflow_tool called with task_type: {task_type}")
    
    headers = {
        "Authorization": f"token {GITHUB_API_KEY}",
        "Accept": "application/vnd.github.v3+json"
    }
    ref = "main"  # Or pull from os.getenv("GIT_REF", "main")

    # Map task types to workflow files
    workflow_mapping = {
        "DEPLOY": "deploy.yml",
        "DEPLOY_SERVICE": "deploy.yml",  # Deploy service triggers deploy workflow
        "RUN_PIPELINE": "pipeline.yml",
        "FIX_PIPELINE": "fix_pipeline.yml",
        "ROLLBACK": "rollback.yml",
        "ROLLBACK_VERSION": "rollback.yml",  # Rollback version triggers rollback workflow
        "UPDATE_ENV": "pipeline.yml",  # Update env triggers pipeline to rebuild/redeploy
    }
    
    if task_type in workflow_mapping:
        workflow = workflow_mapping[task_type]
    elif task_type == "CHECK_LOGS":
        logging.info("[TOOLS] CHECK_LOGS task - returning placeholder (no workflow to trigger)")
        return "check-logs-placeholder"
    else:
        logging.warning(f"[TOOLS] Unknown task_type: {task_type}, returning 'unknown-task'")
        return "unknown-task"

    url = f"https://api.github.com/repos/{GITHUB_REPO}/actions/workflows/{workflow}/dispatches"
    logging.info(f"[TOOLS] Triggering GitHub workflow: {workflow} for repo: {GITHUB_REPO}")

    try:
        resp = requests.post(
            url,
            headers=headers,
            json={"ref": ref},
            timeout=30,
        )
        resp.raise_for_status()
        logging.info(f"[TOOLS] Successfully triggered workflow: {workflow}, status: {resp.status_code}")
    except requests.exceptions.RequestException as e:
        logging.error(f"[TOOLS] Failed to trigger workflow {workflow}: {str(e)}")
        raise

    # Fetch the actual workflow run ID after triggering
    # Wait a moment for GitHub to register the workflow run
    logging.info("[TOOLS] Waiting for GitHub to register workflow run...")
    time.sleep(2)  # Give GitHub a moment to create the run
    
    # Get the latest workflow run for this workflow
    runs_url = f"https://api.github.com/repos/{GITHUB_REPO}/actions/workflows/{workflow}/runs"
    try:
        # First try to get in-progress runs
        runs_resp = requests.get(
            runs_url,
            headers=headers,
            params={"per_page": 1, "status": "in_progress"},
            timeout=30
        )
        runs_resp.raise_for_status()
        runs_data = runs_resp.json()
        
        if runs_data.get("workflow_runs"):
            workflow_run_id = runs_data["workflow_runs"][0]["id"]
            logging.info(f"[TOOLS] Found workflow run ID (in_progress): {workflow_run_id}")
            return str(workflow_run_id)
        
        # Fallback: try to get any recent run
        logging.info("[TOOLS] No in-progress runs found, checking latest runs...")
        runs_resp = requests.get(
            runs_url,
            headers=headers,
            params={"per_page": 1},
            timeout=30
        )
        runs_resp.raise_for_status()
        runs_data = runs_resp.json()
        if runs_data.get("workflow_runs"):
            workflow_run_id = runs_data["workflow_runs"][0]["id"]
            logging.info(f"[TOOLS] Found workflow run ID (latest): {workflow_run_id}")
            return str(workflow_run_id)
    except Exception as e:
        logging.warning(f"[TOOLS] Could not fetch workflow run ID: {str(e)}, using placeholder")
    
    # Fallback to placeholder if we can't get the real ID
    workflow_id = f"{task_type.lower()}-workflow-triggered"
    logging.warning(f"[TOOLS] Returning placeholder workflow_run_id: {workflow_id}")
    return workflow_id

def fetch_logs_tool(workflow_run_id):
    """Fetch logs from GitHub Actions API"""
    logging.info(f"[TOOLS] fetch_logs_tool called with workflow_run_id: {workflow_run_id}")
    
    # Check if it's a placeholder ID
    if not workflow_run_id.isdigit():
        logging.warning(f"[TOOLS] workflow_run_id '{workflow_run_id}' appears to be a placeholder, cannot fetch real logs")
        return f"Placeholder workflow ID: {workflow_run_id}. Real logs not available. Please ensure workflow was triggered successfully."
    
    headers = {
        "Authorization": f"token {GITHUB_API_KEY}",
        "Accept": "application/vnd.github.v3+json"
    }
    
    # GitHub Actions API endpoint for workflow run logs
    logs_url = f"https://api.github.com/repos/{GITHUB_REPO}/actions/runs/{workflow_run_id}/logs"
    logging.info(f"[TOOLS] Fetching logs from GitHub Actions: {logs_url}")
    
    try:
        resp = requests.get(logs_url, headers=headers, timeout=30)
        resp.raise_for_status()
        
        # GitHub returns logs as a zip file, we need to extract it
        if resp.headers.get('content-type', '').startswith('application/zip') or resp.headers.get('content-type', '').startswith('application/x-zip'):
            logging.info("[TOOLS] GitHub returned logs as zip file - extracting...")
            zip_file = zipfile.ZipFile(io.BytesIO(resp.content))
            # Extract all log files and concatenate
            log_content = []
            for name in sorted(zip_file.namelist()):
                try:
                    content = zip_file.read(name).decode('utf-8', errors='ignore')
                    log_content.append(f"=== {name} ===\n")
                    log_content.append(content)
                    log_content.append("\n")
                except Exception as e:
                    logging.warning(f"[TOOLS] Could not extract log file {name}: {str(e)}")
            logs = '\n'.join(log_content)
        else:
            # If not a zip file, return as text
            logs = resp.text
        
        log_length = len(logs)
        logging.info(f"[TOOLS] Successfully fetched logs, length: {log_length} characters")
        return logs
    except requests.exceptions.RequestException as e:
        logging.error(f"[TOOLS] Failed to fetch logs from GitHub Actions: {str(e)}")
        # Return error message instead of raising to allow workflow to continue
        return f"Error fetching logs from GitHub Actions: {str(e)}"

def analyze_logs(logs):
    """
    Return success if no errors, otherwise return matching error lines or a concise summary.
    """
    logging.info("[TOOLS] analyze_logs called - analyzing log content")
    lines = logs.splitlines()
    error_lines = [line for line in lines if 'error' in line.lower()]
    
    if error_lines:
        error_count = len(error_lines)
        logging.warning(f"[TOOLS] Found {error_count} error line(s) in logs")
        result = f"error: {' | '.join(error_lines)}"
        logging.info(f"[TOOLS] Analysis result: {result[:200]}...")
        return result
    
    logging.info("[TOOLS] No errors found in logs - returning 'success'")
    return "success"

def create_pr(fixed_yaml, workflow_file="deploy.yml"):
    """
    Create a GitHub Pull Request with fixed YAML.
    Steps:
    1. Create a new branch
    2. Write fixed YAML to workflow file
    3. Commit and push branch
    4. Create PR from that branch
    """
    logging.info(f"[TOOLS] create_pr called - creating PR for repo: {GITHUB_REPO}")
    logging.info(f"[TOOLS] Fixed YAML length: {len(fixed_yaml)} characters")
    logging.info(f"[TOOLS] Target workflow file: {workflow_file}")
    
    # Get repo path from environment
    repo_path = os.getenv("REPO_PATH", ".")
    repo_path = repo_path.strip().strip('"').strip("'").strip()
    if repo_path.startswith('r"') or repo_path.startswith("r'"):
        repo_path = repo_path[2:-1] if repo_path.endswith('"') or repo_path.endswith("'") else repo_path[2:]
    repo_path = os.path.normpath(repo_path)
    
    if not os.path.exists(repo_path):
        logging.error(f"[TOOLS] Repository path does not exist: {repo_path}")
        raise ValueError(f"Repository path not found: {repo_path}")
    
    if not os.path.exists(os.path.join(repo_path, ".git")):
        logging.error(f"[TOOLS] Path is not a git repository: {repo_path}")
        raise ValueError(f"Path is not a git repository: {repo_path}")
    
    try:
        repo = Repo(repo_path)
        logging.info(f"[TOOLS] Successfully initialized git repository at: {repo_path}")
        
        # Ensure we're on main branch first
        if repo.head.is_detached:
            repo.git.checkout("main")
        else:
            current_branch = repo.active_branch.name
            if current_branch != "main":
                repo.git.checkout("main")
                logging.info(f"[TOOLS] Switched from {current_branch} to main")
        
        # Pull latest changes
        try:
            origin = repo.remote(name="origin")
            origin.pull()
            logging.info("[TOOLS] Pulled latest changes from origin/main")
        except Exception as e:
            logging.warning(f"[TOOLS] Could not pull from origin: {str(e)}")
        
        # Create a new branch for the fix
        branch_name = f"autofix-{int(time.time())}"  # Unique branch name with timestamp
        logging.info(f"[TOOLS] Creating new branch: {branch_name}")
        
        # Create and checkout new branch
        new_branch = repo.create_head(branch_name)
        new_branch.checkout()
        logging.info(f"[TOOLS] Checked out branch: {branch_name}")
        
        # Write fixed YAML to workflow file
        workflows_dir = os.path.join(repo_path, ".github", "workflows")
        os.makedirs(workflows_dir, exist_ok=True)
        workflow_path = os.path.join(workflows_dir, workflow_file)
        
        logging.info(f"[TOOLS] Writing fixed YAML to: {workflow_path}")
        with open(workflow_path, "w") as f:
            f.write(fixed_yaml)
        
        # Stage, commit, and push
        repo.index.add([workflow_path])
        commit_message = f"Automated fix for {workflow_file} workflow"
        repo.index.commit(commit_message)
        logging.info(f"[TOOLS] Committed changes: {commit_message}")
        
        # Push branch to origin
        origin = repo.remote(name="origin")
        origin.push(branch_name, set_upstream=True)
        logging.info(f"[TOOLS] Pushed branch {branch_name} to origin")
        
        # Wait a moment for GitHub to register the branch
        time.sleep(2)
        
        # Now create the PR
        resp = requests.post(
            f"https://api.github.com/repos/{GITHUB_REPO}/pulls",
            headers={
                "Authorization": f"token {GITHUB_API_KEY}",
                "Accept": "application/vnd.github.v3+json"
            },
            json={
                "title": f"Automated fix for {workflow_file}",
                "head": branch_name,  # Use the branch we just created
                "base": "main",
                "body": f"This PR was created automatically to fix errors in {workflow_file}.\n\nFixed YAML:\n```yaml\n{fixed_yaml[:500]}...\n```",
            },
            timeout=30,
        )
        resp.raise_for_status()
        pr_url = resp.json()["html_url"]
        logging.info(f"[TOOLS] Successfully created PR: {pr_url}")
        
        # Switch back to main branch
        repo.git.checkout("main")
        logging.info("[TOOLS] Switched back to main branch")
        
        return pr_url
        
    except git.exc.GitCommandError as e:
        logging.error(f"[TOOLS] Git command error: {str(e)}")
        raise
    except requests.exceptions.RequestException as e:
        logging.error(f"[TOOLS] Failed to create PR: {str(e)}")
        if hasattr(e, 'response') and e.response is not None:
            logging.error(f"[TOOLS] GitHub API error response: {e.response.text}")
        raise
    except Exception as e:
        logging.error(f"[TOOLS] Unexpected error in create_pr: {str(e)}")
        raise

def deploy_service_tool():
    """
    Builds and pushes a Docker image to DockerHub. Assumes Docker is installed and Dockerfile is present.
    Uses DOCKERHUB_USERNAME, DOCKERHUB_PASSWORD, and DOCKERHUB_REPO env vars.
    """
    logging.info("[TOOLS] deploy_service_tool called - starting Docker deployment")
    username = os.getenv("DOCKERHUB_USERNAME")
    password = os.getenv("DOCKERHUB_PASSWORD")
    repo = os.getenv("DOCKERHUB_REPO")  # e.g. "username/repo:tag"
    dockerfile_dir = os.getenv("DOCKERFILE_DIR", ".")
    
    logging.info(f"[TOOLS] DockerHub config - username: {username}, repo: {repo}, dir: {dockerfile_dir}")
    
    if not all([username, password, repo]):
        error_msg = "Missing DockerHub credentials or repo env vars."
        logging.error(f"[TOOLS] {error_msg}")
        return error_msg
    
    try:
        # Docker login
        logging.info("[TOOLS] Step 1/3: Logging into DockerHub...")
        result = subprocess.run([
            "docker", "login", "--username", username, "--password-stdin"
        ], input=password.encode(), cwd=dockerfile_dir, capture_output=True)
        if result.returncode != 0:
            error_msg = f"Docker login failed: {result.stderr.decode()}"
            logging.error(f"[TOOLS] {error_msg}")
            return error_msg
        logging.info("[TOOLS] DockerHub login successful")
        
        # Build
        logging.info(f"[TOOLS] Step 2/3: Building Docker image '{repo}'...")
        result = subprocess.run([
            "docker", "build", "-t", repo, "."
        ], cwd=dockerfile_dir, capture_output=True)
        if result.returncode != 0:
            error_msg = f"Docker build failed: {result.stderr.decode()}"
            logging.error(f"[TOOLS] {error_msg}")
            return error_msg
        logging.info("[TOOLS] Docker build successful")
        
        # Push
        logging.info(f"[TOOLS] Step 3/3: Pushing Docker image '{repo}' to DockerHub...")
        result = subprocess.run([
            "docker", "push", repo
        ], cwd=dockerfile_dir, capture_output=True)
        if result.returncode != 0:
            error_msg = f"Docker push failed: {result.stderr.decode()}"
            logging.error(f"[TOOLS] {error_msg}")
            return error_msg
        success_msg = f"Docker image {repo} pushed to DockerHub successfully."
        logging.info(f"[TOOLS] {success_msg}")
        return success_msg
    except FileNotFoundError:
        error_msg = "Docker is not installed or not found in PATH."
        logging.error(f"[TOOLS] {error_msg}")
        return error_msg
    except Exception as e:
        error_msg = f"Deployment via DockerHub failed: {str(e)}"
        logging.error(f"[TOOLS] {error_msg}")
        return error_msg
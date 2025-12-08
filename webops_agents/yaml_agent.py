import os
import yaml
from git import Repo
from dotenv import load_dotenv
import logging

load_dotenv()

import logging
from typing import Tuple


def remove_trailing_on(yaml_text):
    """Remove trailing duplicate 'on:' block appearing at bottom of the YAML file"""
    lines = yaml_text.rstrip().split("\n")

    # Walk backwards to find the trailing 'on:' block
    i = len(lines) - 1

    # Move upward while lines are indented (part of the block)
    while i >= 0 and (lines[i].startswith(" ") or lines[i].startswith("\t")):
        i -= 1

    # Now check if this line is "'on':" or "on:"
    if i >= 0 and lines[i].strip() in ("on:", "'on':"):
        # Remove the entire block
        return "\n".join(lines[:i])

    return yaml_text

def update_deploy_workflow(repo_path, service, port, dockerhub_username, repo):
    """Update GitHub Actions deploy.yml workflow to include new service using matrix strategy"""
    workflows_dir = os.path.join(repo_path, ".github", "workflows")
    deploy_workflow_path = os.path.join(workflows_dir, "deploy.yml")
    
    logging.info(f"[YAML_AGENT] Updating deploy.yml workflow for service: {service}")
    
    # Create .github/workflows directory if it doesn't exist
    os.makedirs(workflows_dir, exist_ok=True)
    
    # Try to parse as YAML first, fallback to string manipulation
    workflow_yaml = None
    try:
        if os.path.exists(deploy_workflow_path):
            logging.info(f"[YAML_AGENT] Reading existing deploy.yml from: {deploy_workflow_path}")
            with open(deploy_workflow_path, "r") as f:
                content = f.read()
                # Fix any 'true:' that might exist in the file
                if "true:" in content and "on:" not in content:
                    content = content.replace("true:", "on:")
                    logging.warning(f"[YAML_AGENT] Fixed 'true:' to 'on:' in existing workflow file")
                workflow_yaml = yaml.safe_load(content)
                
                # Ensure 'on' key exists and is a dict
                if "on" not in workflow_yaml or not isinstance(workflow_yaml["on"], dict):
                    logging.warning(f"[YAML_AGENT] 'on' key missing or invalid, recreating structure")
                    workflow_yaml["on"] = {
                        "push": {"branches": ["main"]},
                        "workflow_dispatch": None
                    }
        else:
            logging.info(f"[YAML_AGENT] deploy.yml not found, creating new workflow structure")
            workflow_yaml = {
                "name": "Build & Push Services",
                "on": {
                    "push": {
                        "branches": ["main"]
                    },
                    "workflow_dispatch": None
                },
                "jobs": {
                    "build-and-push": {
                        "name": "Build & Push ${{ matrix.service }}",
                        "runs-on": "ubuntu-latest",
                        "strategy": {
                            "matrix": {
                                "service": []
                            }
                        },
                        "steps": [
                            {"name": "Checkout Code", "uses": "actions/checkout@v3"},
                            {"name": "Set up Docker Buildx", "uses": "docker/setup-buildx-action@v2"},
                            {
                                "name": "Log in to Docker Hub",
                                "uses": "docker/login-action@v2",
                                "with": {
                                    "username": "${{ secrets.DOCKER_USERNAME }}",
                                    "password": "${{ secrets.DOCKER_PASSWORD }}"
                                }
                            },
                            {
                                "name": "Build & Push Image",
                                "uses": "docker/build-push-action@v4",
                                "with": {
                                    "context": "./services/${{ matrix.service }}",
                                    "file": "./services/${{ matrix.service }}/Dockerfile",
                                    "push": True,
                                    "tags": "${{ secrets.DOCKER_USERNAME }}/${{ matrix.service }}:latest\n${{ secrets.DOCKER_USERNAME }}/${{ matrix.service }}:${{ github.sha }}"
                                }
                            },
                            {
                                "name": "Deploy to Kubernetes",
                                "run": "kubectl apply -f deployments/${{ matrix.service }}.yaml\nkubectl rollout status deployment/${{ matrix.service }}"
                            }
                        ]
                    }
                }
            }
    except Exception as e:
        logging.warning(f"[YAML_AGENT] Could not parse deploy.yml as YAML: {str(e)}, using string manipulation")
        workflow_yaml = None
    
    if workflow_yaml:
        # Use YAML structure with matrix
        if "jobs" not in workflow_yaml:
            workflow_yaml["jobs"] = {}
        
        job_name = "build-and-push"
        if job_name not in workflow_yaml["jobs"]:
            # Create new job with matrix
            workflow_yaml["jobs"][job_name] = {
                "name": "Build & Push ${{ matrix.service }}",
                "runs-on": "ubuntu-latest",
                "strategy": {
                    "matrix": {
                        "service": []
                    }
                },
                "steps": [
                    {"name": "Checkout Code", "uses": "actions/checkout@v3"},
                    {"name": "Set up Docker Buildx", "uses": "docker/setup-buildx-action@v2"},
                    {
                        "name": "Log in to Docker Hub",
                        "uses": "docker/login-action@v2",
                        "with": {
                            "username": "${{ secrets.DOCKER_USERNAME }}",
                            "password": "${{ secrets.DOCKER_PASSWORD }}"
                        }
                    },
                    {
                        "name": "Build & Push Image",
                        "uses": "docker/build-push-action@v4",
                        "with": {
                            "context": "./services/${{ matrix.service }}",
                            "file": "./services/${{ matrix.service }}/Dockerfile",
                            "push": True,
                            "tags": "${{ secrets.DOCKER_USERNAME }}/${{ matrix.service }}:latest\n${{ secrets.DOCKER_USERNAME }}/${{ matrix.service }}:${{ github.sha }}"
                        }
                    },
                    {
                        "name": "Deploy to Kubernetes",
                        "run": "kubectl apply -f deployments/${{ matrix.service }}.yaml\nkubectl rollout status deployment/${{ matrix.service }}"
                    }
                ]
            }
        
        job = workflow_yaml["jobs"][job_name]
        if "strategy" not in job:
            job["strategy"] = {"matrix": {"service": []}}
        elif "matrix" not in job["strategy"]:
            job["strategy"]["matrix"] = {"service": []}
        
        services = job["strategy"]["matrix"]["service"]
        if not isinstance(services, list):
            services = []
        
        if service in services:
            logging.info(f"[YAML_AGENT] Service '{service}' already exists in deploy.yml matrix, skipping update")
            return
        
        services.append(service)
        job["strategy"]["matrix"]["service"] = services
        logging.info(f"[YAML_AGENT] Added '{service}' to matrix. Total services: {len(services)}")
        
        if "on" in workflow_yaml:
            if not isinstance(workflow_yaml["on"], dict):
                logging.warning(f"[YAML_AGENT] 'on' key is not a dict, fixing structure")
                push_config = workflow_yaml.get("on", {})
                if isinstance(push_config, dict) and "push" in push_config:
                    workflow_yaml["on"] = {"push": push_config["push"], "workflow_dispatch": None}
                else:
                    workflow_yaml["on"] = {"push": {"branches": ["main"]}, "workflow_dispatch": None}
            else:
                if "workflow_dispatch" not in workflow_yaml["on"]:
                    workflow_yaml["on"]["workflow_dispatch"] = None
                elif workflow_yaml["on"]["workflow_dispatch"] == {}:
                    workflow_yaml["on"]["workflow_dispatch"] = None
        
        # Write the YAML with proper formatting
        with open(deploy_workflow_path, "w") as f:
            # Create a custom dumper for None values
            class CustomDumper(yaml.SafeDumper):
                def represent_none(self, _):
                    return self.represent_scalar('tag:yaml.org,2002:null', 'null')
            
            CustomDumper.add_representer(type(None), CustomDumper.represent_none)
            
            # Set custom YAML formatting for multi-line strings
            def str_presenter(dumper, data):
                if '\n' in data:
                    # For multi-line strings, use the '|' style
                    return dumper.represent_scalar('tag:yaml.org,2002:str', data, style='|')
                return dumper.represent_scalar('tag:yaml.org,2002:str', data)
            
            CustomDumper.add_representer(str, str_presenter)
            
            # Dump with proper indentation and formatting
            output = yaml.dump(
                workflow_yaml, 
                Dumper=CustomDumper, 
                default_flow_style=False, 
                sort_keys=False, 
                allow_unicode=True, 
                width=1000,
                indent=2
            )
            
            # Fix any 'true:' that might have been generated
            lines = output.split('\n')
            fixed_lines = []
            for line in lines:
                if line.strip().startswith('true:'):
                    fixed_lines.append(line.replace('true:', 'on:', 1))
                    logging.warning(f"[YAML_AGENT] Fixed 'true:' to 'on:' in workflow file")
                else:
                    fixed_lines.append(line)
            
            output = '\n'.join(fixed_lines)
            
            # Remove trailing `on:` from file end
            output = remove_trailing_on(output)
            
            # Ensure proper YAML formatting for lists
            output = fix_yaml_lists(output)
            
            f.write(output)
            logging.info(f"[YAML_AGENT] Updated deploy.yml workflow with {service} in matrix (YAML structure)")

    else:
        # String manipulation fallback
        if os.path.exists(deploy_workflow_path):
            with open(deploy_workflow_path, "r") as f:
                workflow_content = f.read()
        else:
            workflow_content = """name: Build & Push Services

on:
  push:
    branches: [ "main" ]
  workflow_dispatch:

jobs:
  build-and-push:
    name: Build & Push ${{ matrix.service }}
    runs-on: ubuntu-latest
    strategy:
      matrix:
        service: []
    steps:
      - name: Checkout Code
        uses: actions/checkout@v3
      
      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v2
      
      - name: Log in to Docker Hub
        uses: docker/login-action@v2
        with:
          username: ${{ secrets.DOCKER_USERNAME }}
          password: ${{ secrets.DOCKER_PASSWORD }}
      
      - name: Build & Push Image
        uses: docker/build-push-action@v4
        with:
          context: ./services/${{ matrix.service }}
          file: ./services/${{ matrix.service }}/Dockerfile
          push: true
          tags: |
            ${{ secrets.DOCKER_USERNAME }}/${{ matrix.service }}:latest
            ${{ secrets.DOCKER_USERNAME }}/${{ matrix.service }}:${{ github.sha }}
      
      - name: Deploy to Kubernetes
        run: |
          kubectl apply -f deployments/${{ matrix.service }}.yaml
          kubectl rollout status deployment/${{ matrix.service }}
"""

        if f'"{service}"' in workflow_content or f"'{service}'" in workflow_content:
            logging.info(f"[YAML_AGENT] Service '{service}' already exists in deploy.yml matrix, skipping update")
            return
        
        # Find and update the matrix service list
        lines = workflow_content.split('\n')
        matrix_start = -1
        
        for i, line in enumerate(lines):
            if 'service:' in line and 'matrix:' in '\n'.join(lines[max(0, i-2):i+1]):
                matrix_start = i
                break
        
        if matrix_start != -1:
            # Find the proper indentation
            indent = len(lines[matrix_start]) - len(lines[matrix_start].lstrip())
            service_line = ' ' * (indent + 2) + f'- {service}'
            
            # Find where to insert the new service
            insert_pos = matrix_start + 1
            while insert_pos < len(lines) and lines[insert_pos].strip() and not lines[insert_pos].strip().startswith('-'):
                insert_pos += 1
            
            # Insert the new service
            lines.insert(insert_pos, service_line)
            
            workflow_content = '\n'.join(lines)
            logging.info(f"[YAML_AGENT] Updated deploy.yml workflow with {service} in matrix (string manipulation)")
        else:
            logging.warning(f"[YAML_AGENT] Could not find matrix.service in workflow, skipping update")
            return
        
        with open(deploy_workflow_path, "w") as f:
            workflow_content = remove_trailing_on(workflow_content)
            f.write(workflow_content)
    
    repo.index.add([deploy_workflow_path])
    logging.info(f"[YAML_AGENT] Added {deploy_workflow_path} to git staging area")


def fix_yaml_lists(yaml_text):
    """Ensure YAML lists have proper indentation"""
    lines = yaml_text.split('\n')
    fixed_lines = []
    
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        
        # Check if this is a list item
        if stripped.startswith('-'):
            # Ensure proper indentation for list items (2 spaces before dash)
            current_indent = len(line) - len(line.lstrip())
            if current_indent % 2 != 0:
                # Adjust to even indentation
                line = ' ' * (current_indent + 1) + line.lstrip()
        
        fixed_lines.append(line)
        i += 1
    
    return '\n'.join(fixed_lines)



def k8s_yaml_agent_fn(state: dict) -> dict:
    logging.info("[YAML_AGENT] Starting K8s YAML agent")
    
    # Get and clean the repo path from environment variable
    repo_path = os.getenv("REPO_PATH", ".")
    logging.info(f"[YAML_AGENT] Initial REPO_PATH from env: {repo_path}")
    
    # Remove quotes, whitespace, and handle raw string prefixes
    repo_path = repo_path.strip().strip('"').strip("'").strip()
    # Remove 'r' prefix if present (from raw string notation)
    if repo_path.startswith('r"') or repo_path.startswith("r'"):
        repo_path = repo_path[2:-1] if repo_path.endswith('"') or repo_path.endswith("'") else repo_path[2:]
    
    # Normalize the path (handles forward/backward slashes)
    repo_path = os.path.normpath(repo_path)
    logging.info(f"[YAML_AGENT] Cleaned and normalized repo_path: {repo_path}")
    
    # Verify the path exists
    if not os.path.exists(repo_path):
        logging.error(f"[YAML_AGENT] Repository path does not exist: {repo_path}")
        state["k8s_yaml_summary"] = f"Error: Repository path not found: {repo_path}"
        return state
    
    # Verify it's a git repository
    if not os.path.exists(os.path.join(repo_path, ".git")):
        logging.error(f"[YAML_AGENT] Path is not a git repository: {repo_path}")
        state["k8s_yaml_summary"] = f"Error: Path is not a git repository: {repo_path}"
        return state
    
    try:
        repo = Repo(repo_path)
        logging.info(f"[YAML_AGENT] Successfully initialized git repository at: {repo_path}")
    except Exception as e:
        logging.error(f"[YAML_AGENT] Failed to initialize git repository: {str(e)}")
        state["k8s_yaml_summary"] = f"Error: Failed to access git repository: {str(e)}"
        return state
    
    task = state.get("task_type")
    service = state.get("service")
    logging.info(f"[YAML_AGENT] Processing task: {task}, service: {service}")
    
    summary = ""
    k8s_dir = os.path.join(repo_path, "deployments")
    os.makedirs(k8s_dir, exist_ok=True)
    logging.info(f"[YAML_AGENT] K8s deployments directory: {k8s_dir}")

    if task == "DEPLOY_SERVICE" and service:
        logging.info(f"[YAML_AGENT] DEPLOY_SERVICE task - creating deployment for service: {service}")
        filepath = os.path.join(k8s_dir, f"{service}.yaml")
        port = state.get("port", 80)
        dockerhub_username = os.getenv("DOCKERHUB_USERNAME", "yourdockerhub")
        logging.info(f"[YAML_AGENT] Creating YAML file: {filepath} with port: {port}")
        
        doc = {
            "apiVersion": "apps/v1",
            "kind": "Deployment",
            "metadata": {"name": service},
            "spec": {
                "replicas": 1,
                "selector": {"matchLabels": {"app": service}},
                "template": {
                    "metadata": {"labels": {"app": service}},
                    "spec": {
                        "containers": [{
                            "name": service,
                            "image": f"{dockerhub_username}/{service}:latest",
                            "ports": [{"containerPort": int(port)}]
                        }]
                    }
                }
            }
        }
        with open(filepath, "w") as f:
            yaml.safe_dump(doc, f)
        logging.info(f"[YAML_AGENT] YAML file created successfully: {filepath}")
        
        repo.index.add([filepath])
        logging.info(f"[YAML_AGENT] Added {filepath} to git staging area")
        
        # Update GitHub Actions deploy.yml workflow
        update_deploy_workflow(repo_path, service, port, dockerhub_username, repo)
        
        summary = f"Created new deployment YAML for {service} and updated deploy.yml workflow."
    elif task == "UPDATE_ENV" and service and state.get("env_key"):
        logging.info(f"[YAML_AGENT] UPDATE_ENV task - updating environment variable for service: {service}")
        filepath = os.path.join(k8s_dir, f"{service}.yaml")
        key, value = state["env_key"], state["env_value"]
        logging.info(f"[YAML_AGENT] Updating env var: {key}={value} in {filepath}")
        
        with open(filepath) as f:
            doc = yaml.safe_load(f)
        c = doc["spec"]["template"]["spec"]["containers"][0]
        envs = c.setdefault("env", [])
        for env in envs:
            if env["name"] == key:
                logging.info(f"[YAML_AGENT] Found existing env var '{key}', updating value")
                env["value"] = str(value)
                break
        else:
            logging.info(f"[YAML_AGENT] Env var '{key}' not found, adding new one")
            envs.append({"name": key, "value": str(value)})
        
        with open(filepath, "w") as f:
            yaml.safe_dump(doc, f)
        logging.info(f"[YAML_AGENT] Updated YAML file: {filepath}")
        repo.index.add([filepath])
        logging.info(f"[YAML_AGENT] Added {filepath} to git staging area")
        summary = f"Updated env {key}={value} in {service}."
    elif task == "ROLLBACK_VERSION" and service and state.get("version"):
        logging.info(f"[YAML_AGENT] ROLLBACK_VERSION task - rolling back service: {service}")
        filepath = os.path.join(k8s_dir, f"{service}.yaml")
        version = state['version']
        logging.info(f"[YAML_AGENT] Rolling back {service} to version: {version}")
        
        with open(filepath) as f:
            doc = yaml.safe_load(f)
        c = doc["spec"]["template"]["spec"]["containers"][0]
        old_image = c.get("image", "unknown")
        c["image"] = f"yourdockerhub/{service}:{version}"
        logging.info(f"[YAML_AGENT] Updated image from '{old_image}' to '{c['image']}'")
        
        with open(filepath, "w") as f:
            yaml.safe_dump(doc, f)
        logging.info(f"[YAML_AGENT] Updated YAML file: {filepath}")
        repo.index.add([filepath])
        logging.info(f"[YAML_AGENT] Added {filepath} to git staging area")
        summary = f"Rolled back {service} to version {version}."
    else:
        logging.info(f"[YAML_AGENT] No YAML operation performed - task: {task}, service: {service}")
        summary = "No YAML operation performed."

    if repo.is_dirty():
        try:
            repo.index.commit(summary)
            state["git_commit"] = summary
            logging.info(f"Committed changes: {summary}")
            
            # Try to push if origin remote exists
            try:
                origin = repo.remote(name="origin")
                origin.push()
                logging.info("Pushed changes to origin")
            except Exception as push_error:
                logging.warning(f"Failed to push to origin: {str(push_error)}")
                state["git_push_error"] = str(push_error)
        except Exception as commit_error:
            logging.error(f"Failed to commit changes: {str(commit_error)}")
            state["git_commit_error"] = str(commit_error)
    
    state["k8s_yaml_summary"] = summary
    return state
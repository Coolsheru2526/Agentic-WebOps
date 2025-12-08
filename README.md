# 🚀 Agentic WebOps Platform

### *An AI-Driven DevOps Orchestrator for Automated CI/CD, GitOps, Deployment & Developer Productivity*

WebOps AI is a full-stack AI-powered automation platform designed to **reduce DevOps friction**, **remove repetitive work**, and **automate microservice deployment end-to-end** — using intelligent agents that collaborate to generate YAMLs, fix pipelines, push Docker images, deploy Kubernetes manifests, and fetch logs from GitHub Actions.

It includes:

* **AI-powered DevOps agents** that generate, fix, and validate CI/CD workflows
* **Automatic Kubernetes deployment generator** (YAML-Agent)
* **GitOps Handler** that commits changes, updates workflows, and pushes code
* **Log Fetcher Agent** to retrieve GitHub Actions logs
* **FastAPI backend orchestrator**
* **Next.js + Tailwind frontend chat interface**
* **Full microservice orchestration** via natural language prompts
* **DockerHub automation**
* **Kubernetes deployment automation**

You can deploy any microservice by simply typing:

```
Deploy microservice billing-service, port should be 4000
```

And the agent system will:

1. Create Dockerfile (if missing)
2. Build & push Docker image to DockerHub
3. Generate/update Kubernetes YAML
4. Patch GitHub Actions workflow
5. Commit + push changes via GitOps
6. Trigger CI/CD run
7. Fetch build logs and report back

> **WebOps AI streamlines the entire DevOps engine — from code to container to cluster.**

---

# 📁 Project Structure

```
webops-ai/
│
├── webops_agents/               # Core multi-agent system
│   ├── deployment_agent.py
│   ├── yaml_agent.py
│   ├── devops_agent.py
│   ├── gitops_fixer_agent.py
│   ├── feedback_loop_agent.py
│   ├── log_fetcher_agent.py
│   ├── router_agent.py
│   ├── tools.py
│
├── webops_orchestrator/         # FastAPI backend orchestrator
│   └── main.py
│
├── webops-frontend/             # Next.js frontend chat UI
│   ├── app/
│   ├── components/
│   ├── pages/
│   └── ...
│
└── README.md
```

---

# 🧠 How It Works

## **1. Frontend (Next.js Chat App)**

A simple chat UI where the user types natural language instructions:

* “Deploy login-service on port 8001”
* “Fix Kubernetes YAML for inventory-service”
* “Give me logs of last CI/CD run”

The UI sends this to backend via REST API.

---

## **2. Backend (FastAPI AI Orchestrator)**

Backend receives user input → sends it to the **Router Agent**, which decides which agent must handle the task.

### Agents include:

| Agent                   | Responsibility                                            |
| ----------------------- | --------------------------------------------------------- |
| **Router Agent**        | Routes user request to correct agent                      |
| **Deployment Agent**    | Generates Dockerfiles & pushes Docker images              |
| **YAML Agent**          | Generates & updates Kubernetes deployment YAMLs           |
| **DevOps Agent**        | Writes GitHub Actions pipeline (build & deploy workflows) |
| **GitOps Fixer Agent**  | Edits GitHub repo using GitPython                         |
| **Log Fetcher Agent**   | Fetches logs from GitHub Actions using token              |
| **Feedback Loop Agent** | Validates output and self-corrects errors                 |

The agents **collaborate** to fully automate DevOps.

---

## **3. GitOps Workflow**

The platform automatically:

* Writes workflow YAML (`.github/workflows/deploy.yml`)
* Fixes indentation & YAML structure
* Stages & commits updated files
* Pushes to GitHub
* Triggers GitHub Actions run

---

## **4. CI/CD Pipeline**

Generated GitHub workflow:

* Builds Docker images using Buildx
* Pushes images to DockerHub
* Applies Kubernetes manifests
* Waits for rollout success

All automated.

---

# ⚙️ Environment Variables

## **Backend (.env)**

```
# Groq / LLM Provider
GROQ_API_KEY=

# GitHub Actions / GitOps
GITHUB_API_KEY=
GITHUB_REPO=

# DockerHub Deployment
DOCKERHUB_USERNAME=
DOCKERHUB_PASSWORD=
DOCKERHUB_REPO=
DOCKERFILE_DIR=.
REPO_PATH=

```

---

## **Frontend (.env.local)**

```
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=

# GitHub OAuth
GITHUB_CLIENT_ID=
GITHUB_CLIENT_SECRET=

# Backend FastAPI URL
BACKEND_URL=http://127.0.0.1:8000
```

---

# 🛠️ Setup Instructions

## **1. Clone Repository**

```
git clone https://github.com/<your-username>/webops-ai.git
cd webops-ai
```

---

## **2. Backend Setup**

---


## 🚀 WebOps Agent Backend — Setup Guide

This document helps you quickly set up and run the backend system using **uv**, a modern faster replacement for pip + venv.

---

## 🔧 1. Install `uv`

`uv` is a fast Python package manager and virtual environment tool.

### **Windows / macOS / Linux (via pip)**

```sh
pip install uv
```

### **Upgrade to the latest**

```sh
pip install --upgrade uv
```

---

## 🧱 2. Create a Virtual Environment


Create a `.venv` folder using uv:

```sh
uv venv .venv
```

---

## ▶️ 3. Activate the Virtual Environment

### **Windows CMD**

```sh
.venv\Scripts\activate
```

### **Windows PowerShell**

```sh
.venv\Scripts\Activate.ps1
```

### **macOS / Linux**

```sh
source .venv/bin/activate
```

---

## 📦 4. Install Dependencies

Install all required packages from `requirements.txt`:

```sh
uv pip install -r requirements.txt
```

---

## Run the FastAPI Backend


```sh
uvicorn webops_orchestrator.main:app --reload
```

---

Create `.env`:

```
GROQ_API_KEY=xxxx
GITHUB_API_KEY=xxxx
GITHUB_REPO=Coolsheru2526/ai-demos-testing
DOCKERHUB_USERNAME=username
DOCKERHUB_PASSWORD=password
DOCKERHUB_REPO=username
REPO_PATH=/absolute/path/to/cloned/repo
```

Run backend:

```
uvicorn main:app --reload
```

---

## **3. Frontend Setup**

```
cd webops-frontend
npm install
```

Create `.env.local`:

```
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=somesecret
GITHUB_CLIENT_ID=xxx
GITHUB_CLIENT_SECRET=yyy
BACKEND_URL=http://127.0.0.1:8000
```

Run frontend:

```
npm run dev
```

---

# 🧪 Example Prompts for Testing

```
Deploy microservice billing-service, port should be 4000
```

More examples:

```
Create deployment for analytics-service running on port 9200 and update CI/CD accordingly.
```

```
Add new microservice mailer-service with port 7070 and generate Docker + K8s YAML.
```

---

# 🌟 Why This Project Matters (Intro Summary)

Modern DevOps is complex: Docker builds, CI/CD pipelines, Kubernetes manifests, YAML errors, GitHub workflows, cluster rollouts… all require constant manual intervention.

**WebOps AI automates the entire lifecycle**:

* No more YAML indentation failures
* No more forgetting Docker tags
* No more debugging GitHub Actions manually
* No more writing Kubernetes manifests
* No more dealing with CI/CD scripts

Just **describe what you want in English**, and the agents handle everything.

🌐 Perfect for teams wanting:

* Rapid microservice onboarding
* Faster cloud deployment
* Automated workflow generation
* AI-assisted Kubernetes operations

---

# 🔥 Future Enhancements – Autonomous AI DevOps Extensions

Below is an extended list of powerful future agents you can add.

### 🧠 **Advanced DevOps Agents**

* Automatic regression test generation
* End-to-end test writing agent
* Unit test creation + coverage analysis
* Code smell + refactor suggestion agent

### ☁️ **Cloud & Infra Automation**

* Multi-cloud deployment agent
* AWS EC2/ECS/EKS provisioning
* GCP Cloud Run / GKE deployment
* Azure AKS rollout automation
* Terraform plan + apply agent
* Helm chart generation agent

### 🔐 **Security Automation**

* SAST (Static Security Analysis) agent
* Dependency vulnerability scanner
* Secrets exposure checker
* Container image security scanning (Trivy CI integration)

### 🛡️ **Resilience & Rollback Systems**

* Automatic rollback on failed deployment
* Canary deployment generator
* Blue-green deployment agent
* Post-deployment verification agent

### 📊 **Monitoring & Observability**

* Automated Grafana dashboard generator
* Prometheus rule & alert generator
* Log anomaly detection agent

### 🔍 **CI/CD Pipeline Intelligence**

* GitHub Actions optimizer
* Auto-retry workflows
* Parallel job optimizer
* Workflow bottleneck detector

### 📁 **Repository Management Agents**

* PR reviewer agent
* Linting agent
* Commit message standardizer
* Dependency upgrading agent

Your platform can eventually evolve into a **fully autonomous DevOps AI system**, capable of running an entire software company’s infra with minimal human intervention.

---

# ❤️ Contributing

Pull requests are welcome!
This platform is designed for modular agent expansion.


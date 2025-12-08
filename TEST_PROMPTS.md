# Test Prompts for Autonomous WebOps Brain

This document contains comprehensive test prompts organized by task type for testing your agentic DevOps system.

---

## 🚀 DEPLOY_SERVICE - Deploy New Microservices

### Basic Deployments
```json
{"user_input": "Create and deploy new service named payment-service. Expose port 8000. Add to Kubernetes deployment files."}
```

```json
{"user_input": "Deploy a new microservice called user-auth-service on port 3000"}
```

```json
{"user_input": "I need to deploy a new service. Name it notification-service and it should listen on port 5000"}
```

```json
{"user_input": "Set up and deploy api-gateway service with port 8080"}
```

```json
{"user_input": "Create a new deployment for analytics-service. Use port 9000"}
```

### Alternative Phrasings
```json
{"user_input": "Launch a new service called inventory-service on port 7000"}
```

```json
{"user_input": "Deploy microservice billing-service, port should be 4000"}
```

```json
{"user_input": "Add new service shipping-service that runs on port 6000"}
```

---

## 🔧 UPDATE_ENV - Update Environment Variables

### Basic Updates
```json
{"user_input": "Update USER_LIMIT to 500 in user-service deployment."}
```

```json
{"user_input": "Change the DATABASE_URL environment variable to postgresql://prod-db:5432/mydb in payment-service"}
```

```json
{"user_input": "Set API_KEY to sk-1234567890abcdef in api-gateway service"}
```

```json
{"user_input": "Update the LOG_LEVEL environment variable to DEBUG for notification-service"}
```

```json
{"user_input": "Modify REDIS_HOST to redis-cluster.internal:6379 in analytics-service deployment"}
```

### Alternative Phrasings
```json
{"user_input": "Change MAX_CONNECTIONS to 1000 in user-service"}
```

```json
{"user_input": "Set ENVIRONMENT to production in payment-service deployment"}
```

```json
{"user_input": "Update CACHE_TTL to 3600 seconds in api-gateway"}
```

---

## ⏪ ROLLBACK_VERSION - Rollback to Previous Versions

### Basic Rollbacks
```json
{"user_input": "Rollback ai-agent to version v0.9."}
```

```json
{"user_input": "Revert payment-service back to version 1.2.3"}
```

```json
{"user_input": "Roll back user-service deployment to the previous version v2.1.0"}
```

```json
{"user_input": "I need to revert api-gateway to version 3.0.1"}
```

```json
{"user_input": "Go back to version latest-stable for notification-service"}
```

### Alternative Phrasings
```json
{"user_input": "Downgrade analytics-service to version 2.5.0"}
```

```json
{"user_input": "Restore billing-service to the previous stable release v1.8.2"}
```

```json
{"user_input": "Revert shipping-service to tag v3.2.1"}
```

---

## 🔄 RUN_PIPELINE - Execute CI/CD Pipelines

### Basic Pipeline Runs
```json
{"user_input": "Run the CI/CD pipeline for the main branch"}
```

```json
{"user_input": "Trigger the build pipeline"}
```

```json
{"user_input": "Execute the deployment pipeline"}
```

```json
{"user_input": "Start the test and build workflow"}
```

```json
{"user_input": "Run pipeline for staging environment"}
```

### Alternative Phrasings
```json
{"user_input": "Execute CI pipeline now"}
```

```json
{"user_input": "Trigger the deployment workflow"}
```

```json
{"user_input": "Run the full build and test pipeline"}
```

---

## 📋 CHECK_LOGS - View Logs and Analysis

### Basic Log Checks
```json
{"user_input": "Check logs for last run"}
```

```json
{"user_input": "Show me the logs from the most recent pipeline execution"}
```

```json
{"user_input": "What errors are in the latest deployment logs?"}
```

```json
{"user_input": "Display the build logs from the last workflow run"}
```

```json
{"user_input": "Check the logs for any failures in the payment-service deployment"}
```

### Alternative Phrasings
```json
{"user_input": "What's in the logs from the last deployment?"}
```

```json
{"user_input": "Show me errors from the recent pipeline run"}
```

```json
{"user_input": "Analyze the logs for the last workflow execution"}
```

---

## 🔨 FIX_PIPELINE - Fix Pipeline Issues

### Basic Fixes
```json
{"user_input": "Fix the pipeline"}
```

```json
{"user_input": "The CI pipeline is failing. Please fix it"}
```

```json
{"user_input": "There's an error in the deployment workflow. Can you fix it?"}
```

```json
{"user_input": "The build is broken. Fix the pipeline configuration"}
```

```json
{"user_input": "Pipeline has errors. Generate a fix and create a pull request"}
```

### Alternative Phrasings
```json
{"user_input": "The pipeline is broken. Fix it and create a PR"}
```

```json
{"user_input": "Repair the failing CI/CD workflow"}
```

```json
{"user_input": "Fix errors in the deployment pipeline"}
```

---

## 🎯 COMPLEX SCENARIOS - Multi-Step Operations

### Scenario 1: Deploy and Configure
```json
{"user_input": "Deploy payment-service on port 8000, then update its DATABASE_URL to postgresql://prod:5432/payments"}
```

### Scenario 2: Deploy with Initial Config
```json
{"user_input": "Create user-auth-service with port 3000, set API_SECRET to secret123, and deploy it"}
```

### Scenario 3: Rollback and Update
```json
{"user_input": "Rollback notification-service to v1.5.0 and update its SMTP_HOST to smtp.production.com"}
```

### Scenario 4: Conditional Fix
```json
{"user_input": "Check the logs, and if there are errors, fix the pipeline"}
```

### Scenario 5: Full Workflow
```json
{"user_input": "Deploy analytics-service on port 9000, set LOG_LEVEL to INFO, and run the pipeline"}
```

### Scenario 6: Multi-Service Deployment
```json
{"user_input": "Deploy three services: frontend on port 80, backend on port 8080, and database-proxy on port 5432"}
```

---

## 📝 Testing Instructions

### Using Swagger UI:
1. Open `http://127.0.0.1:8000/docs`
2. Find `POST /process` endpoint
3. Click "Try it out"
4. Paste any prompt from above into the `user_input` field
5. Click "Execute"
6. Review the response in the `result` and `state` fields

### Using cURL:
```bash
curl -X POST "http://127.0.0.1:8000/process" \
  -H "Content-Type: application/json" \
  -d '{"user_input": "Create and deploy new service named payment-service. Expose port 8000."}'
```

### Using Python:
```python
import requests

response = requests.post(
    "http://127.0.0.1:8000/process",
    json={"user_input": "Deploy payment-service on port 8000"}
)
print(response.json())
```

---

## ✅ Expected Behaviors

### For DEPLOY_SERVICE:
- Router extracts: `task_type`, `service`, `port`
- YAML agent creates: `deployments/{service}.yaml`
- Git commits and pushes the file
- DevOps agent triggers workflow
- Deployment agent builds/pushes Docker image

### For UPDATE_ENV:
- Router extracts: `task_type`, `service`, `env_key`, `env_value`
- YAML agent updates existing deployment file
- Git commits and pushes changes
- Pipeline triggers automatically

### For ROLLBACK_VERSION:
- Router extracts: `task_type`, `service`, `version`
- YAML agent updates image tag in deployment
- Git commits and pushes
- Rollback workflow triggers

### For CHECK_LOGS:
- Router classifies as `CHECK_LOGS`
- Log fetcher agent retrieves logs
- LLM analyzes and returns summary

### For FIX_PIPELINE:
- Router classifies as `FIX_PIPELINE`
- Log fetcher analyzes errors
- GitOps fixer generates fixed YAML
- Creates PR with fix

---

## 🐛 Debugging Tips

1. **Check the `state` object** in the response to see what each agent extracted
2. **Review `state.history`** to see step-by-step agent execution
3. **Check `state.task_type`** to verify router classification
4. **Look at `state.k8s_yaml_summary`** for YAML operations
5. **Check `state.analysis`** for log analysis results
6. **Review `state.final_summary`** for the complete workflow summary

---

## 📊 Test Coverage Checklist

- [ ] Deploy new service with port
- [ ] Deploy service without explicit port (should default to 80)
- [ ] Update single environment variable
- [ ] Update multiple environment variables (if supported)
- [ ] Rollback to specific version
- [ ] Rollback with different version formats (v1.0, 1.0, latest-stable)
- [ ] Run pipeline trigger
- [ ] Check logs from recent run
- [ ] Fix pipeline with errors
- [ ] Complex multi-step operations
- [ ] Error handling (invalid inputs, missing services, etc.)

---

**Happy Testing! 🚀**


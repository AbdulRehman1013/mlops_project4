# Real-Time Fraud Detection System using MLOps

An end-to-end, production-style MLOps system that detects fraudulent credit card transactions in real time using a Scikit-learn Random Forest pipeline, tracked with **MLflow**, served via **FastAPI**, containerized with **Docker**, orchestrated on **Kubernetes** (with **ReplicaSet** high availability), provisioned via **Terraform (IaC)**, automated with **Jenkins CI/CD**, and monitored with **Prometheus** and **Grafana**.

Designed and verified for a **Windows 11 / 16 GB RAM** laptop.

---

## 1. Architecture

```mermaid
flowchart LR
    Data["ULB Credit Card Dataset\n(284,807 rows, 31 cols)"] --> Train["Scikit-learn Pipeline\nStandardScaler + RandomForest"]
    Train --> MLflow["MLflow Tracking &\nModel Registry (SQLite)"]
    Train --> Model["Saved Pipeline\n(.joblib + metadata)"]
    Model --> API["FastAPI Service\n(/predict, /health, /metrics)"]
    API --> Docker["Docker Image\n(python:3.12-slim)"]
    Docker --> K8s["Kubernetes (Minikube)\nDeployment + ReplicaSet (2 Pods) + Service"]
    TF["Terraform (IaC)\nhashicorp/kubernetes"] --> K8s
    Git["GitHub Repository"] --> Jenkins["Jenkins CI/CD\nBuild -> Test -> Deploy"]
    Jenkins --> K8s
    K8s --> Prom["Prometheus\nScrapes /metrics + cAdvisor"]
    Prom --> Grafana["Grafana Dashboard\n(Main Monitoring UI)"]
```

---

## 2. Technology Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Language & ML** | Python 3.12, Pandas, NumPy, Scikit-learn | Data preprocessing, stratified split, Random Forest training |
| **Experiment Tracking** | MLflow (`sqlite:///mlflow.db`) | Parameter/metric/artifact logging & Model Registry (`fraud-detection-rf`) |
| **Prediction API** | FastAPI, Uvicorn, Pydantic | Real-time inference (`POST /predict`), Swagger (`/docs`), `/metrics` |
| **Containerization** | Docker (`python:3.12-slim`) | Lightweight API container (`~163 MB` content size) |
| **Orchestration** | Kubernetes (Minikube on Docker) | Deployment, ReplicaSet (2 replicas), ConfigMap, Secret, Probes, NodePort |
| **IaC** | Terraform (`hashicorp/kubernetes`) | Automated provisioning of Namespace, ConfigMap, Secret, Deployment, Service |
| **CI/CD** | Jenkins (`jenkins/jenkins:lts-jdk17`) | Automated build, `pytest` suite, Docker build, K8s rollout |
| **Monitoring** | Prometheus, cAdvisor, Grafana | Live API, transaction, model, and container metrics dashboard |

---

## 3. Dataset & Actual Model Results

- **Dataset**: [Credit Card Fraud Detection — ULB / Kaggle](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud) (`data/raw/creditcard.csv`, `143.84 MB`).
- **Inspection**: `284,807` total rows, `31` columns (`Time`, `V1`–`V28`, `Amount`, `Class`), `0` missing values, `1,081` exact duplicates removed (`283,726` rows used), `492` fraud cases (`0.1727%`).
- **Preprocessing**: `ColumnTransformer` applying `StandardScaler` to `Time` and `Amount` inside the same `sklearn.pipeline.Pipeline` used for both training and FastAPI inference.
- **Model**: `RandomForestClassifier(n_estimators=100, max_depth=12, n_jobs=2, class_weight="balanced", random_state=42)`.
- **Held-out Stratified Test Set (`56,746` rows: `95` fraud, `56,651` legitimate)**:
  - **Accuracy**: `0.999383` (`99.94%`)
  - **Precision**: `0.884615` (`88.46%`)
  - **Recall**: `0.726316` (`72.63%`)
  - **F1-Score**: `0.797688` (`79.77%`)
  - **ROC-AUC**: `0.956659`
  - **Confusion Matrix**: `TN = 56,642`, `FP = 9`, `FN = 26`, `TP = 69`

---

## 4. Setup & Execution Commands

### A. Local Python Environment & Training
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Inspect dataset (place creditcard.csv in data/raw/creditcard.csv first)
python src/inspect_data.py

# Train Random Forest & log/register in MLflow
python -m src.train

# Launch MLflow UI (http://localhost:5000)
mlflow ui --backend-store-uri sqlite:///mlflow.db --port 5000
```

### B. FastAPI & Automated Tests
```powershell
pytest -v tests/test_api.py
uvicorn api.main:app --host 0.0.0.0 --port 8000
# Swagger UI: http://localhost:8000/docs
```

### C. Docker Build & Run
```powershell
docker build -f docker/Dockerfile -t fraud-detection-api:latest .
docker run -d --name fraud-api -p 8000:8000 --memory=512m fraud-detection-api:latest
docker ps
curl.exe http://localhost:8000/health
```

### D. Kubernetes (Minikube) & High Availability
```powershell
minikube start --driver=docker --memory=3072 --cpus=2
minikube image load fraud-detection-api:latest

kubectl apply -f kubernetes/namespace.yaml
kubectl apply -f kubernetes/configmap.yaml
kubectl apply -f kubernetes/secret.yaml
kubectl apply -f kubernetes/deployment.yaml
kubectl apply -f kubernetes/service.yaml

kubectl get pods,replicaset,svc -n fraud-detection
# Port-forward for local Swagger/API testing:
kubectl port-forward svc/fraud-detection-service 8000:8000 -n fraud-detection
```

### E. Terraform (Infrastructure as Code)
Terraform manages the Kubernetes `Namespace`, `ConfigMap`, `Secret`, `Deployment` (ReplicaSet), and `Service`. Docker Desktop, Minikube, Jenkins, Prometheus, and Grafana are installed/run separately.
```powershell
cd terraform
terraform init
terraform plan
terraform apply -auto-approve
terraform output
# To tear down:
terraform destroy -auto-approve
```

### F. Jenkins CI/CD
```powershell
docker compose -f docker-compose.jenkins.yml up -d --build
# Jenkins UI: http://localhost:8082
# Run pipeline script directly inside Jenkins container:
docker exec fraud-jenkins bash -c "sed 's/\r$//' /workspace/jenkins/run_pipeline.sh | bash"
```

### G. Prometheus & Grafana Monitoring
```powershell
docker compose -f docker-compose.monitoring.yml up -d
# Prometheus: http://localhost:9090
# Grafana:    http://localhost:3000  (admin / admin)
# cAdvisor:   http://localhost:8081
```

---

## 5. Project Structure

```text
Project4/
├── api/                  # FastAPI app (main.py, schemas.py)
├── data/                 # Raw dataset (gitignored) & dataset_summary.json
├── docker/               # Lightweight API Dockerfile
├── docs/                 # Presentation & viva guide
├── jenkins/              # Jenkins Dockerfile & run_pipeline.sh
├── kubernetes/           # Namespace, ConfigMap, Secret, Deployment, Service
├── models/               # Saved joblib pipeline, metrics JSON, confusion matrix PNG
├── monitoring/           # Prometheus config & Grafana provisioning/dashboard JSON
├── src/                  # Preprocessing, training, evaluation, model_loader
├── terraform/            # providers.tf, variables.tf, main.tf, outputs.tf
├── tests/                # Pytest API test suite
├── docker-compose.jenkins.yml
├── docker-compose.monitoring.yml
├── Jenkinsfile
├── requirements.txt
└── requirements-api.txt
```

---

## 6. Troubleshooting (Windows 11 / 16 GB RAM)
- **Stop unused services when presenting/training**: Run `docker compose -f docker-compose.jenkins.yml stop` after demonstrating CI/CD to free ~450 MB RAM.
- **PowerShell `Invoke-WebRequest` hangs**: Always pass `-UseBasicParsing` or use `curl.exe` / `Invoke-RestMethod`.
- **SQLAlchemy / MLflow error**: Keep `sqlalchemy==2.0.36` pinned in `requirements.txt` for `mlflow==2.17.2`.

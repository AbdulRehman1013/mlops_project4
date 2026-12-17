# Presentation & Viva Guide — Real-Time Fraud Detection System (MLOps)

## 1. Live Class Presentation Flow (5–7 Minutes)

1. **MLflow Experiment Tracking (`http://localhost:5000`)**
   - Run: `.\.venv\Scripts\mlflow.exe ui --backend-store-uri sqlite:///mlflow.db --port 5000`
   - Show experiment `fraud-detection-random-forest`, logged parameters (`n_estimators=100`, `max_depth=12`, `class_weight=balanced`), metrics (`ROC-AUC=0.9567`, `F1=0.7977`), `confusion_matrix.png`, and registered model `fraud-detection-rf` v1.

2. **Real-Time Predictions via FastAPI Swagger (`http://localhost:8000/docs`)**
   - Run: `kubectl port-forward svc/fraud-detection-service 8000:8000 -n fraud-detection`
   - Open `http://localhost:8000/docs`, execute `POST /predict` with the built-in example payload → returns `"Fraudulent"` with probability.

3. **Kubernetes High Availability (ReplicaSet Self-Healing)**
   - Show running pods & ReplicaSet: `kubectl get pods,replicaset -n fraud-detection` (`2/2` Ready).
   - Delete one pod: `kubectl delete pod <pod-name> -n fraud-detection`
   - Immediately run `kubectl get pods -n fraud-detection` to show Kubernetes automatically creating a replacement pod.

4. **Terraform Infrastructure as Code**
   - Show `terraform/main.tf` and run `terraform plan` inside `terraform/` to show `No changes. Your infrastructure matches the configuration.`

5. **Jenkins CI/CD Pipeline (`http://localhost:8082`)**
   - Show `Jenkinsfile` stages and run `docker exec fraud-jenkins bash -c "sed 's/\r$//' /workspace/jenkins/run_pipeline.sh | bash"` to demonstrate live build → `pytest` (`6/6` passed) → Kubernetes rollout.

6. **Grafana Monitoring Dashboard (`http://localhost:3000`)**
   - Open Grafana (`admin` / `admin`) → **Real-Time Fraud Detection System — MLOps Dashboard**.
   - Show live prediction counts, offline model evaluation metrics, API latency/RPS, and container CPU/RAM from cAdvisor.

---

## 2. Important Viva Questions & Answers

1. **Why did you use Accuracy + Precision + Recall + F1 + ROC-AUC instead of Accuracy alone?**
   - Because only `0.1727%` (`492 / 284,807`) of transactions are fraudulent. A trivial model predicting "Legitimate" for everything gets `99.83%` accuracy but `0%` fraud recall. Precision (`88.46%`), Recall (`72.63%`), F1 (`79.77%`), and ROC-AUC (`95.67%`) measure actual fraud detection quality.

2. **How do you prevent train-serve skew between training and FastAPI?**
   - The `StandardScaler` for `Time` and `Amount` and the `RandomForestClassifier` are bundled into a single Scikit-learn `Pipeline` (`models/fraud_rf_pipeline.joblib`), so FastAPI applies the exact same fitted scaler transformations during inference.

3. **What is the difference between a Deployment and a ReplicaSet in Kubernetes?**
   - A `ReplicaSet` ensures a specified number of identical pod replicas (`2`) are always running (self-healing). A `Deployment` manages `ReplicaSet`s declaratively to support rolling updates and rollbacks.

4. **What does Terraform manage in this project?**
   - Using the `hashicorp/kubernetes` provider, Terraform provisions and tracks the `fraud-detection` Namespace, ConfigMap, Secret, Deployment, and NodePort Service in `terraform.tfstate`.

5. **How do Prometheus and Grafana work together here?**
   - FastAPI exposes `/metrics` via `prometheus_client`, cAdvisor exposes Docker container CPU/RAM metrics, Prometheus scrapes both every `10s`, and Grafana queries Prometheus to render the dark-themed monitoring dashboard.

#!/usr/bin/env bash
set -euo pipefail

echo "=== [Stage 1] Prepare CI workspace ==="
rm -rf /tmp/ci-work
mkdir -p /tmp/ci-work
cp -r /workspace/api /workspace/src /workspace/models /workspace/tests /workspace/docker /workspace/kubernetes /workspace/requirements-api.txt /workspace/pytest.ini /workspace/.dockerignore /tmp/ci-work/
cd /tmp/ci-work

echo "=== [Stage 2] Build Docker Image ==="
docker build -f docker/Dockerfile -t fraud-detection-api:latest .

echo "=== [Stage 3] Run Automated Tests & Validate App ==="
CID=$(docker create fraud-detection-api:latest sleep 120)
docker cp /tmp/ci-work/tests "$CID:/app/tests"
docker cp /tmp/ci-work/pytest.ini "$CID:/app/pytest.ini"
docker start "$CID" >/dev/null
docker exec -u root "$CID" sh -c "pip install --no-cache-dir -q pytest httpx && pytest -v tests/test_api.py"
docker rm -f "$CID" >/dev/null

echo "=== [Stage 4] Deploy to Kubernetes & Verify Health ==="
kubectl apply -f kubernetes/namespace.yaml
kubectl apply -f kubernetes/configmap.yaml
kubectl apply -f kubernetes/secret.yaml
kubectl apply -f kubernetes/deployment.yaml
kubectl apply -f kubernetes/service.yaml
kubectl rollout restart deployment/fraud-detection-api -n fraud-detection
kubectl rollout status deployment/fraud-detection-api -n fraud-detection --timeout=120s
kubectl get pods,replicaset,svc -n fraud-detection
echo "=== CI/CD Pipeline Succeeded ==="

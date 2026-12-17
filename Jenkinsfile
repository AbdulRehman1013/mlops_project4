pipeline {
    agent any

    environment {
        IMAGE_NAME = "fraud-detection-api"
        IMAGE_TAG  = "latest"
        K8S_NS     = "fraud-detection"
    }

    stages {
        stage('Checkout Source') {
            steps {
                echo 'Checking out source code...'
                checkout scm
            }
        }

        stage('Build Docker Image') {
            steps {
                echo 'Building lightweight FastAPI Docker image (Python 3.12)...'
                sh "docker build -f docker/Dockerfile -t ${IMAGE_NAME}:${IMAGE_TAG} ."
            }
        }

        stage('Run Automated Tests & Validate App') {
            steps {
                echo 'Running pytest API and model validation suite inside Python 3.12 container...'
                sh '''
                    docker run --rm -v "$PWD:/app" -w /app ${IMAGE_NAME}:${IMAGE_TAG} sh -c "
                        pip install --no-cache-dir -q pytest httpx &&
                        pytest -v tests/test_api.py &&
                        python -c 'from api.main import app; from src.model_loader import load_model_and_metadata; m, meta = load_model_and_metadata(); print(\"CI Model verified:\", meta.get(\"model_type\"))'
                    "
                '''
            }
        }

        stage('Deploy to Kubernetes') {
            steps {
                echo 'Deploying to Kubernetes cluster...'
                sh '''
                    kubectl apply -f kubernetes/namespace.yaml
                    kubectl apply -f kubernetes/configmap.yaml
                    kubectl apply -f kubernetes/secret.yaml
                    kubectl apply -f kubernetes/deployment.yaml
                    kubectl apply -f kubernetes/service.yaml
                    kubectl rollout restart deployment/fraud-detection-api -n ${K8S_NS}
                '''
            }
        }

        stage('Verify Deployment Health') {
            steps {
                echo 'Verifying Kubernetes rollout and pods...'
                sh '''
                    kubectl rollout status deployment/fraud-detection-api -n ${K8S_NS} --timeout=120s
                    kubectl get pods,replicaset,svc -n ${K8S_NS}
                '''
            }
        }
    }

    post {
        success {
            echo 'CI/CD Pipeline completed successfully!'
        }
        failure {
            echo 'CI/CD Pipeline failed. Check stage logs for details.'
        }
    }
}

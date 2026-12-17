output "namespace" {
  description = "Kubernetes namespace created by Terraform."
  value       = kubernetes_namespace.fraud_detection.metadata[0].name
}

output "deployment_name" {
  description = "Kubernetes Deployment managing the ReplicaSet."
  value       = kubernetes_deployment.fraud_api.metadata[0].name
}

output "service_name" {
  description = "Kubernetes Service name."
  value       = kubernetes_service.fraud_api.metadata[0].name
}

output "api_nodeport_url" {
  description = "Local URL to access the FastAPI service via NodePort."
  value       = "http://localhost:${var.node_port}"
}

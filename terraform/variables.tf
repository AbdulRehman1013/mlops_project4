variable "kubeconfig_path" {
  description = "Path to the local kubeconfig file (Docker Desktop Kubernetes)."
  type        = string
  default     = "~/.kube/config"
}

variable "namespace" {
  description = "Kubernetes namespace for the Fraud Detection system."
  type        = string
  default     = "fraud-detection"
}

variable "app_name" {
  description = "Application name label and deployment name."
  type        = string
  default     = "fraud-detection-api"
}

variable "image" {
  description = "Docker image for the FastAPI fraud prediction service."
  type        = string
  default     = "fraud-detection-api:latest"
}

variable "replicas" {
  description = "Number of pod replicas managed by the Kubernetes ReplicaSet."
  type        = number
  default     = 2
}

variable "node_port" {
  description = "NodePort exposed on localhost for the FastAPI service."
  type        = number
  default     = 30088
}

variable "api_service_token" {
  description = "Local service token stored in Kubernetes Secret."
  type        = string
  sensitive   = true
  default     = "demo-local-token-change-in-prod"
}

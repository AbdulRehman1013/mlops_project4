resource "kubernetes_namespace" "fraud_detection" {
  metadata {
    name = var.namespace
    labels = {
      app        = "fraud-detection"
      managed_by = "terraform"
    }
  }
}

resource "kubernetes_config_map" "fraud_api_config" {
  metadata {
    name      = "fraud-api-config"
    namespace = kubernetes_namespace.fraud_detection.metadata[0].name
  }

  data = {
    MODEL_PATH          = "/app/models/fraud_rf_pipeline.joblib"
    MODEL_METADATA_PATH = "/app/models/model_metadata.json"
    USE_MLFLOW_REGISTRY = "false"
    LOG_LEVEL           = "info"
  }
}

resource "kubernetes_secret" "fraud_api_secret" {
  metadata {
    name      = "fraud-api-secret"
    namespace = kubernetes_namespace.fraud_detection.metadata[0].name
  }

  data = {
    API_SERVICE_TOKEN = var.api_service_token
  }

  type = "Opaque"
}

resource "kubernetes_deployment" "fraud_api" {
  metadata {
    name      = var.app_name
    namespace = kubernetes_namespace.fraud_detection.metadata[0].name
    labels = {
      app        = var.app_name
      managed_by = "terraform"
    }
  }

  spec {
    replicas = var.replicas

    selector {
      match_labels = {
        app = var.app_name
      }
    }

    template {
      metadata {
        labels = {
          app = var.app_name
        }
        annotations = {
          "prometheus.io/scrape" = "true"
          "prometheus.io/port"   = "8000"
          "prometheus.io/path"   = "/metrics"
        }
      }

      spec {
        container {
          name              = "fraud-api"
          image             = var.image
          image_pull_policy = "IfNotPresent"

          port {
            container_port = 8000
            name           = "http"
          }

          env_from {
            config_map_ref {
              name = kubernetes_config_map.fraud_api_config.metadata[0].name
            }
          }

          env_from {
            secret_ref {
              name = kubernetes_secret.fraud_api_secret.metadata[0].name
            }
          }

          resources {
            requests = {
              cpu    = "100m"
              memory = "256Mi"
            }
            limits = {
              cpu    = "500m"
              memory = "512Mi"
            }
          }

          readiness_probe {
            http_get {
              path = "/health"
              port = 8000
            }
            initial_delay_seconds = 10
            period_seconds        = 10
            timeout_seconds       = 3
            failure_threshold     = 3
          }

          liveness_probe {
            http_get {
              path = "/health"
              port = 8000
            }
            initial_delay_seconds = 20
            period_seconds        = 15
            timeout_seconds       = 3
            failure_threshold     = 3
          }
        }
      }
    }
  }
}

resource "kubernetes_service" "fraud_api" {
  metadata {
    name      = "fraud-detection-service"
    namespace = kubernetes_namespace.fraud_detection.metadata[0].name
    labels = {
      app        = var.app_name
      managed_by = "terraform"
    }
  }

  spec {
    type = "NodePort"

    selector = {
      app = var.app_name
    }

    port {
      name        = "http"
      port        = 8000
      target_port = 8000
      node_port   = var.node_port
    }
  }
}

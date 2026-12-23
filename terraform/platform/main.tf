# Shared tools installed into an existing cluster. Apply the cluster first.
terraform {
  required_version = ">= 1.5"

  required_providers {
    helm = {
      source  = "hashicorp/helm"
      version = "~> 3.2"
    }
  }
}

provider "helm" {
  kubernetes = {
    config_path    = pathexpand("~/.kube/config")
    config_context = var.kube_context
  }
}

variable "kube_context" {
  description = "Cluster to install into"
  type        = string
  default     = "kind-url-shortener"
}

resource "helm_release" "monitoring" {
  name             = "monitoring"
  repository       = "https://prometheus-community.github.io/helm-charts"
  chart            = "kube-prometheus-stack"
  version          = "96.9.1"
  namespace        = "monitoring"
  create_namespace = true
  timeout          = 900

  values = [file("${path.module}/values.yaml")]
}

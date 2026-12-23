terraform {
  required_version = ">= 1.5"

  required_providers {
    kind = {
      source  = "tehcyx/kind"
      version = "~> 0.9"
    }
  }
}

provider "kind" {}

module "cluster" {
  source = "../../modules/cluster"

  cluster_name = "url-shortener-prod"
  worker_count = 1
  host_port    = 8082
}

output "cluster_name" {
  value = module.cluster.cluster_name
}

output "app_url" {
  value = module.cluster.app_url
}

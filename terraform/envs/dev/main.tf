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

  cluster_name = "url-shortener"
  worker_count = 2
  host_port    = 8081
}

output "cluster_name" {
  value = module.cluster.cluster_name
}

output "app_url" {
  value = module.cluster.app_url
}

# Tells Terraform the existing cluster now lives inside the module,
# so it is not destroyed and created again.
moved {
  from = kind_cluster.this
  to   = module.cluster.kind_cluster.this
}

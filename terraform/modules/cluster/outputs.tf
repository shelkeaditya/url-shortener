output "cluster_name" {
  value = kind_cluster.this.name
}

output "app_url" {
  value = "http://localhost:${var.host_port}"
}

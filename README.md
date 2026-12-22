# URL shortener platform

## Phase 1: the cluster

Needs Docker (running), Terraform 1.5+ and kubectl.

    cd terraform
    terraform init
    terraform plan
    terraform apply
    kubectl --context kind-url-shortener get nodes

Expect 1 control-plane and 2 worker nodes, all Ready.
To remove everything: terraform destroy

Commit .terraform.lock.hcl (created by init). Never commit state files.

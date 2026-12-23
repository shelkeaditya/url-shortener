# URL shortener on Kubernetes

A URL shortener API (Python, Flask, PostgreSQL) on a local Kubernetes cluster,
with Terraform, GitHub Actions and Prometheus/Grafana.

## Architecture

```mermaid
flowchart LR
  user[localhost:8081] --> svc[NodePort Service] --> api[Flask API] --> db[(PostgreSQL)]
  prom[Prometheus] -- scrapes /metrics --> api
  prom --> grafana[Grafana]
  prom --> am[Alertmanager]
  push[git push] --> ci[GitHub Actions] --> ghcr[Container registry] -- deploy.ps1 --> api
```

## Requirements

Docker Desktop, Terraform 1.5+, kubectl, kind. Commands are for PowerShell,
run from the project folder.

## 1. Cluster

    terraform -chdir=terraform/envs/dev init
    terraform -chdir=terraform/envs/dev apply
    kubectl config use-context kind-url-shortener

## 2. App and database

    # First time only. The password stays in the cluster, never in Git.
    $pw = [guid]::NewGuid().ToString("N")
    kubectl create secret generic db-credentials --from-literal=PGUSER=app --from-literal=PGPASSWORD=$pw --from-literal=PGDATABASE=shortener

    docker build -t url-shortener:v3 app
    kind load docker-image url-shortener:v3 --name url-shortener
    kubectl apply -f k8s
    kubectl rollout status deployment/url-shortener

Create a link:

    $r = Invoke-RestMethod -Method Post -Uri http://localhost:8081/links -ContentType "application/json" -Body '{"url":"https://kubernetes.io"}'
    Start-Process "http://localhost:8081/$($r.code)"

## 3. Monitoring

    terraform -chdir=terraform/platform init
    terraform -chdir=terraform/platform apply
    kubectl apply -f monitoring

Grafana (user `admin`):

    $p = kubectl -n monitoring get secret monitoring-grafana -o jsonpath="{.data.admin-password}"
    [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($p))
    kubectl -n monitoring port-forward svc/monitoring-grafana 3000:80

Test the alert, then restore the app:

    kubectl scale deployment url-shortener --replicas=0
    kubectl -n monitoring port-forward svc/monitoring-alertmanager 9093:9093
    kubectl scale deployment url-shortener --replicas=1

## 4. CI/CD

Each push and pull request runs lint, tests, Terraform checks, an image build
and a Trivy scan. Merges to `main` publish the image, tagged with the commit SHA.
Deployment is manual, because GitHub's runners cannot reach a laptop.

    .\deploy.ps1 -Tag <commit SHA>
    kubectl rollout undo deployment/url-shortener    # roll back

## Terraform layout

| Folder | Purpose |
|---|---|
| `terraform/modules/cluster` | Reusable kind cluster |
| `terraform/envs/dev` | 2 workers, port 8081 |
| `terraform/envs/prod` | 1 worker, port 8082, separate state |
| `terraform/platform` | Monitoring stack through Helm |

## Problems solved

| Problem | Cause | Fix |
|---|---|---|
| Port 8080 opened Jenkins | Port already in use | Moved to 8081 with a Terraform variable |
| Gunicorn `Permission denied: '/.gunicorn'` | Non-root user with no writable home | Disabled the control socket |

## Limits and next steps

A single database pod with no backups, `/metrics` is reachable on the public
port, and there is no TLS. This is a learning project, not a production setup.

## Clean up

    terraform -chdir=terraform/envs/dev destroy

This deletes the cluster and its data. Then delete
`terraform/platform/terraform.tfstate*`, which refers to the deleted cluster.

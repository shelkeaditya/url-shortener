# URL shortener on Kubernetes

A small URL shortener API (Python, Flask, PostgreSQL) running on a local
Kubernetes cluster that is created with Terraform.

## Architecture

    localhost:8081
          |
    NodePort 30080 -> url-shortener Deployment (2 pods) -> PostgreSQL StatefulSet + volume

The kind cluster has 1 control-plane node and 2 workers.

## Requirements

Docker Desktop, Terraform 1.5+, kubectl, kind.
The commands below are for PowerShell.

## Run it

    cd terraform
    terraform init
    terraform apply
    cd ..

    kubectl config use-context kind-url-shortener

    # Database login, kept in the cluster and never in Git
    $pw = [guid]::NewGuid().ToString("N")
    kubectl create secret generic db-credentials --from-literal=PGUSER=app --from-literal=PGPASSWORD=$pw --from-literal=PGDATABASE=shortener

    docker build -t url-shortener:v2 app
    kind load docker-image url-shortener:v2 --name url-shortener
    kubectl apply -f k8s
    kubectl rollout status statefulset/postgres
    kubectl rollout status deployment/url-shortener

The port is set in `terraform/terraform.tfvars`.

## API

| Method and path | Purpose |
|---|---|
| `POST /links` with `{"url": "https://..."}` | Create a short code |
| `GET /{code}` | Redirect to the URL |
| `GET /healthz` | Is the process running? |
| `GET /readyz` | Can it reach the database? |

    $r = Invoke-RestMethod -Method Post -Uri http://localhost:8081/links -ContentType "application/json" -Body '{"url":"https://kubernetes.io"}'
    Start-Process "http://localhost:8081/$($r.code)"

## Tests

Runs in a container, so Python is not needed on your machine:

    docker run --rm -e PYTHONDONTWRITEBYTECODE=1 -v "${PWD}\app:/src" -w /src python:3.13-slim sh -c "pip install -q -r requirements-dev.txt && pytest -q -p no:cacheprovider"

## Clean up

    cd terraform
    terraform destroy

This also deletes the database and its data.

## Problems solved

| Problem | Cause | Fix |
|---|---|---|
| Port 8080 opened Jenkins | Port already in use on the laptop | Moved to 8081 with `terraform.tfvars` |
| Gunicorn `Permission denied: '/.gunicorn'` | Non-root user with no writable home | Disabled the control socket |

## Roadmap

- [x] Cluster with Terraform
- [x] App and database
- [ ] Terraform modules and environments
- [ ] CI/CD with GitHub Actions
- [ ] Monitoring with Prometheus and Grafana

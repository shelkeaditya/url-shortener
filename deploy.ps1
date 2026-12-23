# Deploys an image built by CI.  Usage: .\deploy.ps1 -Tag <full commit SHA>
param([Parameter(Mandatory)][string]$Tag)
$ErrorActionPreference = "Stop"

function Check { if ($LASTEXITCODE -ne 0) { throw "Previous command failed" } }

$image = "ghcr.io/shelkeaditya/url-shortener:$Tag"
$ctx = "kind-url-shortener"

docker pull $image; Check
kind load docker-image $image --name url-shortener; Check
kubectl --context $ctx apply -f k8s/postgres.yaml -f k8s/service.yaml; Check
(Get-Content k8s/deployment.yaml -Raw) -replace 'image: url-shortener:\S+', "image: $image" |
    kubectl --context $ctx apply -f -; Check
kubectl --context $ctx rollout status deployment/url-shortener; Check

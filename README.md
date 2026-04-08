# Prima Senior SRE Tech Challenge

A production-ready Python REST API built with **FastAPI**, backed by **AWS DynamoDB** (users) and **AWS S3** (avatars). The full solution covers all five tasks: API development, Dockerisation, Infrastructure as Code (Terraform), Kubernetes deployment (Helm), and CI/CD (GitHub Actions).

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Prerequisites](#prerequisites)
3. [Project Structure](#project-structure)
4. [Task 1 – Python API Server](#task-1--python-api-server)
5. [Task 2 – Docker](#task-2--docker)
6. [Task 3 – Infrastructure as Code (Terraform)](#task-3--infrastructure-as-code-terraform)
7. [Task 4 – Kubernetes with Helm](#task-4--kubernetes-with-helm)
8. [Task 5 – CI/CD Pipeline](#task-5--cicd-pipeline)
9. [Running Tests](#running-tests)
10. [Production Considerations](#production-considerations)

---

## Architecture Overview

```
┌──────────────────────────────────────────────────────────┐
│                    Kubernetes Cluster (EKS)               │
│                                                          │
│  ┌─────────────────────────────────────────────────────┐ │
│  │  Namespace: prima                                   │ │
│  │                                                     │ │
│  │  ┌──────────┐   ┌──────────┐   ┌──────────┐        │ │
│  │  │  Pod 1   │   │  Pod 2   │   │  Pod N   │  ← HPA │ │
│  │  │ prima-api│   │ prima-api│   │ prima-api│        │ │
│  │  └────┬─────┘   └────┬─────┘   └────┬─────┘        │ │
│  │       └──────────────┴──────────────┘               │ │
│  │                       │                             │ │
│  │              ┌─────────▼──────────┐                 │ │
│  │              │  ClusterIP Service │                 │ │
│  │              └─────────┬──────────┘                 │ │
│  │                        │                            │ │
│  │              ┌─────────▼──────────┐                 │ │
│  │              │      Ingress       │                 │ │
│  │              └────────────────────┘                 │ │
│  └─────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────┘
              │ IRSA (IAM Role for ServiceAccount)
              ▼
┌─────────────────────────────────────────────────────────┐
│                        AWS                              │
│                                                         │
│  ┌──────────────────┐      ┌──────────────────────┐     │
│  │    DynamoDB      │      │         S3           │     │
│  │  prima-users     │      │  prima-tech-challenge│     │
│  │  (user records)  │      │  (avatar images)     │     │
│  └──────────────────┘      └──────────────────────┘     │
└─────────────────────────────────────────────────────────┘
```

**Key design decisions:**
- **FastAPI** – async-native, automatic OpenAPI docs, excellent Pydantic integration.
- **DynamoDB on-demand** – no capacity planning; scales automatically with traffic.
- **S3 private bucket** – avatars are uploaded server-side; pre-signed URLs can be issued for client access.
- **IRSA** – pods assume an IAM role via Kubernetes ServiceAccount annotation; no long-lived credentials in the cluster.
- **HPA + PDB** – the API scales horizontally and always maintains at least one available pod during rollouts.
- **Multi-stage Dockerfile** – minimal runtime image, non-root user, read-only root FS.

---

## Prerequisites

| Tool | Version | Purpose |
|------|---------|---------|
| Python | ≥ 3.12 | API development & tests |
| Docker / Docker Compose | ≥ 24 | Local containerised stack |
| Terraform | ≥ 1.6 | Infrastructure as Code |
| Helm | ≥ 3.14 | Kubernetes packaging |
| kubectl | ≥ 1.29 | Kubernetes CLI |
| minikube *(optional)* | ≥ 1.33 | Local K8s cluster |
| LocalStack CE *(optional)* | ≥ 3.7 | Local AWS emulation |

---

## Project Structure

```
prima-sre-challenge/
├── app/                         # Task 1 – Python application
│   ├── main.py                  # FastAPI app factory + lifespan
│   ├── config.py                # Settings (pydantic-settings)
│   ├── models/
│   │   └── user.py              # Pydantic request / response models
│   ├── routers/
│   │   └── users.py             # GET /users, POST /user
│   ├── services/
│   │   ├── dynamodb_service.py  # DynamoDB CRUD
│   │   └── s3_service.py        # S3 avatar upload
│   └── tests/
│       ├── conftest.py          # Fixtures (moto AWS mocks)
│       └── test_users.py        # Endpoint tests
├── Dockerfile                   # Task 2 – Multi-stage Docker build
├── docker-compose.yml           # Local stack: LocalStack + API
├── terraform/                   # Task 3 – IaC
│   ├── main.tf                  # Root module
│   ├── variables.tf
│   ├── outputs.tf
│   ├── local.tfvars             # LocalStack dev overrides
│   └── modules/
│       ├── dynamodb/            # DynamoDB table
│       ├── s3/                  # S3 bucket + security
│       └── iam/                 # IAM role + IRSA trust policy
├── helm/prima-api/              # Task 4 – Helm chart
│   ├── Chart.yaml
│   ├── values.yaml              # Production defaults
│   ├── values-local.yaml        # Minikube overrides
│   └── templates/
│       ├── deployment.yaml
│       ├── service.yaml
│       ├── serviceaccount.yaml
│       ├── hpa.yaml
│       ├── pdb.yaml
│       ├── ingress.yaml
│       └── NOTES.txt
├── .github/workflows/
│   └── ci-cd.yml                # Task 5 – GitHub Actions pipeline
├── requirements.txt
├── requirements-test.txt
├── pyproject.toml               # Ruff + mypy + coverage config
└── pytest.ini
```

---

## Task 1 – Python API Server

### Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/users` | Returns all users as a JSON array |
| `POST` | `/user` | Creates a user (multipart: name, email, avatar file) |
| `GET` | `/health` | Liveness probe |
| `GET` | `/ready` | Readiness probe |
| `GET` | `/docs` | Swagger UI (auto-generated) |

### Running locally (without Docker)

```bash
# 1. Create a virtual environment
python3 -m venv .venv && source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Start LocalStack (in a separate terminal)
docker run --rm -p 4566:4566 localstack/localstack:3.7

# 4. Bootstrap AWS resources against LocalStack
cd terraform
terraform init
terraform apply -var-file=local.tfvars -auto-approve
cd ..

# 5. Copy and configure environment
cp .env.example .env   # defaults point to LocalStack

# 6. Start the API
uvicorn app.main:app --reload --port 8000
```

The interactive API docs are available at **http://localhost:8000/docs**.

### Create a user (example)

```bash
curl -X POST http://localhost:8000/user \
  -F "name=Test User" \
  -F "email=test-user@prima.it" \
  -F "avatar=@/path/to/avatar.png;type=image/png"
```

### List users

```bash
curl http://localhost:8000/users
```

Expected response:

```json
[
  {
    "avatar_url": "https://prima-tech-challenge.s3.us-east-1.amazonaws.com/avatars/uuid.png",
    "email": "test-user@prima.it",
    "name": "Test User"
  }
]
```

---

## Task 2 – Docker

### Build the image

```bash
docker build -t prima-api:latest .
```

The Dockerfile uses a **two-stage build**:
- **Stage 1 (builder)** – installs Python dependencies into an isolated prefix.
- **Stage 2 (runtime)** – copies only the installed packages and app source into a minimal `python:3.12-slim` image.

Security hardening:
- Non-root user (`appuser`, UID 1001)
- `readOnlyRootFilesystem` compatible (writable `/tmp` via volume)
- No unnecessary OS packages

### Full local stack with Docker Compose

```bash
docker compose up --build
```

This starts: **LocalStack → Terraform init → API server**.

The API is available at **http://localhost:8000**.

---

## Task 3 – Infrastructure as Code (Terraform)

### Resources created

| Resource | Description |
|----------|-------------|
| `aws_dynamodb_table` | `prima-tech-challenge-users` — PAY_PER_REQUEST billing, SSE, PITR (prod) |
| `aws_s3_bucket` | `prima-tech-challenge` — private, SSE-AES256, versioning, lifecycle rules |
| `aws_iam_role` | `prima-tech-challenge-<env>-api-role` — assumed by the API |
| `aws_iam_policy` (DynamoDB) | Least-privilege: Scan, PutItem, GetItem, etc. on the table only |
| `aws_iam_policy` (S3) | Least-privilege: PutObject, GetObject on `avatars/*` prefix only |
| IRSA trust policy | Restricts role assumption to a specific Kubernetes ServiceAccount |

### Against LocalStack (free, no AWS account needed)

```bash
cd terraform
terraform init
terraform apply -var-file=local.tfvars -auto-approve
```

### Against real AWS (Free Tier)

```bash
cd terraform
# Export real credentials
export AWS_ACCESS_KEY_ID=<your-key>
export AWS_SECRET_ACCESS_KEY=<your-secret>

terraform apply \
  -var="aws_endpoint_url=" \
  -var="environment=production" \
  -auto-approve
```

### EKS / IRSA

When deploying to EKS, pass the OIDC provider ARN to enable IRSA:

```bash
terraform apply \
  -var="eks_cluster_oidc_provider_arn=arn:aws:iam::123456789:oidc-provider/oidc.eks.us-east-1.amazonaws.com/id/XXXX" \
  -var="eks_namespace=prima" \
  -var="eks_service_account_name=prima-api"
```

The Terraform output `api_role_arn` is the value to set in the Helm chart's `serviceAccount.annotations`.

---

## Task 4 – Kubernetes with Helm

### Reliability features in the Helm chart

| Feature | Implementation |
|---------|---------------|
| High availability | `replicaCount: 2` minimum |
| Autoscaling | HPA on CPU (70%) and Memory (80%), scales to 10 replicas |
| Zero-downtime deploys | `RollingUpdate` with `maxUnavailable: 0` |
| Disruption protection | `PodDisruptionBudget` with `minAvailable: 1` |
| Health checks | Liveness (`/health`) and Readiness (`/ready`) probes |
| Multi-AZ spread | `topologySpreadConstraints` across availability zones |
| Security context | Non-root, `readOnlyRootFilesystem`, all capabilities dropped |
| IRSA | ServiceAccount annotation for IAM role binding |
| Secrets | Optional `awsCredentialsSecret` for non-IRSA environments |

### Deploy to minikube (local testing)

```bash
# 1. Start minikube
minikube start

# 2. Point Docker CLI at minikube's daemon
eval $(minikube docker-env)

# 3. Build image inside minikube
docker build -t prima-api:latest .

# 4. Start LocalStack with host binding (0.0.0.0 so minikube can reach it)
docker run --rm -p 0.0.0.0:4566:4566 localstack/localstack:3.7

# 5. Bootstrap infrastructure
cd terraform && terraform apply -var-file=local.tfvars -auto-approve && cd ..

# 6. Install the Helm chart
helm install prima-api helm/prima-api/ \
  --namespace prima \
  --create-namespace \
  -f helm/prima-api/values-local.yaml

# 7. Watch rollout
kubectl rollout status deployment/prima-api -n prima

# 8. Access the API
kubectl port-forward svc/prima-api 8000:80 -n prima
# → http://localhost:8000/docs
```

### Deploy to EKS (production)

```bash
helm upgrade --install prima-api helm/prima-api/ \
  --namespace prima \
  --create-namespace \
  --atomic \
  --timeout 10m \
  --set image.tag=<git-sha> \
  --set serviceAccount.annotations."eks\.amazonaws\.com/role-arn"="<role-arn-from-terraform>"
```

---

## Task 5 – CI/CD Pipeline

The GitHub Actions pipeline (`.github/workflows/ci-cd.yml`) has **9 jobs** that run in parallel where possible:

```
lint ──┬──► test ─────────────────────────────┐
       └──► security ──────────────────────────┤
                                               ▼
terraform-validate ────────────────────► docker-build ──► trivy-scan ──► deploy-staging
helm-lint ─────────────────────────────────────────────────────────────► deploy-production
```

| Job | What it does |
|-----|-------------|
| `lint` | Ruff (lint + format), mypy type checking |
| `test` | pytest with moto AWS mocks, coverage ≥ 80% enforced |
| `security` | Bandit SAST scan, pip-audit dependency CVE check |
| `terraform-validate` | `terraform fmt -check` + `terraform validate` |
| `helm-lint` | `helm lint` + `helm template` dry-run |
| `docker-build` | Multi-platform build, push to GHCR with SHA tag, SBOM + provenance |
| `trivy-scan` | Container CVE scan, results uploaded to GitHub Security tab |
| `deploy-staging` | Helm upgrade to staging (on `develop` branch) |
| `deploy-production` | Helm upgrade to production (on `main` branch, with environment approval gate) |

### Required GitHub secrets

| Secret | Description |
|--------|-------------|
| `STAGING_KUBECONFIG` | Base64-encoded kubeconfig for staging cluster |
| `STAGING_IAM_ROLE_ARN` | IRSA role ARN for staging |
| `PROD_KUBECONFIG` | Base64-encoded kubeconfig for production cluster |
| `PROD_IAM_ROLE_ARN` | IRSA role ARN for production |

---

## Running Tests

```bash
# Install test dependencies
pip install -r requirements.txt -r requirements-test.txt

# Run all tests
pytest

# Run with coverage report
pytest --cov=app --cov-report=term-missing

# Run a specific test class
pytest app/tests/test_users.py::TestCreateUser -v
```

Tests use **moto** to intercept all boto3 calls — no real AWS credentials or network access are required.

---

## Production Considerations

The following items are architecturally designed for but not fully provisioned in this challenge (LocalStack CE limitations or cost constraints):

| Area | What's designed | What to add for production |
|------|----------------|---------------------------|
| **Secrets** | `awsCredentialsSecret` support in Helm | Use IRSA exclusively; rotate secrets via AWS Secrets Manager + External Secrets Operator |
| **TLS** | Ingress TLS fields present | Install cert-manager + Let's Encrypt ClusterIssuer |
| **Observability** | `prometheus.io` pod annotations scaffolded | Deploy Prometheus + Grafana; add `/metrics` endpoint via `prometheus-fastapi-instrumentator` |
| **Distributed tracing** | – | Add OpenTelemetry SDK; ship traces to Jaeger / X-Ray |
| **DynamoDB backups** | PITR enabled for production | Enable on-demand backups via AWS Backup |
| **S3 replication** | Lifecycle rules configured | Add cross-region replication for disaster recovery |
| **Network policies** | – | Add Kubernetes NetworkPolicy to restrict pod-to-pod traffic |
| **WAF** | – | Attach AWS WAF to ALB/Ingress to block common attacks |
| **Rate limiting** | – | Add `slowapi` middleware or configure Ingress annotations |
| **EKS cluster** | IRSA trust policy in Terraform | Provision EKS cluster via `terraform-aws-modules/eks` |

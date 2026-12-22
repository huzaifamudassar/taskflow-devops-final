# TaskFlow — DevOps Final-Term Lab (3-tier: Frontend + Backend API + Database)

Continuation of the mid-term TaskFlow project, split into three containerised tiers:

```
Browser ──> frontend (Nginx :80)  ──/api/*──>  backend (Flask + Gunicorn :5000)  ──SQL──>  database (PostgreSQL 16 :5432)
            static HTML/CSS/JS                  REST API: /api/tasks, /api/health           persistent volume
```

| Folder | What it contains |
|---|---|
| `frontend/` | Static UI, `build.js`, Nginx config template, multi-stage `Dockerfile` |
| `backend/` | Flask REST API, unit tests (`tests/`), `Dockerfile` |
| `database/` | PostgreSQL `Dockerfile` + `init/01-schema.sql` (table + sample row) |
| `docker-compose.yml` | Runs all three services on network `taskflow_net` with volume `taskflow_db_data` |
| `.github/workflows/ci-cd.yml` | CI/CD: build → tests → Docker Hub push → Kubernetes deploy |
| `k8s/` | Namespace, Secret, ConfigMap, PVC, Deployments and Services |
| `kind-cluster.yaml` | Optional cluster config if you use `kind` instead of Docker Desktop Kubernetes |
| `selenium-tests/` | 6 Selenium end-to-end tests + HTML report |

## Quick commands (PowerShell, from this folder)

```powershell
# Section A - Docker Compose
copy .env.example .env            # then edit .env: your Docker Hub username + a DB password
docker compose up --build -d
docker compose ps                 # all 3 containers Up (healthy)
start http://localhost:8080

# Push images to Docker Hub (also done automatically by the pipeline)
docker login
docker compose push

# Section C - Kubernetes (Docker Desktop: Settings > Kubernetes > Enable)
kubectl apply -f k8s/00-namespace.yaml
kubectl apply -f k8s/
kubectl config set-context --current --namespace=taskflow
kubectl get pods
kubectl get svc
start http://localhost:30080

# Section D - Selenium
cd selenium-tests
py -m pip install -r requirements.txt
py -m pytest -v --html=report.html --self-contained-html                 # tests Docker Compose (8080)
$env:APP_URL="http://localhost:30080"; py -m pytest -v --html=report-k8s.html --self-contained-html   # tests Kubernetes
```

Backend unit tests: `cd backend; py -m pip install -r requirements-dev.txt; py -m pytest -v`

## Notes
* Before using `k8s/`, replace `yourdockerhubuser` with your Docker Hub username in `k8s/*.yaml`.
* The database has no published port in Compose and is a ClusterIP Service in Kubernetes, so it is never exposed outside.
* `docker compose down` keeps the data; `docker compose down -v` deletes the volume (and all tasks).

# Mini Shop - DevOps Microservices Project

Three Flask microservices + MySQL, deployed by a Jenkins CI/CD pipeline to Minikube,
monitored with Prometheus and Grafana.

| Service | Port | Role |
|---|---|---|
| frontend | 5000 (NodePort 30080) | Web UI, calls the other two services |
| user-service | 5001 | User CRUD, MySQL |
| product-service | 5002 | Products and orders, MySQL, validates users via user-service, /compute for load |
| mysql | 3306 | Database with PV/PVC |

## Before the first run
1. Change `DOCKERHUB_USER` in `Jenkinsfile` to your DockerHub username.
2. Add Jenkins credential `dockerhub-creds` (username + DockerHub access token).
3. Minikube must be started by the `jenkins` user with the metrics-server addon.

Full setup steps are in the project report document.

## Folder layout
- `frontend/`, `user-service/`, `product-service/` - code, Dockerfile, unit tests
- `database/init.sql` - schema and seed data
- `functional-tests/` - Selenium tests
- `k8s/` - Kubernetes manifests (Secret, ConfigMap, PV, PVC, Deployments, Services, HPA)
- `monitoring/` - Helm values, ServiceMonitor, Grafana dashboard
- `load-testing/` - Locust file
- `scripts/` - demo helper scripts

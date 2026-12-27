## Storage
Todos are stored in a Postgres 18 database that runs as a StatefulSet
(`postgres-stset`, one replica) in the `project` namespace, behind the headless
Service `postgres-svc`. Storage comes from a volumeClaimTemplate
(k3s local-path provisioner), so todos survive pod restarts.
On first start the table is created and seeded with INITIAL_TODOS.

## Configuration
- ConfigMap `todo-backend-config`: DB_HOST, DB_PORT, DB_NAME, DB_USER
  (also used by the Postgres StatefulSet)
- ConfigMap `todo-config`: MAX_TODO_LENGTH, INITIAL_TODOS and shared app settings
- Secret `postgres-secret`: POSTGRES_PASSWORD (used as DB_PASSWORD).
  Not stored in the repository, create it before deploying:

      kubectl create secret generic postgres-secret -n project \
        --from-literal=POSTGRES_PASSWORD='your-password'

## Build the image (optional)
    docker build -t yashprakashsharma/todo-backend:2.8 .
    docker push yashprakashsharma/todo-backend:2.8

## Deploy
    kubectl apply -f ../todo_app/manifests/configmap.yaml
    kubectl apply -f manifests/configmap.yaml
    kubectl apply -f manifests/postgres-service.yaml
    kubectl apply -f manifests/postgres-statefulset.yaml
    kubectl apply -f manifests/deployment.yaml
    kubectl apply -f manifests/service.yaml

## Inspect the database
    kubectl exec -it postgres-stset-0 -n project -- psql -U todos -d todos
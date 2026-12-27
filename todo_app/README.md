## Todo UI
The page has a text input (max 140 characters, with a character counter),
todos are loaded from and sent to the todo-backend service through /todos.

## Cluster setup

The Ingress needs a port mapping on the cluster:

    k3d cluster create -p 8081:80@loadbalancer -a 2

## Picture
The page shows a random picture from https://picsum.photos, cached on the
persistent volume in `/data/image` (see ../persistentvolume). It is replaced
every 10 minutes: after expiry the old picture is served once more, and the
next request fetches a new one. Cached files survive container crashes.

## Configuration
All configuration comes from environment variables, and the app exits at startup
if a required one is missing. Shared values are in `manifests/configmap.yaml`
(ConfigMap `todo-config`, namespace `project`), the rest are in the Deployment.

| Variable | Set in | Meaning |
|---|---|---|
| PORT | Deployment | port the server listens on |
| IMAGE_DIR | Deployment | where the picture is cached (must match the volume mount) |
| ENABLE_SHUTDOWN | Deployment | if "true", GET /shutdown stops the process (testing only) |
| IMAGE_URL | ConfigMap | picture source |
| IMAGE_MAX_AGE | ConfigMap | seconds before the picture expires |
| MAX_TODO_LENGTH | ConfigMap | maximum todo length, used by the UI and the backend |
| TODOS_URL | ConfigMap | path the page uses to reach the backend |
| INITIAL_TODOS | ConfigMap | todos to start with, one per line (backend only) |

## Namespace
Runs in the `project` namespace. Create it first:

    kubectl apply -f ../namespaces/project.yaml

## Deploy
# To create your custom image for application
    docker build -t YOUR_DOCKERHUB_USER/todo-app:2.6 .
    docker push YOUR_DOCKERHUB_USER/todo-app:2.6

Create secret for postgres password for todo_backend
    kubectl create secret generic postgres-secret -n project --from-literal=POSTGRES_PASSWORD='pick-a-password'

Requires the persistent volume to be set up first.

    kubectl apply -f ../persistentvolume/
    kubectl apply -f ../todo_backend/manifests/
    kubectl apply -f manifests/

## Use
Open http://localhost:8081 (the cluster must be created with
`k3d cluster create -p 8081:80@loadbalancer -a 2`).

Open http://localhost:8081 . To test a crash: `curl localhost:8081/shutdown`.
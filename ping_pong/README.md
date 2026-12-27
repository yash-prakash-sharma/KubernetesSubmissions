# Ping-pong

- GET /pingpong: responds with "pong N" and increases the counter
- GET /pings: returns the number of requests so far (used by log-output over HTTP)

The counter is stored in a Postgres database, so it survives restarts of the app.
The app waits for the database at startup and returns 503 if it becomes unavailable.

## Database
Postgres 16 runs as a StatefulSet (`postgres-ss`, one replica) in the `exercises`
namespace, behind the headless Service `postgres-svc`. Storage comes from a
volumeClaimTemplate (k3s local-path provisioner).

The password is not stored in the repository. Create the Secret first:

    kubectl create secret generic postgres-secret -n exercises \
      --from-literal=POSTGRES_PASSWORD='your-password'

## Configuration (environment variables)
PORT, DB_HOST, DB_PORT, DB_NAME, DB_USER (Deployment), DB_PASSWORD (from the Secret).
The app exits at startup if one is missing.

## Build the image (optional)
    docker build -t yashprakashsharma/ping-pong:2.7 .
    docker push yashprakashsharma/ping-pong:2.7

## Deploy
    kubectl apply -f manifests/postgres-service.yaml
    kubectl apply -f manifests/postgres-statefulset.yaml
    kubectl apply -f manifests/deployment.yaml

## Inspect the database
    kubectl exec -it postgres-ss-0 -n exercises -- psql -U pingpong -d pingpong
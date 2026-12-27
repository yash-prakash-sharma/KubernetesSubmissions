### Structure
The pod has two containers sharing an emptyDir volume mounted at /shared:
- writer: writes a timestamp and random string to /shared/log.txt every 5 seconds
- reader: serves GET /, combining the latest log line with the ping-pong count

The count is fetched over HTTP from the ping-pong service
(PING_PONG_URL, default http://ping-pong-svc:1234/pings).
If ping-pong can't be reached it shows "unavailable".

## Output
    file content: this text is from file
    env variable: MESSAGE=hello world
    2026-12-27T07:30:12.345Z: 8523ecb1-c716-4cb6-a044-b9e83bb98e43.
    Ping / Pongs: 3

## Build the reader image (optional)
    docker build -t yashprakashsharma/log-output-reader:2.1 reader

## Configuration (ConfigMap)
`manifests/configmap.yaml` defines `log-output-config` in the `exercises` namespace:
- `information.txt`: mounted as a file at `/config/information.txt`
- `MESSAGE`: passed to the reader container as an environment variable

## Deploy
    kubectl create namespace exercises
    or
    kubectl apply -f ../namespaces/exercises.yaml
    kubectl config set-context --current --namespace=exercises
    kubectl apply -f ../ping_pong/manifests/
    kubectl apply -f ../persistentvolume/
    kubectl apply -f manifests/

## Use
    curl localhost:8081/pingpong
    curl localhost:8081/pingpong
    curl localhost:8081/
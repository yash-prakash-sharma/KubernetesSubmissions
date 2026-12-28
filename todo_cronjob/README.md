# Todo cronjob

A CronJob that adds a todo every hour: "Read <URL>", where the URL is a random
Wikipedia article. The job requests https://en.wikipedia.org/wiki/Special:Random,
reads the redirect's Location header and POSTs the todo to the todo-backend.
If the todo would be longer than MAX_TODO_LENGTH, it picks another article.

Runs in the `project` namespace.

## Configuration
ConfigMap `todo-cronjob-config`: WIKI_RANDOM_URL, TODO_BACKEND_URL, USER_AGENT, MAX_ATTEMPTS.
MAX_TODO_LENGTH comes from the `todo-config` ConfigMap, shared with the app and backend.

## Build the image (optional)
    docker build -t yashprakashsharma/todo-cronjob:2.9 .
    docker push yashprakashsharma/todo-cronjob:2.9

## Deploy
Requires the todo-backend and `todo-config` to be deployed first.

    kubectl apply -f manifests/

## Trigger a run manually
    kubectl create job --from=cronjob/todo-wikipedia-cron manual-test -n project
    kubectl logs -n project job/manual-test
    kubectl delete job manual-test -n project
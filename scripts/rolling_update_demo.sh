#!/bin/bash
# Run this in one terminal BEFORE pushing a new version; it shows the app never goes down.
URL=http://$(minikube ip):30080/health
echo "Polling $URL every second (Ctrl+C to stop)"
while true; do
  echo "$(date +%T)  $(curl -s -o /tmp/h.json -w '%{http_code}' $URL)  $(cat /tmp/h.json)"
  sleep 1
done

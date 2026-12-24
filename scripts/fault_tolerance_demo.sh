#!/bin/bash
# Kills one product-service pod and shows Kubernetes creating a replacement.
echo "== Pods before failure =="
kubectl get pods -l app=product-service -o wide
POD=$(kubectl get pods -l app=product-service -o jsonpath='{.items[0].metadata.name}')
echo "== Deleting pod $POD (simulated crash) =="
kubectl delete pod "$POD" --wait=false
sleep 3
echo "== Pods immediately after failure =="
kubectl get pods -l app=product-service
kubectl wait --for=condition=Ready pod -l app=product-service --timeout=120s
echo "== Pods after recovery =="
kubectl get pods -l app=product-service -o wide
echo "== Application check =="
curl -s -o /dev/null -w "Frontend HTTP status: %{http_code}\n" http://$(minikube ip):30080/

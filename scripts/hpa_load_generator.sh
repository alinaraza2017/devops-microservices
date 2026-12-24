#!/bin/bash
# Gradually increases load on product-service using busybox pods inside the cluster.
for i in 1 2 3; do
  echo "Starting load generator $i"
  kubectl run load-generator-$i --image=busybox:1.36 --restart=Never -- \
    /bin/sh -c "while true; do wget -q -O- http://product-service:5002/compute?n=50000 >/dev/null; done"
  sleep 60
done
echo "Watch scaling with: kubectl get hpa product-service-hpa -w"
echo "Stop load with:     kubectl delete pod load-generator-1 load-generator-2 load-generator-3"

#!/bin/bash
# Exposes the app, Grafana and Prometheus on the EC2 public IP (run as jenkins user).
pkill -f "kubectl port-forward" 2>/dev/null
nohup kubectl port-forward --address 0.0.0.0 svc/frontend 8081:5000 >/tmp/pf-app.log 2>&1 &
nohup kubectl port-forward --address 0.0.0.0 svc/monitoring-grafana -n monitoring 3000:80 >/tmp/pf-grafana.log 2>&1 &
nohup kubectl port-forward --address 0.0.0.0 svc/monitoring-kube-prometheus-prometheus -n monitoring 9090:9090 >/tmp/pf-prom.log 2>&1 &
IP=$(curl -s http://checkip.amazonaws.com)
echo "Application : http://$IP:8081"
echo "Grafana     : http://$IP:3000  (admin / admin123)"
echo "Prometheus  : http://$IP:9090"

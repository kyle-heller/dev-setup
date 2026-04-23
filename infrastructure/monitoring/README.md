# Monitoring

kube-prometheus-stack (Prometheus + Grafana) with custom ServiceMonitors.

## Install

```
make monitoring-install
```

## Access Grafana

```
kubectl port-forward svc/monitoring-grafana 3000:80 -n monitoring
```

Default creds: admin / prom-operator (change these).

## Dashboards

Dashboards are loaded from ConfigMaps with the label `grafana_dashboard: "1"`. The Grafana sidecar picks them up automatically. Drop a new ConfigMap in the monitoring namespace and it'll show up.

# Prometheus and Grafana monitoring

A small monitoring stack I can run on one server with Docker Compose. Prometheus collects metrics, node exporter exposes host metrics, Alertmanager receives alerts and Grafana shows a ready dashboard.

## What is inside

- `docker-compose.yml` runs prometheus, grafana, node exporter and alertmanager
- `prometheus/prometheus.yml` has the scrape jobs and the alertmanager target
- `prometheus/alerts.yml` has rules for a down target, high cpu, high memory and low disk space
- `alertmanager/alertmanager.yml` groups alerts by name and instance
- `grafana/provisioning` adds the prometheus datasource and loads dashboards from disk
- `grafana/dashboards/node-overview.json` is the host dashboard
- `tools/check_config.py` checks that service names and targets match each other

Data stays in named volumes so a container restart does not wipe history. Prometheus keeps 15 days of data by default. Grafana waits for the prometheus health check before it starts.

## Run it

Copy the example env file and change the grafana password first.

```bash
cp .env.example .env
docker compose up -d
docker compose ps
```

Then open these pages on the server:

- Grafana: http://localhost:3000
- Prometheus: http://localhost:9090
- Alertmanager: http://localhost:9093
- Node exporter metrics: http://localhost:9100/metrics

The dashboard called Node overview should already be there. It shows target status, cpu usage, memory usage, disk usage and network receive rate.

## Check the config without docker

```bash
python3 tools/check_config.py
```

This only uses the python standard library. It checks that every scrape target is a real compose service, alert names are unique, the grafana datasource uses the prometheus service name and every dashboard panel has a query.

If promtool is installed, the rule file can also be checked with:

```bash
promtool check rules prometheus/alerts.yml
promtool check config prometheus/prometheus.yml
```

## Alerts

The alertmanager receiver in this repo drops alerts on purpose. It is a safe default for a home server. To get real notifications, add a webhook or email block under the default receiver and keep any password or token in the env file, not in git.

## Notes from building this

The mistake I hit first was the grafana datasource url. I wrote localhost because that is the address in my browser. Inside the grafana container localhost means grafana itself, so the datasource has to use the compose service name prometheus. The checker script now catches that.

Prometheus scraping itself on localhost is fine though. That target lives inside the prometheus container, so localhost is correct there. The checker allows that one case.

Node exporter needs the host root filesystem mounted read only and the host pid namespace. Without those two settings it reports container numbers instead of host numbers.

"""Check that the monitoring config files point at each other correctly.

This uses only the standard library so it can run anywhere python3 runs.
It does not replace promtool. It catches the wiring mistakes that are
easy to make in a compose stack, like a service name that does not
exist or a grafana datasource that points at localhost from inside
the grafana container.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
errors = []


def read(path):
    full = ROOT / path
    if not full.exists():
        errors.append(f"missing file: {path}")
        return ""
    return full.read_text()


def service_names(compose_text):
    names = []
    in_services = False
    for line in compose_text.splitlines():
        if line == "services:":
            in_services = True
            continue
        if in_services:
            match = re.match(r"^  ([a-z0-9-]+):$", line)
            if match:
                names.append(match.group(1))
            elif line and not line.startswith(" "):
                break
    return names


def main():
    compose = read("docker-compose.yml")
    services = service_names(compose)
    for needed in ["prometheus", "grafana", "node-exporter", "alertmanager"]:
        if needed not in services:
            errors.append(f"compose is missing the {needed} service")

    prometheus = read("prometheus/prometheus.yml")
    for target in re.findall(r"-\s+([a-z0-9-]+):\d+", prometheus):
        # localhost is fine here because prometheus scrapes itself
        if target != "localhost" and target not in services:
            errors.append(f"prometheus target {target} is not a compose service")

    if "alerts.yml" not in prometheus:
        errors.append("prometheus.yml does not load alerts.yml")

    alerts = read("prometheus/alerts.yml")
    names = re.findall(r"-\s+alert:\s+(\S+)", alerts)
    if len(names) != len(set(names)):
        errors.append("alert names are not unique")
    if not names:
        errors.append("no alert rules found")

    datasource = read("grafana/provisioning/datasources/prometheus.yml")
    match = re.search(r"url:\s+http://([^:/]+):(\d+)", datasource)
    if not match:
        errors.append("grafana datasource has no url")
    elif match.group(1) not in services:
        errors.append(
            "grafana datasource host "
            + match.group(1)
            + " is not a compose service name"
        )

    dashboard_text = read("grafana/dashboards/node-overview.json")
    try:
        dashboard = json.loads(dashboard_text)
        panels = dashboard.get("panels", [])
        if not panels:
            errors.append("dashboard has no panels")
        for panel in panels:
            uid = panel.get("datasource", {}).get("uid")
            if uid != "prometheus":
                errors.append(f"panel {panel.get('title')} uses datasource uid {uid}")
            if not panel.get("targets"):
                errors.append(f"panel {panel.get('title')} has no query")
    except json.JSONDecodeError as exc:
        errors.append(f"dashboard json is broken: {exc}")

    env_example = read(".env.example")
    if "GF_ADMIN_PASSWORD" not in env_example:
        errors.append(".env.example does not mention GF_ADMIN_PASSWORD")

    if errors:
        for error in errors:
            print("ERROR:", error)
        return 1

    print(f"ok: {len(services)} services, {len(names)} alert rules, dashboard panels checked")
    return 0


if __name__ == "__main__":
    sys.exit(main())

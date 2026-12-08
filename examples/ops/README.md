# Running it in production

| Example | What it shows |
|---|---|
| [PRJEDU_monitor](PRJEDU_monitor/) | `/metrics` for Prometheus, a ready-made Grafana dashboard, `/health/live|ready|primary|standby` for Kubernetes and load balancers, MQTT `$SYS` |
| [PRJEDU_fleet](PRJEDU_fleet/) | the centre of a fleet of nodes: a package repository AySVC pulls from, node reports, and signed update jobs published ring by ring |

PRJEDU_fleet updates the engines themselves; a fleet of field devices (RTUs) registered behind one broker is [protocols/PRJEDU_rtus](../protocols/PRJEDU_rtus/).

The guides: [docs/16_Metrics_and_Health.md](../../docs/16_Metrics_and_Health.md), [docs/17_Updates_and_the_Fleet.md](../../docs/17_Updates_and_the_Fleet.md).

[All examples](../README.md)

# FastAPI + OpenTelemetry + Collector + Prometheus + Grafana (local)

Local observability lab: a FastAPI service emits OpenTelemetry traces and
metrics, the OpenTelemetry Collector receives OTLP, Prometheus scrapes the
Collector's Prometheus exporter, and Grafana queries Prometheus.

This is a local lab, not a production deployment. It uses no cloud account
and no credentials.

## Architecture

```text
curl -> FastAPI:8000 -> Collector:4318 -> Prometheus:9090 -> Grafana:3000
                                 -> debug exporter in Collector logs
```

There is no persistent trace backend yet (no Tempo/Jaeger). Traces are
visible through the Collector debug exporter logs.

## Runtime evidence — 2026-12-28

Executed locally with Docker Compose:

- 4 containers up: app, collector, prometheus, grafana.
- `GET /`, `GET /health`, and `GET /items/7` returned OK.
- `GET /items/-1` returned a controlled HTTP 400 and recorded an exception
  on the span.
- Collector debug exporter showed trace batches of 14 and 4 spans.
- Prometheus returned `demo_requests_total` by route:
  `/ = 1`, `/health = 1`, `/items/{item_id} = 3`.
- Grafana local datasource `Prometheus-local` showed 14 active metrics.
- After pinning images by digest and migrating away from the deprecated
  Collector `batch` processor, a retest showed traces with 4 spans and no
  batch/deprecated warning.

## Run locally

```bash
docker compose up --build -d
curl http://127.0.0.1:8000/
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/items/7
curl -i http://127.0.0.1:8000/items/-1
docker compose logs --tail=120 collector
docker compose ps
```

Grafana: http://127.0.0.1:3000  
Prometheus: http://127.0.0.1:9090

## Tests

```bash
python3 -m unittest discover -s tests -v
docker compose config
```

## Notes

- Collector, Prometheus, and Grafana images are pinned by digest observed
  during the local run. Collector version observed: 0.167.0.
- The Collector warned that the `batch` processor is deprecated, so batching
  was moved to exporter-level `sending_queue.batch` on the debug exporter.
  The Prometheus exporter remains pull-based.
- Limits: no auth, TLS, retention, alerting, persistent trace backend, or
  production deployment.

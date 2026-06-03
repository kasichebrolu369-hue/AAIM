# Automated Alerting & Incident Management (AAIM) System

A thesis-backed AIOps research ecosystem for reproducible operational intelligence, integrating synthetic telemetry generation, ensemble anomaly detection, automated alerting, incident lifecycle orchestration, and closed-loop remediation.

## 🎯 Core Capabilities

- Synthetic data generation for cloud-native metrics and logs
- Ensemble anomaly detection with Isolation Forest, DBSCAN, LOF, and Deep Autoencoders
- Rule-based alerting and alert deduplication
- Automated incident creation, SLA/SLO tracking, and escalation workflows
- Closed-loop remediation with actionable incident recovery steps
- Containerised deployment with Prometheus, Grafana, and API services

## 📌 Thesis Research Highlights

This repository implements the AAIM system described in `THESIS_Report/`.

- Dual-layer ensemble detection achieves ROC-AUC = 0.9934
- Precision = 77.50%; Recall = 67.99%; F1-Score = 0.7243
- 95.08% alert signature reduction via deduplication
- Real-time SLA/SLO compliance tracking across incident lifecycle
- 90.50% automated remediation success rate on incident-driven actions

## 🏗️ System Architecture

AAIM is organised as a layered operational intelligence stack:

- Synthetic Data Layer: metrics and log generation with anomaly injection
- Collection Layer: Prometheus and telemetry ingestion
- Processing Layer: rule engine and ensemble anomaly detection
- Incident Management Layer: incident creation, escalation, and tracking
- Remediation Layer: automated response and recovery actions
- Visualization Layer: dashboards and API-driven observability

## 📁 Repository Structure

```
aaim-system/
├── src/
│   ├── api/
│   │   ├── main.py
│   │   ├── models.py
│   │   ├── routes/
│   │   ├── services/
│   │   └── config/
│   ├── alerting/
│   │   ├── alerting_service.py
│   │   ├── alert_manager.py
│   │   ├── rules_engine.py
│   ├── automation/
│   │   ├── realtime_alert_monitor.py
│   ├── data_generation/
│   │   ├── metrics_generator.py
│   │   ├── logs_generator.py
│   ├── incident_management/
│   │   ├── incident_creator.py
│   │   ├── external_integrations.py
│   ├── ml_models/
│   │   ├── anomaly_detector.py
│   ├── remediation/
│   │   ├── remediation_engine.py
├── config/
│   ├── alerting_rules.yaml
│   ├── escalation_policies.yaml
│   ├── remediation_workflows.yaml
│   ├── sla_slo_config.yaml
│   ├── grafana-datasources.yml
│   ├── logstash.conf
│   ├── prometheus.yml
├── dashboards/
│   ├── overview.json
│   ├── pipeline_monitoring.json
├── docker/
│   ├── docker-compose.yml
│   ├── Dockerfile.api
│   ├── Dockerfile.alerting
│   ├── Dockerfile.data_gen
├── tests/
│   ├── test_alerting.py
│   ├── test_alert_services.py
├── THESIS_Report/
│   ├── abstract.tex
│   ├── main.tex
│   ├── Chapters/
│   ├── References.bib
├── requirements.txt
├── .env.example
├── README.md
```

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.9+
- `.env` configured from `.env.example`

### Launch the system

```bash
cd aaim-system
cp .env.example .env
docker-compose -f docker/docker-compose.yml up -d
```

### Verify services

```bash
docker-compose -f docker/docker-compose.yml ps
```

### Access the platform

- Grafana: http://localhost:3000
- Prometheus: http://localhost:9090
- API docs: http://localhost:8000/docs

## 🧪 Run Tests

```bash
pytest tests/ -v
```

## 📄 Thesis Documentation

Read `THESIS_Report/` for the full research report, experimental validation, and statistical results.

## 🤝 Contributing

Extend the system using existing modules and add tests for new features.

## 📜 License

MIT License

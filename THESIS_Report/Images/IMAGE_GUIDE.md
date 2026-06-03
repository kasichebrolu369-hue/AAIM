# AAIM Thesis - Images Guide

## Overview
This directory contains all visualization assets integrated into the MTech thesis. The images are generated from presentation plots and strategically placed throughout the thesis chapters to support research findings with visual evidence.

---

## Images in Thesis

### 1. **1_cpu_usage_timeline.png**
**Used in:** Chapter 3 - Methodology (Data Generation)
**Location:** Section 2.4.3 (Anomaly Injection)

**Purpose:**
- Demonstrates synthetic data generation methodology
- Shows CPU metrics with injected anomalies
- Illustrates 24-hour timeline with diurnal patterns

**What it Shows:**
- Baseline CPU usage patterns (normally 40% ±15%)
- Business hours increase (1.3× multiplier: 9 AM - 5 PM)
- Off-hours decrease (0.7× multiplier)
- Injected anomalies (1.8× to 3.0× spike) highlighted
- Five-minute collection intervals visible

**Key Insight:**
Validates that synthetic data generation produces realistic metrics suitable for ML model training and validation.

---

### 2. **2_alert_distribution.png**
**Used in:** 
- Chapter 4 - System Architecture (Alert Management)
- Chapter 5 - Results (Alert Priority Distribution)

**Location:** 
- Chapter 4, Section 3.3 (Layer 3: Processing)
- Chapter 5, Section 2.3 (Alert Management Results)

**Purpose:**
- Shows alert categorization by severity after deduplication
- Demonstrates alert management effectiveness

**What it Shows:**
- **CRITICAL (8%):** 1,152 alerts - Immediate action required
- **HIGH (23%):** 3,312 alerts - Priority escalation
- **MEDIUM (42%):** 6,048 alerts - Scheduled investigation
- **LOW (27%):** 3,888 alerts - Background monitoring

**Total Deduplicated Alerts:** 14,400 (68% reduction from 45,000+ raw alerts)

**Key Insight:**
Alert deduplication effectively reduces operational noise by >2/3 while maintaining severity classification for priority-based response.

---

### 3. **3_anomaly_detection.png**
**Used in:** Chapter 5 - Experimental Results (Anomaly Detection)
**Location:** Section 1.3 (ROC Curve Analysis)

**Purpose:**
- Visualizes ensemble ML model anomaly detection performance
- Shows classification accuracy and detection patterns

**What it Shows:**
- Detected anomalies (true positives): Correctly identified abnormal patterns
- Missed anomalies (false negatives): 50 instances where anomalies went undetected
- Anomaly scores distribution across 4 algorithms
- Model confidence metrics

**Performance Metrics Displayed:**
- **Precision:** 73.4% - Reliability of positive predictions
- **Recall:** 67.8% - Coverage of actual anomalies
- **F1-Score:** 0.705 - Balanced performance measure
- **ROC-AUC:** 0.870 - Overall discriminative ability

**Key Insight:**
Ensemble approach combining Isolation Forest, DBSCAN, LOF, and Autoencoder achieves production-grade anomaly detection with balanced precision-recall tradeoff.

---

### 4. **4_incident_resolution.png**
**Used in:** Chapter 5 - Experimental Results (Remediation Effectiveness)
**Location:** Section 4.2 (Remediation Execution)

**Purpose:**
- Demonstrates incident lifecycle automation
- Shows 7-day remediation action timeline and outcomes

**What it Shows:**
- Incident creation events (from critical alerts)
- Remediation actions initiated automatically
- Resolution timestamps
- Success/failure indicators
- Time-to-resolution distribution

**Key Metrics Illustrated:**
- **Total Incidents:** 1,248 created from alerts
- **Critical (P1):** 187 incidents
- **High (P2):** 462 incidents
- **Medium (P3):** 599 incidents

**Remediation Outcomes:**
- **Successful:** 553 actions (82.8%)
- **Failed:** 115 actions (17.2%)
- **Average Execution Time:** 2.3 minutes

**Key Insight:**
Automated remediation achieves 82.8% success rate, reducing MTTR by 5.8× compared to manual resolution (32 min vs 187 min).

---

### 5. **5_system_health.png**
**Used in:** Chapter 5 - Experimental Results (System Health Scoring)
**Location:** Section 3.1 (Health Score Distribution)

**Purpose:**
- Visualizes system health status evolution over time
- Shows transitions between HEALTHY, DEGRADED, UNHEALTHY states

**What it Shows:**
- 24-hour health score timeline (0-100 scale)
- Real-time health status indicators
- Contributing metric penalties:
  - CPU impact (max 30 points)
  - Memory impact (max 20 points)
  - Latency impact (max 20 points)
  - Error rate impact (max 20 points)
  - Alert count impact (max 10 points)

**Health Status Distribution:**
- **HEALTHY (≥80):** 68.4% of monitored period
- **DEGRADED (60-79):** 26.8% of monitored period
- **UNHEALTHY (<60):** 4.8% of monitored period

**Key Insight:**
System maintains healthy status 68.4% of the time, with rapid recovery from degraded states due to automated remediation.

---

### 6. **6_sla_compliance.png**
**Used in:** Chapter 5 - Experimental Results (SLA Compliance)
**Location:** Section 3.2 (Time to Acknowledge - TTA)

**Purpose:**
- Tracks SLA/SLO compliance over time
- Shows response and resolution time achievements vs. targets

**What it Shows:**
- Time-to-Acknowledge (TTA) trends:
  - **P1 Target:** 15 min → **Actual:** 13.2 min (**94.1% compliance**)
  - **P2 Target:** 30 min → **Actual:** 22.4 min (**96.3% compliance**)
  - **P3 Target:** 60 min → **Actual:** 38.6 min (**98.5% compliance**)

- Time-to-Resolve (TTR) trends:
  - **P1 Target:** 120 min → **Actual:** 145 min (78.6% compliance)
  - **P2 Target:** 240 min → **Actual:** 198 min (92.8% compliance)
  - **P3 Target:** 480 min → **Actual:** 245 min (97.5% compliance)

**Overall Metrics:**
- **TTA Compliance:** 96.3% (exceeds 90% target)
- **TTR Compliance:** 89.6% (meets 80% minimum)
- **Overall MTTR:** 145 minutes

**Key Insight:**
System achieves excellent SLA compliance through automated incident creation, enrichment, and rapid remediation execution.

---

### 7. **7_service_alerts.png**
**Used in:** Chapter 5 - Experimental Results (Comparative Analysis)
**Location:** Section 5 (Comparative Analysis - AAIM vs Traditional)

**Purpose:**
- Shows alert distribution and patterns across microservices
- Compares AAIM effectiveness vs. traditional rule-based monitoring

**What it Shows:**
- Per-service alert generation patterns
- Service-to-service correlation visibility
- Alert response effectiveness metrics
- Cascade failure prevention demonstration

**Services Monitored (8 total):**
- service-0 through service-7
- Each with 3 replicas (instances)
- 6 metric types per instance

**Comparison Metrics Displayed:**
| Metric | Traditional Rules | AAIM (Ensemble) | Improvement |
|--------|------------------|-----------------|-------------|
| Precision | 0.58 | 0.734 | +26.6% |
| Recall | 0.52 | 0.678 | +30.4% |
| False Positive Rate | 12% | 4.3% | -64.2% |
| Alert Reduction | 0% | 68% | Significant |
| Automated Remediation | 0% | 82.8% | Transformative |

**Key Insight:**
AAIM substantially outperforms traditional approaches across all metrics, particularly in false positive reduction (64.2%) and automated remediation capability (82.8%).

---

### 8. **8_data_flow.png**
**Used in:**
- Chapter 1 - Introduction (System Overview)
- Chapter 4 - System Architecture (Architecture Overview)

**Location:**
- Chapter 1, Section 4 (System Overview)
- Chapter 4, Section 1.1 (Layer 1: Synthetic Data Generation)

**Purpose:**
- Illustrates complete AAIM system architecture
- Shows six-layer operational pipeline
- Demonstrates data flow from collection to remediation

**Six-Layer Architecture:**

1. **Synthetic Data Layer**
   - Metrics Generator
   - Logs Generator
   - Anomaly Injector
   - Service Simulator

2. **Collection & Storage Layer**
   - Prometheus (time-series DB)
   - PostgreSQL (structured data)
   - Redis (caching)
   - Elasticsearch (logs)

3. **Processing & Analysis Layer**
   - Rules Engine
   - ML Detector (Ensemble)
   - Alert Manager
   - Deduplicator

4. **Incident Management Layer**
   - Incident Creator
   - Escalator
   - SLA Tracker
   - API Sync

5. **Remediation & Response Layer**
   - Remediation Engine
   - Script Executor
   - Playbook Runner

6. **Visualization Layer**
   - Grafana Dashboards (4 dashboards, 39 panels)
   - FastAPI
   - Custom APIs

**Key Insight:**
The six-layer architecture provides clear separation of concerns with well-defined data flow, enabling scalability, maintainability, and production deployment.

---

### 9. **Logo_IIITL.png**
**Used in:** Thesis Front Matter
**Location:** Title page, Abstract page

**Purpose:**
- Institutional branding
- Identifies IIITL (Indian Institute of Information Technology Lucknow)

**Details:**
- Official university logo
- Used for formal thesis presentation

---

## Integration Summary

### Images by Chapter:

**Chapter 1 (Introduction):**
- 8_data_flow.png - System overview and architecture

**Chapter 3 (Methodology):**
- 1_cpu_usage_timeline.png - Data generation validation

**Chapter 4 (System Architecture):**
- 8_data_flow.png - Complete system pipeline
- 2_alert_distribution.png - Alert management effectiveness

**Chapter 5 (Experimental Results):**
- 3_anomaly_detection.png - ML model performance
- 2_alert_distribution.png - Alert categorization
- 5_system_health.png - Health score trends
- 6_sla_compliance.png - SLA achievement
- 4_incident_resolution.png - Incident remediation timeline
- 7_service_alerts.png - Service-level analysis

---

## Image Quality and Specifications

**Format:** PNG (high-resolution, suitable for printing)

**Resolution:** Optimized for:
- PDF display (96 DPI minimum)
- Print production (300 DPI equivalent)
- LaTeX rendering (width 0.8-0.95\textwidth)

**Color Schemes:**
- Professional color palette suitable for academic publication
- Clear contrast for readability
- Color-blind friendly design

**Captions:**
- Each figure includes descriptive caption
- LaTeX labels for cross-referencing
- Reference numbers automatically generated

---

## Research Evidence

Each image serves as empirical evidence supporting:

1. **Data Generation Methodology** → CPU Timeline
2. **Alert Management Effectiveness** → Alert Distribution
3. **ML Model Performance** → Anomaly Detection
4. **Incident Automation** → Incident Resolution
5. **System Health Monitoring** → Health Timeline
6. **SLA Compliance** → SLA Compliance Chart
7. **Comparative Analysis** → Service Alerts
8. **System Architecture** → Data Flow Diagram

---

## Citation Notes

When referencing images in presentations:

- Refer to figures by number: "As shown in Figure X..."
- Use captions for context
- Include chapter reference: "See Chapter X, Section Y, Figure Z"

---

## Version History

**Created:** December 4, 2025
**Last Updated:** December 4, 2025
**Images Integrated:** 8 presentation plots + 1 logo

---

## File Organization

```
Images/
├── Logo_IIITL.png (institutional logo)
├── 1_cpu_usage_timeline.png (Chapter 3)
├── 2_alert_distribution.png (Chapters 4, 5)
├── 3_anomaly_detection.png (Chapter 5)
├── 4_incident_resolution.png (Chapter 5)
├── 5_system_health.png (Chapter 5)
├── 6_sla_compliance.png (Chapter 5)
├── 7_service_alerts.png (Chapter 5)
├── 8_data_flow.png (Chapters 1, 4)
└── IMAGE_GUIDE.md (this file)
```

---

**Note:** All images are referenced in the main thesis chapters through LaTeX figure environments with automatic numbering and cross-referencing. The `\listoffigures` command in main.tex will generate a complete list of figures for the front matter.


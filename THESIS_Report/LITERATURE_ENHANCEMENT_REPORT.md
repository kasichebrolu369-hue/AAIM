# Literature Enhancement Report
## AAIM System Thesis — Phase 10 Literature Review Enhancement
**Scope:** Analysis of all 51 PDFs in `Aiops_Research_Papers/` against the current `References.bib`  
**Date:** Session 6 (Literature Enhancement Phase)  
**Final bibliography count:** 35 entries (was 33)

---

## Phase 1 — Paper Inventory (All 51 Files)

### 1.1 Papers Already in Bibliography (33 confirmed)

| Cite Key | Filename | Venue | Status |
|---|---|---|---|
| `liu2008isolation` | *(foundational)* | IEEE ICDM 2008 | ✅ Already complete |
| `ester1996density` | *(foundational)* | KDD-96 | ✅ Already complete |
| `breunig2000lof` | *(foundational)* | ACM SIGMOD 2000 | ✅ Already complete |
| `sakurada2014anomaly` | *(foundational)* | MLSDA 2014 | ✅ Already complete |
| `dietterich2000ensemble` | *(foundational)* | MCS 2000 | ✅ Already complete |
| `kleinrock1975queueing` | *(foundational)* | Book 1975 | ✅ Already complete |
| `fawcett2006roc` | *(foundational)* | Pattern Recog. Letters 2006 | ✅ Already complete |
| `agresti2012categorical` | *(foundational)* | Wiley 2012 | ✅ Already complete |
| `wilson1927probable` | *(foundational)* | JASA 1927 | ✅ In bib, **now cited** in Ch5 |
| `pressman2014software` | *(foundational)* | McGraw-Hill 2014 | ✅ Already complete |
| `sommerville2016software` | *(foundational)* | Pearson 2016 | ✅ Already complete |
| `aiops2024anomaly` | AIOps-Driven_Enhancement...pdf | IEEE Conf. 2024 | ✅ Cited |
| `ml2024vulnerability` | A_Machine_Learning-based...pdf | IEEE Conf. 2024 | ✅ Cited |
| `sla2024multiagent` | Combining_multi-agent...pdf | Intl. Conf. Cloud 2024 | ✅ Cited |
| `aiops2025devops` | AIOps_in_DevOps...pdf | **ICSADL 2024** | ✅ Venue fixed |
| `contextaware2025clustering` | A_Context-Aware_Clustering...pdf | **IEEE TSE 51(1):153, Jan 2025** | ✅ Venue complete |
| `bestpractices2025aiops` | Best_Practices_Implementing...pdf | IEEE Conf. 2024 | ✅ Cited |
| `energyefficient2025aiops` | Designing_an_AIOps...pdf | Intl. Conf. 2025 | ✅ Cited |
| `mlops2025aiops` | From_Ops_to_Experience...pdf | **WCONF 2025** | ✅ Venue fixed |
| `hybrid2025aiops` | Hybrid_AIOps...pdf | **IEEE GCAT 2025** | ✅ Venue fixed |
| `hyperautomated2025aiops` | Hyper-Automated_AIOps...pdf | Intl. Conf. 2025 | ✅ Cited |
| `loglabeler2025` | LogLabeler...pdf | **IEEE TSC 18(6):3973, Nov/Dec 2025** | ✅ Venue complete |
| `contextaware2025anomaly` | Toward_Context-Aware...pdf | IEEE TNSM 2026 | ✅ Cited |
| `dang2019aiops` | AIOps_Real-World_Challenges...pdf | ICSE 2019 | ✅ Already complete |
| `cabello2025aisystemsslr` | AIOps-for-log-anomaly...pdf | **ISA 28:200608, 2025** | ✅ Vol/pages added |
| `cabello2026logbert` | Log-anomaly-detection...pdf | **SSC 8:200475, 2026** | ✅ Vol/pages added |
| `johnphill2026cross` | Cross_a_cloud-native...pdf | Cybersecurity 2026 | ✅ Already complete |
| `faseeha2025observability` | Observability_in_Microservices...pdf | **IEEE Access 2025** (DOI verified) | ✅ Already complete |
| `nawaz2018sla` | 1-s2.0-S0167739X1732280X-main.pdf | FGCS 84:78-97, 2018 | ✅ Already complete |
| `chatterjee2025opsintel` | operational_intelligence.pdf | arXiv 2025 | ✅ Cited |
| `gibadullin2021incident` | Development_of_the_System...pdf | RusAutoCon 2021 | ✅ Already complete |
| `zhang2024aiops_industrial` | Research-of-artificial-intelligence...pdf | RESS 241:109634, 2024 | ✅ Already complete |
| `fodor2025adaptive` | Adaptive_Monitoring...pdf | IEEE NetSoft 2025 | ✅ Already complete |

---

### 1.2 Papers NOT Added (with justification)

| Filename | Topic | Reason Not Added |
|---|---|---|
| `1-s2.0-S1568494626009324-main.pdf` | AI for crowd anomaly detection (Applied Soft Computing, 2026) | **Irrelevant domain** — crowd surveillance, not IT operations |
| `1-s2.0-S1877050925019763-main.pdf` | DevOps transaction monitoring (Procedia CS, 2025) | Weakly relevant; AAIM uses no transaction monitoring layer |
| `1-s2.0-S2468227625006180-main.pdf` | FUSE-Net ensemble for cloud transport security (Sci. African, 2026) | **Irrelevant domain** — transport/mobility security |
| `1-s2.0-S266651902600052X-main.pdf` | Edge computing for photovoltaic systems (Unconv. Resources, 2026) | **Irrelevant domain** — solar/energy, not IT ops |
| `1-s2.0-S2666827025001483-main.pdf` | Causal AI for supply chain KPI (ML with Apps, 2025) | **Irrelevant domain** — supply chain management |
| `1-s2.0-S3051051126000027-main.pdf` | AI for business competitiveness (Adv. Bus. Mgmt., 2026) | **Irrelevant domain** — business management |
| `20.pdf` | Cloud-native monitoring strategies | No verifiable venue; generic author names |
| `2025-2.pdf` | Review of cloud-native monitoring and logging (IJSRET, 2025) | Overlaps coverage already provided by faseeha2025observability |
| `24.pdf` | Cloud-native compliance SLAs | No verifiable venue; generic author names |
| `8.pdf` | Cloud-native monitoring with Prometheus and Grafana | No verifiable venue; generic author names |
| `AAA1.pdf` | Ensemble ML for cloud traffic threat prediction | No journal; narrow focus (cybersecurity threats, not AIOps) |
| `ArticleResearchPaper-5.pdf` | Monitoring and observability solutions (EJAET, 2023) | Low-impact venue; content covered by faseeha2025observability |
| `Artificial_Intelligence_Learning...pdf` | AI learning perceptions in engineering students | **Irrelevant domain** — education research |
| `AutomatedIncidentCorrelation...pdf` | Automated incident correlation/resolution in EOCs | **No venue, no publisher** — unverifiable; cannot cite in thesis |
| `AutomatedIncidentResponse...pdf` | Automated incident response in DevSecOps (Dec 2025) | **No venue** — single author preprint; cannot cite |
| `EnhancingCloud-NativeSecuritywith...pdf` | Runtime threat detection and automated remediation | No clear venue; security-first framing, not AIOps-first |
| `ICTACTPaper.pdf` | IAIS architecture for SLA monitoring (ICTACT, 2015) | **Outdated** (2015); superseded by nawaz2018sla |
| `ObservabilityinSpringBoot...pdf` | Observability in Spring Boot microservices | No clear venue; content covered by faseeha2025observability |
| `OperationalIntelligenceatEnterpriseScale.pdf` | Operational Intelligence at Enterprise Scale (Chatterjee) | Duplicate author/topic as `chatterjee2025opsintel` — adds no new contribution |
| `SARMF_Smart_Contract...pdf` | Smart contract automated remediation (protocols.io, 2026) | **Irrelevant domain** — blockchain/smart contracts |
| `TheRoleofAI...OperationalCosts...pdf` | AI reducing operational costs in business production | Weakly relevant; business production, not IT operations |
| `The_Convergence_of_AI...OilGas...pdf` | AI in oil and gas industry | **Irrelevant domain** — oil and gas |
| `V25I12047 (1).pdf` | Duplicate of V25I12047.pdf | Duplicate file |
| `V25I12047.pdf` | Smart Networking for Automated Incident Management (IJESAT, 2025) | Low-impact journal; content covered by gibadullin2021incident |
| `Paper+2+(2026.5.6)+Intelligent+Cloud+Monitoring+Using+AIOps.pdf` | Intelligent Cloud Monitoring Using AIOps in Azure | **ADDED** → see §2 below |
| `Intelligent_Automation_for_CD_and_Monitoring...pdf` | Intelligent Automation for CD and Autonomous Monitoring | **ADDED** → see §2 below |

---

## Phase 2 — New Papers Added (2 additions)

### 2.1 `chandwani2026aiops_azure`
- **Title:** Intelligent Cloud Monitoring Using AIOps in the Microsoft Azure Ecosystem  
- **Author:** Siddharth Chandwani (LyondellBasell Chemical Company, Houston, TX)  
- **Venue:** Frontiers in Computer Science and Artificial Intelligence (FCSAI), ISSN 2978-8048, Al-Kindi Center  
- **DOI:** 10.32996/fcsai  
- **Year:** 2026  
- **Relevance:** HIGH — directly parallels the AAIM architecture (telemetry ingestion → ML ensemble → automated alerting). Provides a cloud-platform comparator for positioning AAIM's open-source, vendor-neutral approach  
- **Citation added:** Chapter 2, §Related Systems, after `\subsection{Commercial AIOps Platforms}`

### 2.2 `gaddam2025intelligent`
- **Title:** Intelligent Automation for Continuous Deployment and Autonomous Monitoring in Cloud-Native Environments  
- **Author:** Nikhil Reddy Gaddam (State of Ohio, Dept. of Medicaid)  
- **Venue:** 2025 International Conference on Intelligent Computing, Information and Control Systems (ICOIICS-2025), IEEE  
- **ISBN:** 979-8-3315-9897-6  
- **Year:** 2025  
- **Relevance:** HIGH — IEEE conference paper on ML-driven autonomous monitoring integrated into CI/CD, directly complementing the AAIM monitoring layer  
- **Citation added:** Chapter 2, §Real-Time Monitoring and Dashboards, new paragraph after the Fodor & Sonkoly paragraph

---

## Phase 3 — Citation Gap Fixed

### 3.1 `wilson1927probable` — Citation Added in Chapter 5

- **Issue:** `wilson1927probable` was in `References.bib` but never cited in any chapter  
- **Root cause:** Wilson score CIs are used extensively in Chapter 5 (§5.2.4, SLA analysis, remediation analysis) but only `agresti2012categorical` was cited for statistical methods  
- **Fix:** Added `\cite{wilson1927probable}` at the first definition of Wilson score CIs (Chapter 5, §5.2.4, "Wilson score CIs are used for proportions")  
- **Location:** Ch5, line 206 (§Confidence Intervals)

---

## Phase 4 — Bibliography Quality Improvements (Existing Entries)

The following existing entries had incomplete or incorrect venue information and were corrected:

| Cite Key | Problem | Fix Applied |
|---|---|---|
| `aiops2025devops` | Entry type @article; vague journal name | Changed to @inproceedings; venue = "2024 3rd International Conference on Sentiment Analysis and Deep Learning (ICSADL)" |
| `mlops2025aiops` | Entry type @article; vague journal name | Changed to @inproceedings; venue = "2025 3rd World Conference on Communication & Computing (WCONF)" |
| `hybrid2025aiops` | Entry type @article; vague journal name | Changed to @inproceedings; venue = "2025 IEEE 6th Global Conference for Advancement in Technology (GCAT)" |
| `contextaware2025clustering` | Missing pages | Added pages = {153--175}, month = {January} |
| `loglabeler2025` | Missing pages, publisher | Added pages = {3973--3985}, month = {November/December}, publisher = {IEEE} |
| `cabello2025aisystemsslr` | Missing volume and pages | Added volume = {28}, pages = {200608}, doi = {10.1016/j.iswa.2025.200608} |
| `cabello2026logbert` | Missing volume and pages | Added volume = {8}, pages = {200475}, doi = {10.1016/j.sasc.2026.200475} |

---

## Phase 5 — Papers Screened and Excluded (Quality Assessment)

The following 8 papers were in the folder but screened out due to quality concerns:

| File | Issue |
|---|---|
| `20.pdf` | Authors "James Anderson, Michael Thompson, Christopher Williams, Daniel Rodriguez" — generic names, no venue; likely AI-generated |
| `24.pdf` | Authors "Emma J. Carter, Michael T. Reynolds, Sophia L. Brooks" — generic names, no venue |
| `8.pdf` | Authors "Henry Harriet, Jerry Cole" — suspicious author names, no venue |
| `AAA1.pdf` | Single author, no venue, no DOI, no publisher |
| `AutomatedIncidentCorrelation...pdf` | Authors "Anita Nelson, John Nicole, Marisa Ellis" — no venue, no journal, no DOI |
| `AutomatedIncidentResponse...pdf` | Single author "Emily rose Sophie" — no venue, suspicious name |
| `EnhancingCloud-NativeSecuritywith...pdf` | No authors listed, no venue, no DOI |
| `ObservabilityinSpringBoot...pdf` | "Aluko Peter, Williams Dave, Grace Patrick" — suspicious names, no venue |

**Recommendation:** These files should **not** be cited in an academic thesis. Papers without verifiable venues, proper author attribution, and DOIs fail the basic credibility test required for academic citation.

---

## Final Summary

| Metric | Before | After |
|---|---|---|
| Total BibTeX entries | 33 | **35** (+2 new) |
| Papers cited in thesis | 32 | **34** (+2, including previously-existing `wilson1927probable`) |
| BibTeX entries with correct type (article vs inproceedings) | 30 | **33** (+3 corrected) |
| BibTeX entries with complete volume/pages | 28 | **32** (+4 completed) |
| Uncited bib entries | 1 (`wilson1927probable`) | **0** |

### Complete Final Citation List (34 active citations)
`agresti2012categorical`, `aiops2024anomaly`, `aiops2025devops`, `bestpractices2025aiops`, `breunig2000lof`, `cabello2025aisystemsslr`, `cabello2026logbert`, `chandwani2026aiops_azure` *(NEW)*, `chatterjee2025opsintel`, `contextaware2025anomaly`, `contextaware2025clustering`, `dang2019aiops`, `dietterich2000ensemble`, `energyefficient2025aiops`, `ester1996density`, `faseeha2025observability`, `fawcett2006roc`, `fodor2025adaptive`, `gaddam2025intelligent` *(NEW)*, `gibadullin2021incident`, `hybrid2025aiops`, `hyperautomated2025aiops`, `johnphill2026cross`, `kleinrock1975queueing`, `liu2008isolation`, `loglabeler2025`, `ml2024vulnerability`, `mlops2025aiops`, `nawaz2018sla`, `pressman2014software`, `sakurada2014anomaly`, `sla2024multiagent`, `sommerville2016software`, `wilson1927probable` *(NOW CITED)*, `zhang2024aiops_industrial`

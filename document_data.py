"""
Hardcoded 3-page Telecom ITSM (IT Service Management) reference document.
Covers Incident Management, Change & Release Management, and Problem/CMDB Governance
for a Tier-1 Telecom Operator ("NexaTel Communications").
"""

DOCUMENT_TITLE = "NexaTel Communications — Telecom ITSM Standard Operating Procedures (SOP-ITSM-2026)"

TELECOM_ITSM_PAGES = [
    {
        "page": 1,
        "title": "Page 1: Incident Management, Severity Classification & SLA Matrix",
        "content": """# NexaTel Communications — Telecom ITSM SOP (v4.2)
## Page 1: Incident Management, Severity Classification & SLA Matrix

### 1.1 Scope and Governance
This Standard Operating Procedure (SOP-ITSM-2026) governs IT Service Management (ITSM) operations across NexaTel Communications' core telecom infrastructure, including 5G Standalone (SA) Core, IMS/VoLTE voice platforms, OSS/BSS billing stacks, and Enterprise MPLS/SD-WAN managed services. All tickets must be logged in the unified ITSM portal (ServiceNow Telecom Edition) within 10 minutes of fault detection by the Network Operations Center (NOC) or automated AIOps correlation engine.

### 1.2 Incident Severity Classification & SLA Targets
Incidents are classified into four priority levels based on subscriber impact, service degradation, and regulatory exposure (TRAI/FCC emergency-call compliance):

- **P1 (Critical — Major Incident):**
  - *Trigger Criteria:* Complete outage of 5G/4G Core network elements (AMF, SMF, UPF), loss of E911/112 emergency routing, outage affecting > 50,000 subscribers, or complete failure of Real-Time Charging System (OCS) causing revenue leakage.
  - *Response / Acknowledge SLA:* 5 minutes (24x7 automated paging via PagerDuty).
  - *Target Resolution (MTTR):* 2 hours (120 minutes).
  - *Status Update Cadence:* Every 15 minutes to Executive Bridge and Regulatory Liaison.

- **P2 (High):**
  - *Trigger Criteria:* Regional RAN degradation (eNodeB/gNodeB cluster outage affecting 5,000–50,000 subscribers), partial BSS CRM/Order Management slowdown (> 40% latency spike), or single-site MPLS PE router failover without redundancy.
  - *Response / Acknowledge SLA:* 15 minutes.
  - *Target Resolution (MTTR):* 4 hours.
  - *Status Update Cadence:* Every 30 minutes to Service Desk Manager.

- **P3 (Medium):**
  - *Trigger Criteria:* Non-redundant enterprise circuit flapping, localized provisioning delay for < 500 subscribers, or non-critical OSS reporting dashboard failure.
  - *Response / Acknowledge SLA:* 1 hour (business hours) / 2 hours (off-hours).
  - *Target Resolution (MTTR):* 12 hours.
  - *Status Update Cadence:* Every 4 hours.

- **P4 (Low):**
  - *Trigger Criteria:* Cosmetic UI defects in the partner portal, single-user VPN client issue, or informational SNMP trap cleanup.
  - *Response / Acknowledge SLA:* 4 business hours.
  - *Target Resolution (MTTR):* 5 business days.
  - *Status Update Cadence:* Daily until closed.

### 1.3 Automated Alarm-to-Incident Correlation
OSS fault management (IBM Netcool / Nokia NetAct) integrates with the ITSM event bus via REST webhooks. Transient alarms that self-clear within 180 seconds are suppressed by the AIOps noise-reduction filter and logged only as Informational Events. If an alarm persists beyond 180 seconds, an incident ticket is auto-created and enriched with the affected Configuration Item (CI) ID from the CMDB.
"""
    },
    {
        "page": 2,
        "title": "Page 2: Major Incident Escalation, Change Management & CAB Rules",
        "content": """# NexaTel Communications — Telecom ITSM SOP (v4.2)
## Page 2: Major Incident Escalation, Change Management & CAB Rules

### 2.1 Functional & Hierarchical Escalation Matrix
When a P1 or P2 incident breaches 50% of its target MTTR without an identified root cause or active workaround, mandatory escalation is triggered:

1. **Level 1 (Tier-1 NOC / Service Desk):** Initial triage, alarm verification, basic BGP/interface health checks, and customer communication. Max hold time: 15 minutes for P1, 30 minutes for P2.
2. **Level 2 (Tier-2 Core/RAN/BSS Engineers):** Deep packet inspection, Kubernetes CNF pod diagnostics, diameter/SIP trace analysis, and vendor log collection. Escalation target if unresolved at 30 minutes (P1) or 90 minutes (P2).
3. **Level 3 (Principal Architects & OEM Vendor TAC):** Engaged for software bugs, core routing loops, or hardware RMA. Requires Major Incident Manager (MIM) approval to open Sev-1 OEM TAC cases (Ericsson, Cisco, or Huawei).
4. **Executive Escalation:** For P1 incidents exceeding 60 minutes, the VP of Network Operations and Chief Information Officer (CIO) are notified. Regulatory notification must be filed within 120 minutes if > 100,000 subscribers lose voice or emergency services.

### 2.2 Telecom Change Management & Maintenance Windows
All production modifications to network elements, firewall policies, or BSS databases require an approved Change Request (RFC):

- **Standard Changes (Pre-approved):** Low-risk, repeatable tasks such as adding a pre-vetted BGP peer prefix, SIM batch activation, or SSL certificate renewal on staging gateways. No CAB review required; automated CI/CD validation applies.
- **Normal Changes:** Require peer review and approval by the **Telecom Change Advisory Board (CAB)**, which convenes every **Tuesday and Thursday at 10:00 UTC**. RFCs must be submitted at least **72 hours** prior to the CAB meeting with a documented Backout/Rollback Plan and a Blast-Radius Assessment.
- **Emergency Changes (e-RFC):** Permitted only to resolve an active P1/P2 incident or mitigate a critical zero-day CVE (CVSS >= 9.0). Can be verbally approved by the Emergency CAB (eCAB) Chair (Duty Director + MIM) and must be retroactively documented within 24 hours.

### 2.3 Freeze Periods & Approved Maintenance Windows
- **Standard Maintenance Window:** Daily between **00:00 and 04:00 local time** (low-traffic window, < 8% peak Erlang load).
- **Network Change Freeze:** Enforced during major national holidays, New Year's Eve (Dec 30 – Jan 2), and major spectrum/billing migration weekends. Only e-RFCs signed off by the CTO are allowed during a freeze.
"""
    },
    {
        "page": 3,
        "title": "Page 3: Problem Management, Known Errors (KEDB) & CMDB Governance",
        "content": """# NexaTel Communications — Telecom ITSM SOP (v4.2)
## Page 3: Problem Management, Known Errors (KEDB) & CMDB Governance

### 3.1 Problem Management & Root Cause Analysis (RCA)
Problem Management aims to eliminate recurring incidents and minimize the impact of unavoidable network faults:

- **Reactive Problem Trigger:** Automatically initiated for:
  1. Every **P1 incident** (mandatory RCA).
  2. Any **P2 incident** occurring **3 or more times within a 14-day rolling window** on the same CI or service family.
- **RCA Delivery Timeline:**
  - *Preliminary Incident Report (PIR):* Due within **24 hours** of P1 service restoration.
  - *Final Root Cause Analysis (5-Whys & Fishbone):* Due within **5 business days** (for P1) or **10 business days** (for recurring P2).
- **Proactive Problem Management:** Monthly trend analysis of AIOps suppressed alarms, optical fiber attenuation drifts (> 0.5 dB/month), and BSS API timeout spikes to schedule preventive maintenance before subscriber impact occurs.

### 3.2 Known Error Database (KEDB)
When a root cause is identified but a permanent vendor patch or architectural fix is pending, a **Known Error** record is published in the KEDB with a verified workaround.
- *Example KEDB-2026-014:* 5G UPF memory leak under > 85% GTP-U tunnel utilization; workaround is scheduled rolling pod restart during the 02:00 UTC maintenance window until vendor patch R24.3.1 is applied.
- Tier-1 NOC engineers must check the KEDB before escalating any P2/P3 incident.

### 3.3 CMDB & Service Mapping Governance
The Configuration Management Database (CMDB) is the single source of truth for all physical and virtual telecom assets:
- **Mandatory CI Attributes:** CI ID, Service Tier (Platinum/Gold/Silver), Owner Group, Redundancy Mode (Active-Active / Active-Standby), Physical Site/POP Code, and Upstream/Downstream Dependencies.
- **Discovery & Reconciliation:** Automated discovery runs every **6 hours** across Kubernetes CNF clusters, SDN controllers, and IP/MPLS core routers. Any **orphan CI** (an active network device not linked to a business service) or **drift > 2%** between live OSS topology and CMDB triggers a P3 compliance task assigned to the Asset & Configuration Manager.
- **SLA Credit & Penalty Tracking:** Service Level Management (SLM) calculates monthly Enterprise SLA availability (`99.999%` for Platinum MPLS, `99.95%` for Gold SD-WAN). Breaches caused by unapproved changes double the standard SLA service credit penalty.
"""
    }
]


def get_full_document_text() -> str:
    """Return the complete 3-page document concatenated."""
    return "\n\n---\n\n".join(page["content"].strip() for page in TELECOM_ITSM_PAGES)

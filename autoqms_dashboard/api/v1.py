"""Whitelisted REST API endpoints for the standalone AUTOQMS Dashboard.

These endpoints power the Desk Executive Dashboard and also serve as the
integration contract for the separate Node.js 24.19 / Express AUTOQMS backend.
"""

import json
from collections import Counter

import frappe
from frappe import _
from frappe.utils import add_days, now_datetime, today

from autoqms_dashboard import __version__ as APP_VERSION


def _coerce_payload(payload) -> dict:
	"""Accept either a JSON string or a dict and return a normalized dict."""
	if isinstance(payload, str):
		return json.loads(payload)
	if isinstance(payload, dict):
		return dict(payload)
	frappe.throw(_("Payload must be a JSON object."))


def _upsert_qms_record(doctype: str, code_field: str, values: dict) -> dict:
	"""Create or update a QMS document idempotently using external_id or code_field."""
	external_id = values.get("external_id")
	code_val = values.get(code_field)

	existing_name = None
	if external_id:
		existing_name = frappe.db.get_value(doctype, {"external_id": external_id}, "name")
	if not existing_name and code_val:
		existing_name = frappe.db.get_value(doctype, {code_field: code_val}, "name")

	if existing_name:
		doc = frappe.get_doc(doctype, existing_name)
		doc.update(values)
		doc.save()
		action = "updated"
	else:
		doc = frappe.get_doc({"doctype": doctype, **values})
		doc.insert()
		action = "created"

	return {"action": action, "doctype": doctype, "name": doc.name}


def _touch_sync_status(status_text: str):
	"""Record last API sync timestamp when external records are ingested."""
	if frappe.db.exists("DocType", "QMS Sync Settings"):
		frappe.db.set_single_value("QMS Sync Settings", "last_synced_at", now_datetime())
		frappe.db.set_single_value("QMS Sync Settings", "last_sync_status", status_text)


@frappe.whitelist()
def health_check() -> dict:
	"""Return app and pinned Frappe runtime metadata for connectivity verification."""
	return {
		"status": "ok",
		"app": "autoqms_dashboard",
		"app_version": APP_VERSION,
		"frappe_version": getattr(frappe, "__version__", "unknown"),
		"site": getattr(frappe.local, "site", None),
		"timestamp": str(now_datetime()),
	}


@frappe.whitelist()
def get_dashboard_summary(department: str | None = None, days: int = 90) -> dict:
	"""Return aggregated KPIs, chart datasets, and recent records for the Executive Dashboard."""
	days = max(1, int(days or 90))
	cutoff_date = add_days(today(), -days)

	insp_filters = {"inspection_date": [">=", cutoff_date]}
	ncr_filters = {"reported_date": [">=", cutoff_date]}
	audit_filters = {"scheduled_date": [">=", cutoff_date]}

	if department and department != "All":
		insp_filters["department"] = department
		ncr_filters["department"] = department
		audit_filters["department"] = department

	inspections = frappe.get_all(
		"QMS Inspection",
		filters=insp_filters,
		fields=[
			"name",
			"inspection_code",
			"title",
			"inspection_type",
			"status",
			"department",
			"product_or_line",
			"inspection_date",
			"sample_size",
			"defect_count",
			"defect_rate",
		],
		order_by="inspection_date desc",
		limit=200,
	)

	ncrs = frappe.get_all(
		"QMS Non Conformance",
		filters=ncr_filters,
		fields=[
			"name",
			"ncr_code",
			"title",
			"severity",
			"category",
			"status",
			"department",
			"assigned_to_name",
			"reported_date",
			"due_date",
		],
		order_by="reported_date desc",
		limit=200,
	)

	audits = frappe.get_all(
		"QMS Audit",
		filters=audit_filters,
		fields=[
			"name",
			"audit_code",
			"audit_title",
			"audit_standard",
			"status",
			"department",
			"scheduled_date",
			"compliance_score",
			"findings_count",
		],
		order_by="scheduled_date desc",
		limit=100,
	)

	total_inspections = len(inspections)
	passed_inspections = sum(1 for row in inspections if row.status == "Passed")
	completed_inspections = sum(1 for row in inspections if row.status in ("Passed", "Failed"))
	pass_rate = round((passed_inspections / completed_inspections) * 100.0, 1) if completed_inspections else 0.0

	total_samples = sum(int(row.sample_size or 0) for row in inspections)
	total_defects = sum(int(row.defect_count or 0) for row in inspections)
	avg_defect_rate = round((total_defects / total_samples) * 100.0, 2) if total_samples else 0.0

	open_ncrs = sum(1 for row in ncrs if row.status in ("Open", "In Progress", "Verification", "Overdue"))
	overdue_ncrs = sum(1 for row in ncrs if row.status == "Overdue")
	critical_open_ncrs = sum(
		1 for row in ncrs if row.severity == "Critical" and row.status != "Closed"
	)

	completed_audits = [row for row in audits if row.status == "Completed"]
	avg_compliance = (
		round(sum(float(row.compliance_score or 0) for row in completed_audits) / len(completed_audits), 1)
		if completed_audits
		else 0.0
	)

	insp_status_counts = Counter(row.status for row in inspections)
	ncr_severity_counts = Counter(row.severity for row in ncrs)
	dept_set = sorted(
		{
			*(row.department for row in inspections if row.department),
			*(row.department for row in ncrs if row.department),
			*(row.department for row in audits if row.department),
		}
	)

	return {
		"kpis": {
			"total_inspections": total_inspections,
			"pass_rate": pass_rate,
			"avg_defect_rate": avg_defect_rate,
			"open_ncrs": open_ncrs,
			"overdue_ncrs": overdue_ncrs,
			"critical_open_ncrs": critical_open_ncrs,
			"completed_audits": len(completed_audits),
			"avg_audit_compliance": avg_compliance,
		},
		"charts": {
			"inspection_status": {
				"labels": ["Passed", "Failed", "Pending", "Hold"],
				"values": [insp_status_counts.get(k, 0) for k in ("Passed", "Failed", "Pending", "Hold")],
			},
			"ncr_severity": {
				"labels": ["Critical", "Major", "Minor"],
				"values": [ncr_severity_counts.get(k, 0) for k in ("Critical", "Major", "Minor")],
			},
		},
		"recent_inspections": inspections[:8],
		"open_ncr_list": [row for row in ncrs if row.status != "Closed"][:8],
		"recent_audits": audits[:5],
		"departments": dept_set,
	}


@frappe.whitelist()
def ingest_inspection(payload) -> dict:
	"""Upsert a QMS Inspection record pushed from the Express AUTOQMS service."""
	data = _coerce_payload(payload)
	allowed = {
		"inspection_code",
		"title",
		"inspection_type",
		"status",
		"department",
		"product_or_line",
		"batch_number",
		"inspector_name",
		"inspection_date",
		"sample_size",
		"defect_count",
		"external_id",
		"notes",
	}
	filtered = {k: v for k, v in data.items() if k in allowed}
	result = _upsert_qms_record("QMS Inspection", "inspection_code", filtered)
	_touch_sync_status(f"Synced {result['doctype']} ({result['name']})")
	return result


@frappe.whitelist()
def ingest_non_conformance(payload) -> dict:
	"""Upsert a QMS Non Conformance (NCR/CAPA) pushed from the Express AUTOQMS service."""
	data = _coerce_payload(payload)
	allowed = {
		"ncr_code",
		"title",
		"severity",
		"category",
		"status",
		"department",
		"assigned_to_name",
		"reported_date",
		"due_date",
		"closed_date",
		"root_cause",
		"capa_action",
		"linked_inspection",
		"external_id",
	}
	filtered = {k: v for k, v in data.items() if k in allowed}
	result = _upsert_qms_record("QMS Non Conformance", "ncr_code", filtered)
	_touch_sync_status(f"Synced {result['doctype']} ({result['name']})")
	return result


@frappe.whitelist()
def ingest_audit(payload) -> dict:
	"""Upsert a QMS Audit record pushed from the Express AUTOQMS service."""
	data = _coerce_payload(payload)
	allowed = {
		"audit_code",
		"audit_title",
		"audit_standard",
		"status",
		"department",
		"lead_auditor",
		"scheduled_date",
		"completed_date",
		"compliance_score",
		"findings_count",
		"external_id",
		"summary",
	}
	filtered = {k: v for k, v in data.items() if k in allowed}
	result = _upsert_qms_record("QMS Audit", "audit_code", filtered)
	_touch_sync_status(f"Synced {result['doctype']} ({result['name']})")
	return result


@frappe.whitelist()
def seed_demo_data() -> dict:
	"""Populate realistic local demo records so the standalone dashboard works out-of-the-box."""
	inspections = [
		{
			"inspection_code": "INSP-2026-001",
			"title": "CNC Housing Dimensional Check",
			"inspection_type": "In-Process",
			"status": "Passed",
			"department": "Machining",
			"product_or_line": "Line A - Servo Housing",
			"batch_number": "LOT-A412",
			"inspector_name": "A. Patel",
			"inspection_date": add_days(today(), -24),
			"sample_size": 120,
			"defect_count": 1,
		},
		{
			"inspection_code": "INSP-2026-002",
			"title": "Incoming Aluminum Extrusion Lot",
			"inspection_type": "Incoming",
			"status": "Passed",
			"department": "Receiving QA",
			"product_or_line": "6061-T6 Bar Stock",
			"batch_number": "SUP-8891",
			"inspector_name": "R. Chen",
			"inspection_date": add_days(today(), -18),
			"sample_size": 80,
			"defect_count": 0,
		},
		{
			"inspection_code": "INSP-2026-003",
			"title": "PCB Solder Joint AOI Scan",
			"inspection_type": "In-Process",
			"status": "Failed",
			"department": "Electronics",
			"product_or_line": "SMT Line 2",
			"batch_number": "PCB-2204",
			"inspector_name": "M. Silva",
			"inspection_date": add_days(today(), -12),
			"sample_size": 200,
			"defect_count": 14,
			"notes": "Solder bridging detected on U12 QFN pads.",
		},
		{
			"inspection_code": "INSP-2026-004",
			"title": "Final Torque & Seal Pressure Test",
			"inspection_type": "Final",
			"status": "Passed",
			"department": "Assembly",
			"product_or_line": "Valve Assembly V4",
			"batch_number": "LOT-V908",
			"inspector_name": "A. Patel",
			"inspection_date": add_days(today(), -7),
			"sample_size": 150,
			"defect_count": 2,
		},
		{
			"inspection_code": "INSP-2026-005",
			"title": "Coordinate Measuring Machine Calibration",
			"inspection_type": "Calibration",
			"status": "Hold",
			"department": "Metrology",
			"product_or_line": "CMM-03",
			"batch_number": "CAL-Q4",
			"inspector_name": "S. Nair",
			"inspection_date": add_days(today(), -3),
			"sample_size": 25,
			"defect_count": 2,
			"notes": "Awaiting reference sphere recertification.",
		},
		{
			"inspection_code": "INSP-2026-006",
			"title": "Final Packaging & Barcode Verification",
			"inspection_type": "Final",
			"status": "Pending",
			"department": "Packaging",
			"product_or_line": "Pack Line 1",
			"batch_number": "LOT-P119",
			"inspector_name": "R. Chen",
			"inspection_date": today(),
			"sample_size": 60,
			"defect_count": 0,
		},
	]

	for row in inspections:
		_upsert_qms_record("QMS Inspection", "inspection_code", row)

	ncrs = [
		{
			"ncr_code": "NCR-2026-001",
			"title": "SMT Reflow Profile Drift Causing QFN Bridging",
			"severity": "Critical",
			"category": "Process Deviation",
			"status": "In Progress",
			"department": "Electronics",
			"assigned_to_name": "M. Silva",
			"reported_date": add_days(today(), -11),
			"due_date": add_days(today(), 5),
			"root_cause": "Zone 4 thermocouple drift (+9C above spec).",
			"capa_action": "Replace thermocouple and lock SPC alert threshold at +/-3C.",
			"linked_inspection": "INSP-2026-003",
		},
		{
			"ncr_code": "NCR-2026-002",
			"title": "Overdue CMM Probe Calibration Certificate",
			"severity": "Major",
			"category": "Equipment",
			"status": "Overdue",
			"department": "Metrology",
			"assigned_to_name": "S. Nair",
			"reported_date": add_days(today(), -20),
			"due_date": add_days(today(), -2),
			"root_cause": "External lab turnaround exceeded SLA.",
			"capa_action": "Onboard backup ISO 17025 calibration vendor.",
			"linked_inspection": "INSP-2026-005",
		},
		{
			"ncr_code": "NCR-2026-003",
			"title": "Missing Material Cert on Fastener Lot",
			"severity": "Minor",
			"category": "Supplier",
			"status": "Open",
			"department": "Receiving QA",
			"assigned_to_name": "R. Chen",
			"reported_date": add_days(today(), -4),
			"due_date": add_days(today(), 10),
			"root_cause": "Supplier shipped prior to uploading CoC PDF.",
			"capa_action": "Enforce ASN gate blocking receiving without CoC attachment.",
		},
		{
			"ncr_code": "NCR-2026-004",
			"title": "Torque Wrench Slippage on Station 4",
			"severity": "Major",
			"category": "Equipment",
			"status": "Closed",
			"department": "Assembly",
			"assigned_to_name": "A. Patel",
			"reported_date": add_days(today(), -25),
			"due_date": add_days(today(), -10),
			"closed_date": add_days(today(), -12),
			"root_cause": "Worn ratchet pawl.",
			"capa_action": "Replaced torque wrench and added 30-day preventive check.",
		},
	]

	for row in ncrs:
		_upsert_qms_record("QMS Non Conformance", "ncr_code", row)

	audits = [
		{
			"audit_code": "AUD-2026-001",
			"audit_title": "Q4 ISO 9001 Internal Quality Audit",
			"audit_standard": "ISO 9001:2015",
			"status": "Completed",
			"department": "Assembly",
			"lead_auditor": "L. Gomez",
			"scheduled_date": add_days(today(), -22),
			"completed_date": add_days(today(), -21),
			"compliance_score": 94.5,
			"findings_count": 2,
			"summary": "Strong traceability on torque logs; minor work-instruction revision needed.",
		},
		{
			"audit_code": "AUD-2026-002",
			"audit_title": "SMT Process Control & ESD Audit",
			"audit_standard": "Internal SOP",
			"status": "Completed",
			"department": "Electronics",
			"lead_auditor": "S. Nair",
			"scheduled_date": add_days(today(), -9),
			"completed_date": add_days(today(), -8),
			"compliance_score": 88.0,
			"findings_count": 4,
			"summary": "Reflow oven thermal profiling intervals require tighter enforcement.",
		},
		{
			"audit_code": "AUD-2026-003",
			"audit_title": "Tier-1 Extrusion Supplier Surveillance",
			"audit_standard": "Supplier Audit",
			"status": "Scheduled",
			"department": "Receiving QA",
			"lead_auditor": "L. Gomez",
			"scheduled_date": add_days(today(), 14),
			"compliance_score": 0,
			"findings_count": 0,
		},
	]

	for row in audits:
		_upsert_qms_record("QMS Audit", "audit_code", row)

	return {
		"status": "seeded",
		"inspections": len(inspections),
		"non_conformances": len(ncrs),
		"audits": len(audits),
	}


@frappe.whitelist()
def clear_demo_data() -> dict:
	"""Remove seeded demo records (useful before connecting live Express data)."""
	for doctype in ("QMS Non Conformance", "QMS Inspection", "QMS Audit"):
		for name in frappe.get_all(doctype, pluck="name"):
			frappe.delete_doc(doctype, name, force=1)
	return {"status": "cleared"}

"""Integration tests for AUTOQMS Dashboard API v1."""

import frappe
from frappe.tests import IntegrationTestCase

from autoqms_dashboard.api.v1 import (
	get_dashboard_summary,
	health_check,
	ingest_inspection,
	ingest_non_conformance,
	seed_demo_data,
)


class TestAutoQMSApiV1(IntegrationTestCase):
	"""Tests for dashboard KPI aggregation and Express ingestion endpoints."""

	def test_health_check(self):
		res = health_check()
		self.assertEqual(res["status"], "ok")
		self.assertEqual(res["app"], "autoqms_dashboard")

	def test_seed_and_summary(self):
		seed_res = seed_demo_data()
		self.assertGreaterEqual(seed_res["inspections"], 1)

		summary = get_dashboard_summary(department="All", days=90)
		self.assertIn("kpis", summary)
		self.assertGreaterEqual(summary["kpis"]["total_inspections"], 1)
		self.assertEqual(len(summary["charts"]["inspection_status"]["labels"]), 4)

	def test_idempotent_ingest_inspection(self):
		payload = {
			"inspection_code": "INSP-EXT-100",
			"title": "Express Pushed Check",
			"inspection_type": "Final",
			"status": "Passed",
			"department": "Assembly",
			"inspection_date": "2026-12-01",
			"sample_size": 50,
			"defect_count": 1,
			"external_id": "express-insp-100",
		}
		first = ingest_inspection(payload)
		self.assertEqual(first["action"], "created")

		payload["status"] = "Failed"
		payload["defect_count"] = 5
		second = ingest_inspection(payload)
		self.assertEqual(second["action"], "updated")
		self.assertEqual(frappe.db.get_value("QMS Inspection", second["name"], "status"), "Failed")

	def test_ingest_ncr(self):
		res = ingest_non_conformance(
			{
				"ncr_code": "NCR-EXT-100",
				"title": "Express Pushed NCR",
				"severity": "Major",
				"category": "Material Defect",
				"status": "Open",
				"department": "Assembly",
				"reported_date": "2026-12-01",
				"due_date": "2026-12-15",
				"external_id": "express-ncr-100",
			}
		)
		self.assertEqual(res["action"], "created")

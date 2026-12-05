"""Tests for QMS Inspection DocType."""

import frappe
from frappe.tests import IntegrationTestCase

from autoqms_dashboard.autoqms.doctype.qms_inspection.qms_inspection import calculate_defect_rate


class TestQMSInspection(IntegrationTestCase):
	"""Integration tests for QMS Inspection validation and rate calculation."""

	def test_defect_rate_calculation(self):
		self.assertEqual(calculate_defect_rate(200, 4), 2.0)
		self.assertEqual(calculate_defect_rate(0, 0), 0.0)

	def test_invalid_defect_count_throws(self):
		doc = frappe.get_doc(
			{
				"doctype": "QMS Inspection",
				"inspection_code": "INSP-TEST-001",
				"title": "Test Inspection",
				"inspection_type": "Final",
				"status": "Failed",
				"department": "Assembly",
				"inspection_date": "2026-12-01",
				"sample_size": 10,
				"defect_count": 15,
			}
		)
		self.assertRaises(frappe.ValidationError, doc.insert)

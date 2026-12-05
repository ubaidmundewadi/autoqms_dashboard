"""Tests for QMS Audit DocType."""

import frappe
from frappe.tests import IntegrationTestCase


class TestQMSAudit(IntegrationTestCase):
	"""Integration tests for QMS Audit validation."""

	def test_invalid_compliance_score_throws(self):
		doc = frappe.get_doc(
			{
				"doctype": "QMS Audit",
				"audit_code": "AUD-TEST-001",
				"audit_title": "Invalid Score Audit",
				"audit_standard": "ISO 9001:2015",
				"status": "Completed",
				"department": "QA",
				"scheduled_date": "2026-12-01",
				"compliance_score": 110,
			}
		)
		self.assertRaises(frappe.ValidationError, doc.insert)

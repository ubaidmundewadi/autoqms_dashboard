"""Tests for QMS Non Conformance DocType."""

import frappe
from frappe.tests import IntegrationTestCase


class TestQMSNonConformance(IntegrationTestCase):
	"""Integration tests for NCR date validation and status transitions."""

	def test_closed_sets_closed_date(self):
		doc = frappe.get_doc(
			{
				"doctype": "QMS Non Conformance",
				"ncr_code": "NCR-TEST-001",
				"title": "Test Closed NCR",
				"severity": "Minor",
				"category": "Documentation",
				"status": "Closed",
				"department": "QA",
				"reported_date": "2026-12-01",
				"due_date": "2026-12-10",
			}
		).insert()
		self.assertTrue(bool(doc.closed_date))

	def test_due_date_before_reported_throws(self):
		doc = frappe.get_doc(
			{
				"doctype": "QMS Non Conformance",
				"ncr_code": "NCR-TEST-002",
				"title": "Invalid Due Date NCR",
				"severity": "Major",
				"category": "Equipment",
				"status": "Open",
				"department": "Maintenance",
				"reported_date": "2026-12-10",
				"due_date": "2026-12-01",
			}
		)
		self.assertRaises(frappe.ValidationError, doc.insert)

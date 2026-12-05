"""Controller for QMS Audit documents."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import today


class QMSAudit(Document):
	"""Validates compliance score bounds and findings count."""

	def validate(self):
		score = float(self.compliance_score or 0)
		if score < 0 or score > 100:
			frappe.throw(_("Compliance Score must be between 0 and 100."))

		if int(self.findings_count or 0) < 0:
			frappe.throw(_("Findings Count cannot be negative."))

		if self.status == "Completed" and not self.completed_date:
			self.completed_date = today()

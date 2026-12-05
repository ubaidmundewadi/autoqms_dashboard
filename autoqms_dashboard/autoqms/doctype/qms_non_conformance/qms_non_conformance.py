"""Controller and scheduled overdue check for QMS Non Conformance."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, today


class QMSNonConformance(Document):
	"""Validates CAPA dates and keeps Closed/Overdue states consistent."""

	def validate(self):
		self._validate_dates()
		self._sync_status_dates()

	def _validate_dates(self):
		if self.reported_date and self.due_date and getdate(self.due_date) < getdate(self.reported_date):
			frappe.throw(_("CAPA Due Date cannot be earlier than Reported Date."))

	def _sync_status_dates(self):
		if self.status == "Closed":
			if not self.closed_date:
				self.closed_date = today()
			return

		if self.due_date and getdate(self.due_date) < getdate(today()) and self.status in ("Open", "In Progress"):
			self.status = "Overdue"


def mark_overdue_ncrs():
	"""Daily scheduler job: mark open NCRs whose due_date has passed as Overdue."""
	overdue_names = frappe.get_all(
		"QMS Non Conformance",
		filters={
			"status": ["in", ["Open", "In Progress"]],
			"due_date": ["<", today()],
		},
		pluck="name",
	)
	for name in overdue_names:
		frappe.db.set_value("QMS Non Conformance", name, "status", "Overdue")

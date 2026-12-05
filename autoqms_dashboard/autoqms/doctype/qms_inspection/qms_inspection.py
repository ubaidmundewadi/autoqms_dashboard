"""Controller for QMS Inspection documents."""

import frappe
from frappe import _
from frappe.model.document import Document


def calculate_defect_rate(sample_size: int, defect_count: int) -> float:
	"""Compute percentage defect rate safely for a given sample size and defect count."""
	if sample_size <= 0:
		return 0.0
	return round((defect_count / sample_size) * 100.0, 2)


class QMSInspection(Document):
	"""Validates sample metrics and derives defect_rate before saving."""

	def validate(self):
		self._validate_counts()
		self.defect_rate = calculate_defect_rate(self.sample_size or 0, self.defect_count or 0)

	def _validate_counts(self):
		sample_size = int(self.sample_size or 0)
		defect_count = int(self.defect_count or 0)

		if sample_size < 0 or defect_count < 0:
			frappe.throw(_("Sample Size and Defect Count cannot be negative."))

		if sample_size > 0 and defect_count > sample_size:
			frappe.throw(_("Defect Count ({0}) cannot exceed Sample Size ({1}).").format(defect_count, sample_size))

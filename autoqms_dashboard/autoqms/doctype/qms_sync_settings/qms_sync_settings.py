"""Controller for QMS Sync Settings (Single DocType)."""

import frappe
from frappe import _
from frappe.model.document import Document


class QMSSyncSettings(Document):
	"""Validates Node.js/Express connection settings."""

	def validate(self):
		if self.express_api_base_url and not self.express_api_base_url.startswith(("http://", "https://")):
			frappe.throw(_("AUTOQMS Express Base URL must start with http:// or https://"))

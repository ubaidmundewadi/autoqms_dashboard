"""Installation hooks for the standalone AUTOQMS Dashboard app."""

import frappe

from autoqms_dashboard.api.v1 import seed_demo_data


def after_install():
	"""Initialize default sync settings and seed demo QMS data on fresh install."""
	_ensure_sync_settings()
	if not frappe.db.count("QMS Inspection"):
		seed_demo_data()


def _ensure_sync_settings():
	"""Ensure the QMS Sync Settings single document has sensible local defaults."""
	if not frappe.db.exists("DocType", "QMS Sync Settings"):
		return
	settings = frappe.get_single("QMS Sync Settings")
	if not settings.express_api_base_url:
		settings.express_api_base_url = "http://localhost:3000"
	if not settings.sync_interval_minutes:
		settings.sync_interval_minutes = 15
	settings.last_sync_status = "Not Connected (Standalone Mode)"
	settings.save(ignore_permissions=True)

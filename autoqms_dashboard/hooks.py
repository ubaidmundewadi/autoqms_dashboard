app_name = "autoqms_dashboard"
app_title = "AUTOQMS Dashboard"
app_publisher = "AUTOQMS Team"
app_description = "Standalone Automated Quality Management System (AUTOQMS) Dashboard built on Frappe Framework v16"
app_email = "dev@autoqms.local"
app_license = "MIT"

# Frappe v16 Apps Screen / Desktop Icon registration
add_to_apps_screen = [
	{
		"name": "autoqms_dashboard",
		"logo": "/assets/autoqms_dashboard/images/autoqms-logo.svg",
		"title": "AUTOQMS Dashboard",
		"route": "/desk/autoqms-executive-dashboard",
	}
]

# Desk asset bundles
app_include_css = "/assets/autoqms_dashboard/css/autoqms_dashboard.css"
app_include_js = "/assets/autoqms_dashboard/js/autoqms_dashboard.js"

# Seed initial demo records once after app installation
after_install = "autoqms_dashboard.install.after_install"

# Scheduled task: keep overdue NCR statuses up to date daily
scheduler_events = {
	"daily": [
		"autoqms_dashboard.autoqms.doctype.qms_non_conformance.qms_non_conformance.mark_overdue_ncrs",
	],
}

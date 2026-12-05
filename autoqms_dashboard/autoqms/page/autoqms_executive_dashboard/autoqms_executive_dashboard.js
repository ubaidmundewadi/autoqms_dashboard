frappe.pages["autoqms-executive-dashboard"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("AUTOQMS Executive Dashboard"),
		single_column: true,
	});

	new AutoQMSExecutiveDashboard(page);
};

class AutoQMSExecutiveDashboard {
	constructor(page) {
		this.page = page;
		this.wrapper = $(this.page.body);
		this.filters = {
			department: "All",
			days: 90,
		};
		this.setup_controls();
		this.render_shell();
		this.refresh();
	}

	setup_controls() {
		this.page.set_primary_action(__("Refresh"), () => this.refresh(), "refresh");

		this.page.add_inner_button(__("Load Demo Data"), () => {
			frappe.call({
				method: "autoqms_dashboard.api.v1.seed_demo_data",
				callback: () => {
					frappe.show_alert({ message: __("Demo QMS data loaded"), indicator: "green" });
					this.refresh();
				},
			});
		});

		this.page.add_menu_item(__("Open Workspace Overview"), () => {
			frappe.set_route("Workspaces", "AUTOQMS Overview");
		});

		this.page.add_menu_item(__("Express Sync Settings"), () => {
			frappe.set_route("Form", "QMS Sync Settings");
		});

		this.page.add_menu_item(__("Clear Demo Data"), () => {
			frappe.confirm(__("Delete all QMS Inspections, NCRs, and Audits?"), () => {
				frappe.call({
					method: "autoqms_dashboard.api.v1.clear_demo_data",
					callback: () => {
						frappe.show_alert({ message: __("QMS records cleared"), indicator: "orange" });
						this.refresh();
					},
				});
			});
		});

		this.department_field = this.page.add_field({
			fieldname: "department",
			label: __("Department"),
			fieldtype: "Select",
			options: ["All"],
			default: "All",
			change: () => {
				this.filters.department = this.department_field.get_value() || "All";
				this.refresh();
			},
		});

		this.range_field = this.page.add_field({
			fieldname: "days",
			label: __("Window"),
			fieldtype: "Select",
			options: [
				{ label: __("Last 30 Days"), value: 30 },
				{ label: __("Last 90 Days"), value: 90 },
				{ label: __("Last 365 Days"), value: 365 },
			],
			default: 90,
			change: () => {
				this.filters.days = cint(this.range_field.get_value() || 90);
				this.refresh();
			},
		});
	}

	render_shell() {
		this.wrapper.html(frappe.render_template("autoqms_executive_dashboard", {}));
	}

	refresh() {
		frappe.call({
			method: "autoqms_dashboard.api.v1.get_dashboard_summary",
			args: {
				department: this.filters.department,
				days: this.filters.days,
			},
			callback: (r) => {
				if (!r.message) return;
				this.sync_department_options(r.message.departments || []);
				this.render_kpis(r.message.kpis || {});
				this.render_charts(r.message.charts || {});
				this.render_ncr_table(r.message.open_ncr_list || []);
				this.render_inspection_table(r.message.recent_inspections || []);
			},
		});
	}

	sync_department_options(departments) {
		const options = ["All", ...departments];
		const current = this.filters.department || "All";
		this.department_field.df.options = options;
		this.department_field.refresh();
		if (options.includes(current)) {
			this.department_field.set_input(current);
		}
	}

	render_kpis(kpis) {
		const cards = [
			{
				label: __("Total Inspections"),
				value: kpis.total_inspections ?? 0,
				meta: __("Pass Rate: {0}%", [kpis.pass_rate ?? 0]),
			},
			{
				label: __("Defect Rate"),
				value: `${kpis.avg_defect_rate ?? 0}%`,
				meta: __("Weighted across inspected units"),
			},
			{
				label: __("Open NCRs / CAPAs"),
				value: kpis.open_ncrs ?? 0,
				meta: __("Critical: {0} | Overdue: {1}", [
					kpis.critical_open_ncrs ?? 0,
					kpis.overdue_ncrs ?? 0,
				]),
			},
			{
				label: __("Audit Compliance"),
				value: `${kpis.avg_audit_compliance ?? 0}%`,
				meta: __("Completed Audits: {0}", [kpis.completed_audits ?? 0]),
			},
		];

		const html = cards
			.map(
				(card) => `
				<div class="autoqms-kpi-card">
					<div class="autoqms-kpi-label">${frappe.utils.escape_html(card.label)}</div>
					<div class="autoqms-kpi-value">${frappe.utils.escape_html(String(card.value))}</div>
					<div class="autoqms-kpi-meta">${frappe.utils.escape_html(card.meta)}</div>
				</div>`
			)
			.join("");

		this.wrapper.find("#autoqms-kpi-grid").html(html);
	}

	render_charts(charts) {
		const insp = charts.inspection_status || { labels: [], values: [] };
		const ncr = charts.ncr_severity || { labels: [], values: [] };

		this._render_frappe_chart("#autoqms-chart-inspections", {
			data: {
				labels: insp.labels,
				datasets: [{ name: __("Inspections"), values: insp.values }],
			},
			type: "donut",
			height: 220,
			colors: ["#16a34a", "#dc2626", "#2563eb", "#ea580c"],
		});

		this._render_frappe_chart("#autoqms-chart-ncrs", {
			data: {
				labels: ncr.labels,
				datasets: [{ name: __("NCR Count"), values: ncr.values }],
			},
			type: "bar",
			height: 220,
			colors: ["#dc2626"],
		});
	}

	_render_frappe_chart(selector, config) {
		const container = this.wrapper.find(selector).get(0);
		if (!container) return;
		container.innerHTML = "";
		if (typeof frappe.Chart === "function") {
			new frappe.Chart(container, config);
		}
	}

	_pill_class(value) {
		const map = {
			Passed: "autoqms-pill-green",
			Closed: "autoqms-pill-green",
			Failed: "autoqms-pill-red",
			Overdue: "autoqms-pill-red",
			Critical: "autoqms-pill-red",
			Hold: "autoqms-pill-orange",
			Open: "autoqms-pill-orange",
			Major: "autoqms-pill-orange",
			Pending: "autoqms-pill-blue",
			"In Progress": "autoqms-pill-blue",
			Minor: "autoqms-pill-gray",
		};
		return map[value] || "autoqms-pill-gray";
	}

	render_ncr_table(rows) {
		const target = this.wrapper.find("#autoqms-table-ncrs");
		if (!rows.length) {
			target.html(`<p class="text-muted small">${__("No open non-conformances in this window.")}</p>`);
			return;
		}

		const body = rows
			.map(
				(row) => `
				<tr>
					<td>
						<span class="autoqms-row-link" data-doctype="QMS Non Conformance" data-name="${frappe.utils.escape_html(row.name)}">
							${frappe.utils.escape_html(row.ncr_code)}
						</span>
					</td>
					<td>${frappe.utils.escape_html(row.title)}</td>
					<td><span class="autoqms-pill ${this._pill_class(row.severity)}">${frappe.utils.escape_html(row.severity)}</span></td>
					<td><span class="autoqms-pill ${this._pill_class(row.status)}">${frappe.utils.escape_html(row.status)}</span></td>
					<td>${frappe.utils.escape_html(row.due_date || "-")}</td>
				</tr>`
			)
			.join("");

		target.html(`
			<table class="autoqms-table">
				<thead>
					<tr>
						<th>${__("NCR")}</th>
						<th>${__("Issue")}</th>
						<th>${__("Severity")}</th>
						<th>${__("Status")}</th>
						<th>${__("Due Date")}</th>
					</tr>
				</thead>
				<tbody>${body}</tbody>
			</table>`);

		this._bind_row_links(target);
	}

	render_inspection_table(rows) {
		const target = this.wrapper.find("#autoqms-table-inspections");
		if (!rows.length) {
			target.html(`<p class="text-muted small">${__("No inspections found in this window.")}</p>`);
			return;
		}

		const body = rows
			.map(
				(row) => `
				<tr>
					<td>
						<span class="autoqms-row-link" data-doctype="QMS Inspection" data-name="${frappe.utils.escape_html(row.name)}">
							${frappe.utils.escape_html(row.inspection_code)}
						</span>
					</td>
					<td>${frappe.utils.escape_html(row.title)}</td>
					<td>${frappe.utils.escape_html(row.department)}</td>
					<td><span class="autoqms-pill ${this._pill_class(row.status)}">${frappe.utils.escape_html(row.status)}</span></td>
					<td>${frappe.utils.escape_html(String(row.defect_rate ?? 0))}%</td>
				</tr>`
			)
			.join("");

		target.html(`
			<table class="autoqms-table">
				<thead>
					<tr>
						<th>${__("Code")}</th>
						<th>${__("Inspection")}</th>
						<th>${__("Department")}</th>
						<th>${__("Status")}</th>
						<th>${__("Defect %")}</th>
					</tr>
				</thead>
				<tbody>${body}</tbody>
			</table>`);

		this._bind_row_links(target);
	}

	_bind_row_links(container) {
		container.find(".autoqms-row-link").on("click", function () {
			const doctype = $(this).attr("data-doctype");
			const name = $(this).attr("data-name");
			frappe.set_route("Form", doctype, name);
		});
	}
}

app_name = "vendor_app"
app_title = "Vendor App"
app_publisher = "Taiwo Akinosho"
app_description = "Vendor App"
app_email = "tiwiex@gmail.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "vendor_app",
# 		"logo": "/assets/vendor_app/logo.png",
# 		"title": "Vendor App",
# 		"route": "/vendor_app",
# 		"has_permission": "vendor_app.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/vendor_app/css/vendor_app.css"
# app_include_js = "/assets/vendor_app/js/vendor_app.js"

# include js, css files in header of web template
web_include_css = "/assets/vendor_app/css/vendor_portal.css"
# web_include_js = "/assets/vendor_app/js/vendor_app.js"

# Fixtures
fixtures = [
	{
		"dt": "Custom Field",
		"filters": [
			["name", "in", [
				"Supplier Quotation-vendor_portal_docs_section",
				"Supplier Quotation-technical_bid_docs",
				"Supplier Quotation-commercial_bid_docs",
				"Request for Quotation-currency",
				"Request for Quotation-rfq_readable_exchange_rate",
				"Request for Quotation-conversion_rate",
				"Request for Quotation-plc_conversion_rate",
				"Request for Quotation-technical_evaluation_section",
				"Request for Quotation-technical_evaluation_threshold",
				"Committee-is_technical_bid_final_approval_committee",
				"Request for Quotation Item-source_requisition_items",
			]]
		],
	},
	{
		"doctype": "Property Setter",
		"filters": [
			["doc_type", "in", ["Supplier Quotation", "Request for Quotation"]],
			["field_name", "in", ["valid_till", "status"]],
			["property", "in", ["reqd", "options"]]
		]
	},
]

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "vendor_app/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
doctype_js = {
	"Request for Quotation": [
		"public/js/request_for_quotation.js",
		"public/js/rfq_opening.js",
	],
	"Supplier Quotation": "public/js/supplier_quotation.js",
	"Vendor Technical Evaluation": "public/js/vendor_technical_evaluation.js",
	"ToDo": "public/js/todo.js",
	"Material Request": "public/js/material_request.js",
}
doctype_list_js = {
	"Request for Quotation": "public/js/request_for_quotation_list.js",
	"Supplier Quotation": "public/js/supplier_quotation_list.js",
	"Committee Note": "public/js/committee_note_list.js",
	"Material Request": "public/js/material_request_list.js",
}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "vendor_app/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Website Routes
# --------------
# Note: Frappe automatically discovers pages in templates/pages/
# For custom routes, we need to create Web Page documents or use route handlers
# The pages will be accessible at /vendor-portal, /rfqs, etc. based on filenames

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "vendor_app.utils.jinja_methods",
# 	"filters": "vendor_app.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "vendor_app.install.before_install"
# after_install = "vendor_app.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "vendor_app.uninstall.before_uninstall"
# after_uninstall = "vendor_app.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "vendor_app.utils.before_app_install"
# after_app_install = "vendor_app.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "vendor_app.utils.before_app_uninstall"
# after_app_uninstall = "vendor_app.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "vendor_app.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

permission_query_conditions = {
	"Supplier Quotation": "vendor_app.vendor_app.doctype.supplier_quotation.supplier_quotation.get_permission_query_conditions",
	"Material Request": "vendor_app.utils.requisition_access.get_permission_query_conditions",
}
has_permission = {
	"Supplier Quotation": "vendor_app.vendor_app.doctype.supplier_quotation.supplier_quotation.has_permission",
	"Material Request": "vendor_app.utils.requisition_access.has_permission",
}

# DocType Class
# ---------------
# Override standard doctype classes

# override_doctype_class = {
# 	"ToDo": "custom_app.overrides.CustomToDo"
# }

# Document Events
# ---------------
# Hook on document methods and events

doc_events = {
	"Material Request": {
		"validate": "vendor_app.utils.requisition_access.set_requisition_department",
		"after_insert": "vendor_app.utils.cp_action_log.handle_material_request_insert",
		"on_submit": [
			"vendor_app.api.console.handle_material_request_submit",
			"vendor_app.utils.cp_action_log.handle_material_request_submit_log",
		],
		"on_cancel": "vendor_app.utils.cp_action_log.handle_material_request_cancel",
		"on_update_after_submit": "vendor_app.utils.cp_action_log.handle_material_request_update_after_submit",
	},
	"Request for Quotation": {
		"validate": "vendor_app.utils.supplier_portal.validate_unique_rfq_supplier_emails",
		"on_submit": "vendor_app.api.console.handle_rfq_submit"
	},
	"Supplier": {
		"validate": "vendor_app.utils.supplier_portal.validate_unique_supplier_portal_users"
	},
	"Supplier Quotation": {
		"validate": "vendor_app.vendor_app.doctype.supplier_quotation.supplier_quotation.apply_sealed_status",
		"before_submit": "vendor_app.vendor_app.doctype.supplier_quotation.supplier_quotation.apply_sealed_status",
		"on_submit": "vendor_app.utils.email_notifications.send_bid_notifications",
	},
	"Vendor Technical Evaluation": {
		"validate": "vendor_app.api.technical_evaluation.validate_technical_evaluation",
		"on_update": "vendor_app.api.technical_evaluation.handle_technical_evaluation_update"
	}
}

# Scheduled Tasks
# ---------------

scheduler_events = {
	"cron": {
		"*/5 * * * *": [
			"vendor_app.vendor_app.doctype.request_for_quotation.request_for_quotation.notify_committee_for_closed_rfqs"
		]
	}
}

# Testing
# -------

# before_tests = "vendor_app.install.before_tests"

# Overriding Methods
# ------------------------------
#
override_whitelisted_methods = {
	"erpnext.stock.doctype.material_request.material_request.make_request_for_quotation": "vendor_app.api.sourcing.make_request_for_quotation",
	"erpnext.buying.doctype.request_for_quotation.request_for_quotation.get_item_from_material_requests_based_on_supplier": "vendor_app.api.sourcing.get_item_from_material_requests_based_on_supplier",
	"erpnext.buying.doctype.request_for_quotation.request_for_quotation.create_supplier_quotation": "vendor_app.vendor_app.doctype.request_for_quotation.request_for_quotation.create_supplier_quotation_override",
	"vendor_app.vendor_app.doctype.request_for_quotation.request_for_quotation.open_supplier_quotations": "vendor_app.api.rfq_opening.open_supplier_quotations",
}
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "vendor_app.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["vendor_app.utils.before_request"]
# after_request = ["vendor_app.utils.after_request"]

# Job Events
# ----------
# before_job = ["vendor_app.utils.before_job"]
# after_job = ["vendor_app.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"vendor_app.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

from erpnext.buying.doctype.request_for_quotation.request_for_quotation import (  # noqa: E402
	RequestforQuotation,
)
from vendor_app.vendor_app.doctype.request_for_quotation.request_for_quotation import (  # noqa: E402
	send_to_supplier,
)

RequestforQuotation.send_to_supplier = send_to_supplier

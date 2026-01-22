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
		"doctype": "DocType",
		"filters": [
			["name", "in", ["Vendor Supplier Quotation Technical Bid", "Vendor Supplier Quotation Commercial Bid"]]
		]
	},
	{
		"doctype": "Workflow State",
		"filters": [
			["name", "in", ["Sealed", "Technical Opened", "Commercial Opened"]]
		]
	},
	{
		"doctype": "Workflow",
		"filters": [
			["name", "=", "Supplier Quotation Sealed Bid"]
		]
	},
	{
		"dt": "Custom Field",
		"filters": [
			["dt", "=", "Supplier Quotation"],
			["fieldname", "in", ["vendor_portal_docs_section", "technical_bid_docs", "commercial_bid_docs"]],
		],
	},
	{
		"dt": "Custom Field",
		"filters": [
			["dt", "=", "Request for Quotation"],
			["fieldname", "=", "currency"],
			["fieldname", "in", ["currency", "total_unsealers"]]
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
	{
		"doctype": "Custom DocPerm",
		"filters": [
			["role", "in", ["Vendor Bid Unsealer", "Vendor Bid Opening Committee"]]
		]
	}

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
	"Request for Quotation": "public/js/request_for_quotation.js",
	"Supplier Quotation": "public/js/supplier_quotation.js"
}
doctype_list_js = {"Supplier Quotation" : "public/js/supplier_quotation_list.js"}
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
	"Supplier Quotation": "vendor_app.utils.permissions.get_supplier_quotation_permission_query_conditions",
}
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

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
	"Supplier Quotation": {
		"on_submit": "vendor_app.utils.email_notifications.send_bid_notifications",
		"after_submit": "vendor_app.utils.workflow_handlers.auto_seal_bid",
		"before_save": "vendor_app.utils.workflow_handlers.validate_bid_opening_permissions",
		"on_update_after_submit": "vendor_app.utils.workflow_handlers.on_workflow_state_change"
	},
	"Request for Quotation": {
		"before_insert": "vendor_app.utils.rfq_handlers.set_default_unsealers"
	}
}

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"vendor_app.tasks.all"
# 	],
# 	"daily": [
# 		"vendor_app.tasks.daily"
# 	],
# 	"hourly": [
# 		"vendor_app.tasks.hourly"
# 	],
# 	"weekly": [
# 		"vendor_app.tasks.weekly"
# 	],
# 	"monthly": [
# 		"vendor_app.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "vendor_app.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "vendor_app.event.get_events"
# }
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

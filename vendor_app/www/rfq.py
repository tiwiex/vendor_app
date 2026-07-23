from vendor_app.www import rfqs


def get_context(context):
	rfqs.get_context(context)
	context.pathname = "rfq"

# Copyright (c) 2025, Mr.Rohan and contributors
# For license information, please see license.txt

# import frappe


# def execute(filters=None):
# 	columns, data = [], []
# 	return columns, data

# def get_columns() -> list[dict]:
# 	"""Return columns for the report.

# 	One field definition per column, just like a DocType field definition.
# 	"""
# 	return [
# 		{
# 			"label": _("Column 1"),
# 			"fieldname": "column_1",
# 			"fieldtype": "Data",
# 		},
# 		{
# 			"label": _("Column 2"),
# 			"fieldname": "column_2",
# 			"fieldtype": "Int",
# 		},
# 	]


# def get_data() -> list[list]:
# 	"""Return data for the report.

# 	The report data is a list of rows, with each row being a list of cell values.
# 	"""
# 	return [
# 		["Row 1", 1],
# 		["Row 2", 2],
# 	]


from collections import Counter

import frappe
from frappe import _


def execute(filters=None):
	columns = get_columns()
	data = get_data(filters)
	chart = get_chart(data)
	report_summary = get_report_summary(data)

	return columns, data, None, chart, report_summary


def get_columns():
	columns = [
		{
			"label": _("Airport"),
			"fieldname": "airport",
			"fieldtype": "Link",
			"options": "Airport",
			"width": "500",
		},
		{"label": _("Shop Name"), "fieldname": "shop_name", "fieldtype": "Data", "width": "300"},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": "150"},
	]

	return columns


def get_data(filters=None):
	conditions = {}

	if filters:
		if filters.get("airport"):
			conditions["airport"] = filters["airport"]
		if filters.get("status"):
			conditions["status"] = filters["status"]

	data = frappe.get_all(doctype="Shops", fields=["airport", "shop_name", "status"], filters=conditions)
	return data


def get_chart(data, filters=None):
	status_counts = Counter(entry["status"] for entry in data)

	chart = {
		"data": {
			"labels": list(status_counts.keys()),
			"datasets": [{"values": list(status_counts.values())}],
		},
		"type": "bar",
	}
	return chart


def get_report_summary(data=None):
	status_counts = Counter(entry["status"] for entry in data)
	total_shops = len(data)
	available = status_counts.get("Available", 0)
	occupied = status_counts.get("Occupied", 0)

	summary = [
		{"label": "Total Shops", "value": total_shops, "indicator": "Blue"},
		{"label": "Available Shops", "value": available, "indicator": "Green"},
		{"label": "Occupied Shops", "value": occupied, "indicator": "Red"},
	]

	return summary

// Copyright (c) 2025, Mr.Rohan and contributors
// For license information, please see license.txt

frappe.query_reports["Shop Status by Airport"] = {
	filters: [
		{
			fieldname: "airport",
			label: __("Select Airport"),
			fieldtype: "Link",
			options: "Airport",
			// "reqd": 1,
		},
		{
			fieldname: "status",
			label: __("Select Status"),
			fieldtype: "Select",
			options: " \nAvailable\nOccupied",
			// "reqd": 1,
		},
	],
};

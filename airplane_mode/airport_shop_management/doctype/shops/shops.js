// Copyright (c) 2025, Mr.Rohan and contributors
// For license information, please see license.txt

frappe.ui.form.on("Shops", {
	refresh(frm) {
		if (frm.doc.is_published === 1) {
			frm.set_df_property("route", "hidden", 0);
		} else {
			frm.set_df_property("route", "hidden", 1);
		}
	},
});

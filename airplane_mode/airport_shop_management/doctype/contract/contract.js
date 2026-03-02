// // Copyright (c) 2025, Mr.Rohan and contributors
// // For license information, please see license.txt

frappe.ui.form.on("Contract", {
	refresh(frm) {
		if (frm.doc.outstanding_amount > 0) {
			frm.set_df_property("contract_start_date", "read_only", 1);
			frm.set_df_property("contract_end_date", "read_only", 1);
		}
		frm.add_custom_button("Say hello", () => {
			frappe.msgprint(frm.doc.name);
		});
	},
	pay_now(frm) {
		frappe.new_doc("Tenant Payment History", {
			contract: frm.doc.name,
		});
	},
});

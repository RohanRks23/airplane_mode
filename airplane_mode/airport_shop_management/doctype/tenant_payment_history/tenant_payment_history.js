// Copyright (c) 2025, Mr.Rohan and contributors
// For license information, please see license.txt

frappe.ui.form.on("Tenant Payment History", {
	on_submit(frm) {
		frappe.call({
			method: "airplane_mode.tasks.enqueue_payment_updates",
			args: {
				contract_name: frm.doc.contract,
			},
			callback: function (r) {
				if (r.message && r.message.url) {
					// This opens the print format in a new tab
					window.open(r.message.url, "_blank");
				}
			},
		});
	},
});

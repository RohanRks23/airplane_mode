# Copyright (c) 2025, Mr.Rohan and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class Tenant(Document):
	def validate(self):
		if self.tenant_name and self.email:
			tenant_list = frappe.get_list(
				"Tenant",
				filters={
					"tenant_name": self.tenant_name,
					"email": self.email,
				},
			)
			if tenant_list:
				frappe.throw(
					"Dear User,\n"
					"We already have a user with the same name and email.\n"
					"Please use different details or continue with the contract application."
				)

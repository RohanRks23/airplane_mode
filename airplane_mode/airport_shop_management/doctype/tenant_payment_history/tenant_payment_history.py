# Copyright (c) 2025, Mr.Rohan and contributors
# For license information, please see license.txt

from datetime import datetime

import frappe
from frappe.model.document import Document


class TenantPaymentHistory(Document):
	def before_submit(self):
		self.payment_date = datetime.now()

	# def on_update(self):
	# 	contract = frappe.get_doc("Contract", self.contract)
	# 	frappe.call("airplane_mode.tasks.enqueue_payment_updates", contract_name=contract.name)

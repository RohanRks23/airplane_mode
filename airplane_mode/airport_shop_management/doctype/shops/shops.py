# Copyright (c) 2025, Mr.Rohan and contributors
# For license information, please see license.txt

import frappe
from frappe.website.website_generator import WebsiteGenerator


class Shops(WebsiteGenerator):
	def validate(self):
		if self.is_published == 1:
			if not self.route:
				self.route = f"{self.shop_name}-{self.shop_number}-{self.airport}"
		else:
			self.route = ""

	def get_context(self, context):
		highest = frappe.get_list(
			"Contract Application",
			fields=["name", "proposal as highest_proposed"],
			filters={"shop": self.name},
			order_by="proposal desc",
			limit=1,
		)
		context.shop_highest = highest[0].highest_proposed if highest else 0
		context.airport = self.airport

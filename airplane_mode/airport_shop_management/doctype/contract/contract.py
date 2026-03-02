# Copyright (c) 2025, Mr.Rohan and contributors
from datetime import datetime

import frappe
from dateutil.relativedelta import relativedelta
from frappe.model.document import Document
from frappe.utils import add_days, getdate, now_datetime


class Contract(Document):
	def autoname(self):
		self.name = (
			f"{self.tenant_name}-{self.shop_name}-({self.contract_start_date} to {self.contract_end_date})"
		)

	def validate(self):
		# Set default rent if missing
		default_rent = frappe.get_single("Rent Setting").default_rent_amount
		if not self.rent_amount:
			self.rent_amount = default_rent
		elif self.rent_amount < 0:
			frappe.throw("Rent amount must be greater than zero.")

		# Run all math and status updates
		self.update_calculations()

	def update_calculations(self):
		"""Shared logic for both UI (validate) and Scheduler (tasks.py)"""
		# Ensure we have dates before proceeding
		if not self.contract_start_date or not self.contract_end_date:
			return

		# Use frappe.utils.getdate for safety
		start_date = getdate(self.contract_start_date)
		end_date = getdate(self.contract_end_date)
		today = getdate()

		# 1. Date Validation & Duration
		if start_date == end_date:
			frappe.throw("Start and end dates cannot be the same.")
		elif end_date < start_date:
			frappe.throw("End date cannot be before start date.")

		self.contract_duration_in_days = (end_date - start_date).days
		diff = relativedelta(end_date, start_date)
		self.contract_duration = self.format_date_difference(diff.years, diff.months, diff.days)

		# 2. Status & Expiry logic
		remaining_days = (end_date - today).days
		self.contract_ending_in_in_days = max(0, remaining_days)
		self.reminder_date = add_days(end_date, -30)

		if remaining_days == 1:
			self.contract_status = "Expiring Tomorrow"
		elif remaining_days <= 0:
			self.contract_status = "Expired"
		else:
			self.contract_status = "Active"

		# 3. Financial Calculations
		self.run_payments_logic(start_date, end_date, today)

	def run_payments_logic(self, start_date, end_date, today):
		"""Refactored payments logic with None-checks and safety"""
		rent = self.rent_amount or 0.0
		interest_rate = self.interest_rate or 0.0

		# Amount to pay till date (Current month index)
		diff_now = relativedelta(today, start_date)
		months_passed = max(0, (diff_now.years * 12) + diff_now.months)
		self.amount_to_pay_till_date = months_passed * rent

		# Delay and Interest Logic
		delay_reference = getdate(self.contract_end_date)
		days_delayed = (today - delay_reference).days
		self.days_delayed = max(0, days_delayed)

		blocks = self.days_delayed // 3

		# Safety: outstanding_amount can be None on new records
		current_outstanding = self.outstanding_amount or 0.0
		interest = current_outstanding * (interest_rate / 100) * blocks
		self.interest_amount = interest if self.days_delayed > 0 else 0.0

		# Total Fee Calculation
		diff_total = relativedelta(end_date, start_date)
		total_contract_months = max(1, (diff_total.years * 12) + diff_total.months)

		base_total_rent = rent * total_contract_months
		self.total_fee = base_total_rent + self.interest_amount

		# Payment History
		self.calculate_payment_history()

		# Final Outstanding
		self.outstanding_amount = (self.amount_to_pay_till_date - self.amount_paid) + self.interest_amount

		# Update status
		if self.amount_paid >= self.total_fee and self.total_fee > 0:
			self.payment_status = "Paid"
		elif self.amount_paid > 0:
			self.payment_status = "Unpaid"
		else:
			self.payment_status = "Pending"

	def calculate_payment_history(self):
		if self.tenant and self.shop:
			payment_history = frappe.get_list(
				"Tenant Payment History",
				filters={
					"tenant": self.tenant,
					"shop": self.shop,
					"payment_date": ["between", [self.contract_start_date, self.contract_end_date]],
				},
				fields=["payment_amount"],
			)
			self.amount_paid = sum(item.payment_amount for item in payment_history)
		else:
			self.amount_paid = 0.0

	@staticmethod
	def format_date_difference(years, months, days):
		parts = []
		if years:
			parts.append(f"{years} year{'s' if years != 1 else ''}")
		if months:
			parts.append(f"{months} month{'s' if months != 1 else ''}")
		if days:
			parts.append(f"{days} day{'s' if days != 1 else ''}")
		return ", ".join(parts) if parts else "0 days"

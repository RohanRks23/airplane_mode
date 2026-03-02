from datetime import datetime

import frappe
from dateutil.relativedelta import relativedelta
from frappe import enqueue
from frappe.utils import add_days, get_first_day, get_last_day, getdate, now_datetime


def enqueue_update_ticket_gates(flight_name, new_gate_number):
	frappe.enqueue(
		method="airplane_mode.tasks.update_ticket_gate_numbers",
		queue="default",
		timeout=300,
		flight_name=flight_name,
		gate_number=new_gate_number,
	)


def update_ticket_gate_numbers(flight_name, gate_number):
	tickets = frappe.get_all("Airplane Ticket", filters={"flight": flight_name}, fields=["name"])

	for ticket in tickets:
		doc = frappe.get_doc("Airplane Ticket", ticket.name)
		doc.gate_number = gate_number
		doc.save(ignore_permissions=True)

	frappe.db.commit()
	frappe.logger().info(f"Updated {len(tickets)} tickets for flight {flight_name} to gate {gate_number}")


def monthly_remainder():
	# 1. Check if reminders are even enabled
	rent_reminders_enabled = frappe.get_single("Rent Setting").enable_rent_reminders

	if not rent_reminders_enabled:
		print("Rent reminders are disabled")
		return

	# 2. Get current month and year for precise filtering
	today = getdate()

	# 3. Get all active contracts
	active_contracts = frappe.get_all(
		"Contract", filters={"contract_status": "Active"}, fields=["name", "tenant", "shop", "rent_amount"]
	)

	for contract in active_contracts:
		# 4. Check if THIS specific tenant has paid for THIS month/year
		# We check if a payment exists where the date falls within the current month
		# Get the date range for the current month
		start_of_month = get_first_day(getdate())
		end_of_month = get_last_day(getdate())

		# Check if a payment exists within this specific month for this specific tenant
		has_paid = frappe.db.exists(
			"Tenant Payment History",
			{"tenant": contract.tenant, "payment_date": ["between", [start_of_month, end_of_month]]},
		)

		if has_paid:
			print(f"Payment already received for {contract.tenant}. Skipping.")
			continue

		# 5. Send the email if no payment was found
		tenant_email = frappe.get_value("Tenant", contract.tenant, "email")

		if tenant_email:
			frappe.sendmail(
				recipients=[tenant_email],
				subject="Rent Payment Reminder",
				message=f"""
                <p>Dear {contract.tenant},</p>
                <p>This is a reminder that your rent for {today.strftime('%B %Y')} is due.</p>
                <p><strong>Shop:</strong> {contract.shop}</p>
                <p><strong>Amount:</strong> {contract.rent_amount}</p>
                <p>Please pay at your earliest convenience.</p>
                """,
			)
			print(f"Reminder sent to {contract.tenant}")
		else:
			frappe.log_error(f"Missing email for tenant: {contract.tenant}", "Rent Reminder Error")


@frappe.whitelist(allow_guest=True)
def enqueue_payment_updates(contract_name):
	# contracts = frappe.get_values("Contract")
	# for contract in contracts:
	frappe.enqueue(
		method="airplane_mode.tasks.run_payments_logic",
		contract_name=contract_name,
		queue="default",
		timeout=300,
	)

	return generate_receipt(contract_name)


def run_payments_logic(contract_name=None):
	name = contract_name
	try:
		# 1. Fetch the document
		doc = frappe.get_doc("Contract", name)

		# 2. Setup Variables
		start_date = getdate(doc.contract_start_date)
		end_date = getdate(doc.contract_end_date)
		today = getdate()
		rent = doc.rent_amount or 0.0
		interest_rate = doc.interest_rate or 0.0

		# 3. Months Passed Calculation
		diff_now = relativedelta(today, start_date)
		months_passed = max(0, (diff_now.years * 12) + diff_now.months)
		amount_to_pay_till_date = months_passed * rent

		# 4. Delay and Interest Logic
		delay_reference = getdate(doc.contract_end_date)
		days_delayed = max(0, (today - delay_reference).days)
		blocks = days_delayed // 3

		# We calculate interest based on what was ALREADY outstanding
		current_outstanding = doc.outstanding_amount or 0.0
		interest_amount = (current_outstanding * (interest_rate / 100) * blocks) if days_delayed > 0 else 0.0

		# 5. Total Fee & Payment History
		diff_total = relativedelta(end_date, start_date)
		total_contract_months = max(1, (diff_total.years * 12) + diff_total.months)
		total_fee = (rent * total_contract_months) + interest_amount

		amount_paid = 0.0
		if doc.tenant and doc.shop:
			payment_history = frappe.get_list(
				"Tenant Payment History",
				filters={"tenant": doc.tenant, "shop": doc.shop},
				fields=["payment_amount"],
			)
			amount_paid = sum(item.payment_amount for item in payment_history)

		# 6. Final Outstanding Calculation
		new_outstanding_amount = (amount_to_pay_till_date - amount_paid) + interest_amount

		# 7. Payment Status Logic
		if amount_paid >= total_fee and total_fee > 0:
			new_payment_status = "Paid"
		elif amount_paid > 0:
			new_payment_status = "Unpaid"
		else:
			new_payment_status = "Pending"

		# 8. THE FIX: Using db_set to force write to the database
		# This ensures the values are written even if doc.save() is ignored
		doc.db_set(
			{
				"amount_to_pay_till_date": amount_to_pay_till_date,
				# "days_delayed": days_delayed,
				"interest_amount": interest_amount,
				"total_fee": total_fee,
				"amount_paid": amount_paid,
				"outstanding_amount": new_outstanding_amount,
				"payment_status": new_payment_status,
			}
		)

		# Final safety commit
		frappe.db.commit()

		# Log success to Error Log so you can verify in Desk
		frappe.log_error(
			f"Contract {name} updated. Outstanding: {new_outstanding_amount}", "Contract Update Success"
		)

	except Exception:
		frappe.log_error(frappe.get_traceback(), f"Payment Update Failed for {name}")


def generate_receipt(contract_name):
	name = frappe.db.get_value("Tenant Payment History", {"contract": contract_name}, "name")
	# Receipt generation
	# /app/print/Tenant%20Payment%20History/contract_name
	print_url = f"/app/print/Tenant Payment History/{name}"

	# For a standard Desk action, we return the URL so JS can handle the window change
	return {"status": "success", "url": print_url}


def enqueue_contract_status():
	contracts = frappe.get_all("Contract")
	for contract in contracts:
		frappe.enqueue(
			method="airplane_mode.tasks.run_contract_status_logic",
			contract_name=contract.name,
			queue="default",
			timeout=300,
		)


def run_contract_status_logic(contract_name=None):
	name = contract_name or "Kentucky-KFC-(2025-09-01 to 2025-12-31)"
	try:
		# 1. Fetch the document
		doc = frappe.get_doc("Contract", name)

		# 2. Setup Variables
		start_date = getdate(doc.contract_start_date)
		end_date = getdate(doc.contract_end_date)
		today = getdate()

		# 3. Contract Status Logic
		if today < start_date:
			new_contract_status = "Pending"
		elif today > end_date:
			new_contract_status = "Expired"
		else:
			new_contract_status = "Active"

		# 4. days delayed logic
		days_delayed = (today - end_date).days

		# 4. THE FIX: Using db_set to force write to the database
		doc.db_set({"contract_status": new_contract_status, "days_delayed": days_delayed})
		call_payments_logic(
			name
		)  # Call payments logic to ensure all related fields are updated based on new status
		# Final safety commit
		frappe.db.commit()

		# Log success to Error Log so you can verify in Desk
		frappe.log_error(
			f"Contract {name} updated. Status: {new_contract_status}", "Contract Status Update Success"
		)

	except Exception:
		frappe.log_error(frappe.get_traceback(), f"Contract Status Update Failed for {name}")


def call_payments_logic(contract_name=None):
	name = contract_name
	try:
		# 1. Fetch the document
		doc = frappe.get_doc("Contract", name)

		# 2. Setup Variables
		start_date = getdate(doc.contract_start_date)
		end_date = getdate(doc.contract_end_date)
		today = getdate()
		rent = doc.rent_amount or 0.0
		interest_rate = doc.interest_rate or 0.0

		# 3. Months Passed Calculation
		diff_now = relativedelta(today, start_date)
		months_passed = max(0, (diff_now.years * 12) + diff_now.months)
		amount_to_pay_till_date = months_passed * rent

		# 4. Delay and Interest Logic
		delay_reference = getdate(doc.contract_end_date)
		days_delayed = max(0, (today - delay_reference).days)
		blocks = days_delayed // 3

		# We calculate interest based on what was ALREADY outstanding
		current_outstanding = doc.outstanding_amount or 0.0
		interest_amount = (current_outstanding * (interest_rate / 100) * blocks) if days_delayed > 0 else 0.0

		# 5. Total Fee & Payment History
		diff_total = relativedelta(end_date, start_date)
		total_contract_months = max(1, (diff_total.years * 12) + diff_total.months)
		total_fee = (rent * total_contract_months) + interest_amount

		amount_paid = 0.0
		if doc.tenant and doc.shop:
			payment_history = frappe.get_list(
				"Tenant Payment History",
				filters={"tenant": doc.tenant, "shop": doc.shop},
				fields=["payment_amount"],
			)
			amount_paid = sum(item.payment_amount for item in payment_history)

		# 6. Final Outstanding Calculation
		new_outstanding_amount = (amount_to_pay_till_date - amount_paid) + interest_amount

		# 7. Payment Status Logic
		if amount_paid >= total_fee and total_fee > 0:
			new_payment_status = "Paid"
		elif amount_paid > 0:
			new_payment_status = "Unpaid"
		else:
			new_payment_status = "Pending"

		# 8. THE FIX: Using db_set to force write to the database
		# This ensures the values are written even if doc.save() is ignored
		doc.db_set(
			{
				"amount_to_pay_till_date": amount_to_pay_till_date,
				# "days_delayed": days_delayed,
				"interest_amount": interest_amount,
				"total_fee": total_fee,
				"amount_paid": amount_paid,
				"outstanding_amount": new_outstanding_amount,
				"payment_status": new_payment_status,
			}
		)

		# Log success to Error Log so you can verify in Desk
		frappe.log_error(
			f"Contract {name} updated. Outstanding: {new_outstanding_amount}", "Contract Update Success"
		)

	except Exception:
		frappe.log_error(frappe.get_traceback(), f"Payment Update Failed for {name}")

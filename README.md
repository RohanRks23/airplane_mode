# Airplane Mode ✈️

Quick and affordable flights for all.

Airplane Mode is a powerful Frappe-based solution for managing airport and flight operations. From scheduling flights to managing airport retail spaces, this app covers it all.

---

## 🚀 Features

### 🛫 Flight Management
- Comprehensive flight scheduling and tracking.
- Airline and aircraft fleet management.
- Ticket booking with seat assignment and add-ons.
- Crew member assignments.

### 🏪 Shop Management
- Efficient management of airport retail outlets.
- Tenant tracking and lease contract management.
- Automated rent settings and payment history.

---

## 📚 Documentation

Detailed documentation is available in the [`docs`](./docs) folder:

- [Installation Guide](./docs/installation.md)
- [Airplane & Flight Management](./docs/airplane_management.md)
- [Airport Shop Management](./docs/shop_management.md)

---

## 🛠️ Installation & Setup

### 1. Set up your Frappe Bench
Follow the official [Frappe Framework Installation guide](https://docs.frappe.io/framework/user/en/installation).

### 2. Get the App
Navigate to your Frappe bench directory and run:
```bash
bench get-app airplane_mode https://github.com/your-repo/airplane_mode.git
```

### 3. Install on Site
```bash
bench --site <site-name> install-app airplane_mode
```

---

## 🧪 Development & Testing

### Pre-commit Hooks
This project uses `pre-commit` to ensure code quality. Install it before contributing:
```bash
pip install pre-commit
pre-commit install
```

### Running Tests
```bash
bench --site <site-name> run-tests --app airplane_mode
```

---

## 📄 License
[MIT](license.txt)


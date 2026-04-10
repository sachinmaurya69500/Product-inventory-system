# Product Inventory Management System

Professional inventory management web app built with Flask, MongoDB Atlas, and Bootstrap 5.

## Features

- Role-Based Access Control (RBAC)
- Authentication with Flask-Login and Werkzeug password hashing
- Manager role: full product CRUD, stock reports, and user activity visibility
- Staff role: inventory viewing, search/filter, and stock updates
- Flash messages for key actions (example: Login Failed!, Stock Updated!)
- Unique SKU enforcement in backend and database index
- Low stock and out-of-stock visual alerts in the dashboard table
- Stock transaction logs in MongoDB collection named logs
- Dashboard metrics powered by MongoDB aggregation:
	- Total Inventory Value
	- Out of Stock Items
	- Top Category
- Bootstrap 5 modals for Add Product, Edit Product, and Adjust Stock
- Dark/Light mode toggle with localStorage persistence

## Project Structure

.
|-- app.py
|-- models.py
|-- requirements.txt
|-- .env.example
|-- static
|   |-- css
|   |   `-- style.css
|   `-- js
|       `-- main.js
`-- templates
		|-- base.html
		|-- login.html
		|-- register.html
		|-- inventory_dashboard.html
		`-- product_details.html

## Setup

1. Clone repository and move into project directory.
2. Create virtual environment and activate it.
3. Install dependencies.
4. Copy environment template and configure MongoDB Atlas URI.
5. Run Flask app.

### Commands

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python app.py
```

The app starts on http://127.0.0.1:5000 (or 0.0.0.0:5000 in container execution).

## Environment Variables

- SECRET_KEY: Flask session/signing key
- MONGO_URI: MongoDB Atlas connection string
- DB_NAME: target MongoDB database name
- FLASK_ENV: development or production

## Default Role Behavior

- First registered account can become Manager (or Staff if selected explicitly).
- Only logged-in Managers can create users with role assignment for future accounts.
- Staff can access dashboard, search/filter products, and adjust stock.

## Data Collections

- users: authentication and role records
- products: product catalog and stock levels
- logs: stock transactions with actor and timestamp
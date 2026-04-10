import os
from datetime import datetime, timezone
from functools import wraps

from bson import ObjectId
from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, url_for
from flask_login import (
    LoginManager,
    UserMixin,
    current_user,
    login_required,
    login_user,
    logout_user,
)
from pymongo import ASCENDING, MongoClient
from werkzeug.security import check_password_hash, generate_password_hash

from models import ProductRecord, UserRecord, calculate_total_inventory_value, normalize_product_payload, normalize_role


load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret")

mongo_uri = os.getenv("MONGO_URI")
db_name = os.getenv("DB_NAME", "inventory_system")

if not mongo_uri:
    raise RuntimeError("MONGO_URI is not set. Add it to your .env file.")

client = MongoClient(mongo_uri)
db = client[db_name]
users_col = db["users"]
products_col = db["products"]
logs_col = db["logs"]


users_col.create_index([("username", ASCENDING)], unique=True)
products_col.create_index([("sku", ASCENDING)], unique=True)


class User(UserMixin):
    def __init__(self, user_doc: dict):
        self.id = str(user_doc["_id"])
        self.username = user_doc["username"]
        self.role = user_doc.get("role", "staff")

    @property
    def is_manager(self) -> bool:
        return self.role == "manager"


login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


@login_manager.user_loader
def load_user(user_id: str):
    user_doc = users_col.find_one({"_id": ObjectId(user_id)})
    return User(user_doc) if user_doc else None


def manager_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated or not getattr(current_user, "is_manager", False):
            flash("Manager access required.", "danger")
            return redirect(url_for("dashboard"))
        return view_func(*args, **kwargs)

    return wrapped


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def dashboard_stats() -> dict:
    value_pipeline = [
        {
            "$group": {
                "_id": None,
                "total_value": {
                    "$sum": {
                        "$multiply": ["$quantity_in_stock", "$price"]
                    }
                },
            }
        }
    ]
    out_of_stock_pipeline = [
        {"$match": {"quantity_in_stock": {"$lte": 0}}},
        {"$count": "count"},
    ]
    top_category_pipeline = [
        {"$group": {"_id": "$category", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 1},
    ]

    total_value_result = list(products_col.aggregate(value_pipeline))
    out_of_stock_result = list(products_col.aggregate(out_of_stock_pipeline))
    top_category_result = list(products_col.aggregate(top_category_pipeline))

    total_value = round(total_value_result[0]["total_value"], 2) if total_value_result else 0
    out_of_stock = out_of_stock_result[0]["count"] if out_of_stock_result else 0
    top_category = top_category_result[0]["_id"] if top_category_result else "N/A"

    return {
        "total_value": total_value,
        "out_of_stock": out_of_stock,
        "top_category": top_category,
    }


def parse_object_id(item_id: str):
    try:
        return ObjectId(item_id)
    except Exception:
        return None


@app.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        requested_role = normalize_role(request.form.get("role", "staff"))

        first_user = users_col.count_documents({}) == 0
        role = "manager" if first_user else "staff"
        if first_user and requested_role == "staff":
            role = "staff"
        elif not first_user and current_user.is_authenticated and getattr(current_user, "is_manager", False):
            role = requested_role

        if not username or not password:
            flash("Username and password are required.", "danger")
            return redirect(url_for("register"))

        existing = users_col.find_one({"username": username})
        if existing:
            flash("Username already exists.", "danger")
            return redirect(url_for("register"))

        new_user = UserRecord(
            username=username,
            password_hash=generate_password_hash(password),
            role=role,
            created_at=utc_now(),
        )
        users_col.insert_one(new_user.to_dict())
        flash("Registration successful. Please sign in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user_doc = users_col.find_one({"username": username})
        if user_doc and check_password_hash(user_doc["password_hash"], password):
            login_user(User(user_doc))
            flash("Welcome back.", "success")
            return redirect(url_for("dashboard"))

        flash("Login Failed! Invalid username or password.", "danger")
        return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out successfully.", "info")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    category = request.args.get("category", "").strip()
    search = request.args.get("search", "").strip()

    mongo_query = {}
    if category:
        mongo_query["category"] = category
    if search:
        mongo_query["$or"] = [
            {"name": {"$regex": search, "$options": "i"}},
            {"sku": {"$regex": search, "$options": "i"}},
            {"supplier_name": {"$regex": search, "$options": "i"}},
        ]

    products = list(products_col.find(mongo_query).sort("updated_at", -1))
    categories = sorted(products_col.distinct("category"))

    stats = dashboard_stats()
    stats["computed_total_value"] = calculate_total_inventory_value(products)

    recent_logs = list(logs_col.find().sort("timestamp", -1).limit(15))

    return render_template(
        "inventory_dashboard.html",
        products=products,
        categories=categories,
        selected_category=category,
        search_term=search,
        stats=stats,
        recent_logs=recent_logs,
    )


@app.route("/products/add", methods=["POST"])
@login_required
@manager_required
def add_product():
    payload = normalize_product_payload(request.form.to_dict())

    if not payload["name"] or not payload["sku"]:
        flash("Product Name and SKU are required.", "danger")
        return redirect(url_for("dashboard"))

    existing_sku = products_col.find_one({"sku": payload["sku"]})
    if existing_sku:
        flash("SKU already exists. Use a unique SKU.", "danger")
        return redirect(url_for("dashboard"))

    product = ProductRecord(
        name=payload["name"],
        sku=payload["sku"],
        category=payload["category"],
        price=payload["price"],
        quantity_in_stock=payload["quantity_in_stock"],
        minimum_threshold=payload["minimum_threshold"],
        supplier_name=payload["supplier_name"],
        created_at=utc_now(),
        updated_at=utc_now(),
    )
    products_col.insert_one(product.to_dict())
    flash("Product added successfully.", "success")
    return redirect(url_for("dashboard"))


@app.route("/products/<product_id>/edit", methods=["POST"])
@login_required
@manager_required
def edit_product(product_id: str):
    object_id = parse_object_id(product_id)
    if not object_id:
        flash("Invalid product ID.", "danger")
        return redirect(url_for("dashboard"))

    payload = normalize_product_payload(request.form.to_dict())

    existing_sku = products_col.find_one({"sku": payload["sku"], "_id": {"$ne": object_id}})
    if existing_sku:
        flash("SKU already exists. Use a unique SKU.", "danger")
        return redirect(url_for("dashboard"))

    products_col.update_one(
        {"_id": object_id},
        {
            "$set": {
                "name": payload["name"],
                "sku": payload["sku"],
                "category": payload["category"],
                "price": payload["price"],
                "quantity_in_stock": payload["quantity_in_stock"],
                "minimum_threshold": payload["minimum_threshold"],
                "supplier_name": payload["supplier_name"],
                "updated_at": utc_now(),
            }
        },
    )

    flash("Product updated.", "success")
    return redirect(url_for("dashboard"))


@app.route("/products/<product_id>/delete", methods=["POST"])
@login_required
@manager_required
def delete_product(product_id: str):
    object_id = parse_object_id(product_id)
    if not object_id:
        flash("Invalid product ID.", "danger")
        return redirect(url_for("dashboard"))

    products_col.delete_one({"_id": object_id})
    flash("Product deleted.", "warning")
    return redirect(url_for("dashboard"))


@app.route("/products/<product_id>/adjust-stock", methods=["POST"])
@login_required
def adjust_stock(product_id: str):
    object_id = parse_object_id(product_id)
    if not object_id:
        flash("Invalid product ID.", "danger")
        return redirect(url_for("dashboard"))

    try:
        change_amount = int(request.form.get("change_amount", 0))
    except (TypeError, ValueError):
        flash("Change amount must be a valid integer.", "danger")
        return redirect(url_for("dashboard"))
    reason = request.form.get("reason", "Stock adjustment").strip()

    product = products_col.find_one({"_id": object_id})
    if not product:
        flash("Product not found.", "danger")
        return redirect(url_for("dashboard"))

    new_quantity = product.get("quantity_in_stock", 0) + change_amount
    products_col.update_one(
        {"_id": object_id},
        {
            "$set": {
                "quantity_in_stock": new_quantity,
                "updated_at": utc_now(),
            }
        },
    )

    logs_col.insert_one(
        {
            "username": current_user.username,
            "role": current_user.role,
            "product_id": object_id,
            "product_name": product.get("name", "Unknown"),
            "sku": product.get("sku", ""),
            "change_amount": change_amount,
            "new_quantity": new_quantity,
            "reason": reason,
            "timestamp": utc_now(),
        }
    )

    flash("Stock Updated!", "success")
    return redirect(url_for("dashboard"))


@app.route("/products/<product_id>")
@login_required
def product_details(product_id: str):
    object_id = parse_object_id(product_id)
    if not object_id:
        flash("Invalid product ID.", "danger")
        return redirect(url_for("dashboard"))

    product = products_col.find_one({"_id": object_id})
    if not product:
        flash("Product not found.", "danger")
        return redirect(url_for("dashboard"))

    logs = list(logs_col.find({"product_id": object_id}).sort("timestamp", -1).limit(25))
    return render_template("product_details.html", product=product, logs=logs)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)

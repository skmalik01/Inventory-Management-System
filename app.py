from flask import Flask, request, jsonify, abort
from flask_sqlalchemy import SQLAlchemy
from marshmallow import Schema, fields, ValidationError, validates
from sqlalchemy.exc import IntegrityError
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///inventory.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

class Product(db.Model):
    __tablename__ = "products"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=True)
    stock_quantity = db.Column(db.Integer, nullable=False, default=0)
    low_stock_threshold = db.Column(db.Integer, nullable=True)
    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "stock_quantity": self.stock_quantity,
            "low_stock_threshold": self.low_stock_threshold,
        }

class ProductSchema(Schema):
    id = fields.Int(dump_only=True)
    name = fields.Str(required=True)
    description = fields.Str(allow_none=True)
    stock_quantity = fields.Int(required=False, missing=0)
    low_stock_threshold = fields.Int(allow_none=True)

    @validates("stock_quantity")
    def validate_stock(self, value):
        if value is None:
            return
        if value < 0:
            raise ValidationError("stock_quantity cannot be negative")

product_schema = ProductSchema()
products_schema = ProductSchema(many=True)

@app.errorhandler(ValidationError)
def handle_marshmallow(err):
    return jsonify({"error": err.messages}), 400

@app.errorhandler(400)
def bad_request(err):
    msg = getattr(err, 'description', 'Bad Request')
    return jsonify({"error": msg}), 400

@app.errorhandler(404)
def not_found(err):
    msg = getattr(err, 'description', 'Not Found')
    return jsonify({"error": msg}), 404

@app.errorhandler(IntegrityError)
def handle_integrity(err):
    db.session.rollback()
    return jsonify({"error": "Database integrity error"}), 400

@app.route("/", methods=["GET"])
def index():
    return jsonify({"status": "ok"})

@app.route("/products", methods=["POST"])
def create_product():
    json_data = request.get_json() or {}
    try:
        data = product_schema.load(json_data)
    except ValidationError as e:
        raise e
    
    p = Product(
        name=data["name"],
        description=data.get("description"),
        stock_quantity=data.get("stock_quantity", 0),
        low_stock_threshold=data.get("low_stock_threshold"),
    )
    db.session.add(p)
    db.session.commit()
    return jsonify(p.to_dict()), 201

@app.route("/products", methods=["GET"])
def list_products():
    prods = Product.query.all()
    return jsonify([p.to_dict() for p in prods])

@app.route("/products/<int:product_id>", methods=["GET"])
def get_product(product_id):
    p = Product.query.get_or_404(product_id)
    return jsonify(p.to_dict())

@app.route("/products/<int:product_id>", methods=["PUT", "PATCH"])
def update_product(product_id):
    p = Product.query.get_or_404(product_id)
    json_data = request.get_json() or {}

    try:
        data = product_schema.load(json_data, partial=True)
    except ValidationError as e:
        raise e

    if "stock_quantity" in data and data["stock_quantity"] < 0:
        abort(400, "stock_quantity cannot be negative")

    for key, val in data.items():
        setattr(p, key, val)
        db.session.commit()
    return jsonify(p.to_dict())

@app.route("/products/<int:product_id>", methods=["DELETE"])
def delete_product(product_id):
    p = Product.query.get_or_404(product_id)
    db.session.delete(p)
    db.session.commit()
    return jsonify({"message": "deleted"}), 200

def _validate_amount(json_data):
    if not json_data or "amount" not in json_data:
        abort(400, "'amount' field is required and must be an integer >= 1")
    try:
        amount = int(json_data["amount"])
    except (TypeError, ValueError):
        abort(400, "'amount' must be an integer")
    if amount <= 0:
        abort(400, "'amount' must be a positive integer")
    return amount


@app.route("/products/<int:product_id>/increase", methods=["POST"])
def increase_stock(product_id):
    p = Product.query.get_or_404(product_id)
    amount = _validate_amount(request.get_json())
    p.stock_quantity += amount
    db.session.commit()
    return jsonify(p.to_dict()), 200


@app.route("/products/<int:product_id>/decrease", methods=["POST"])
def decrease_stock(product_id):
    p = Product.query.get_or_404(product_id)
    amount = _validate_amount(request.get_json())
    if amount > p.stock_quantity:
        abort(400, "Insufficient stock available")
    p.stock_quantity -= amount
    db.session.commit()
    return jsonify(p.to_dict()), 200

@app.route("/products/low_stock", methods=["GET"])
def low_stock_products():
    prods = Product.query.filter(
    Product.low_stock_threshold.isnot(None),
    Product.stock_quantity < Product.low_stock_threshold,
    ).all()
    return jsonify([p.to_dict() for p in prods])


@app.cli.command("init-db")
def init_db():
    """Create database tables."""
    db.create_all()
    print("Initialized the database.")


if __name__ == "__main__":
    app.run(debug=True)
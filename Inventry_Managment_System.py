from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse
import json
import mimetypes
import math
import os


BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "inventory.json"
HOST = "127.0.0.1"
PORT = int(os.environ.get("IMS_PORT", "8000"))


def read_json_body(handler):
    length = int(handler.headers.get("Content-Length", 0))
    if length == 0:
        return {}

    raw_body = handler.rfile.read(length).decode("utf-8")
    try:
        data = json.loads(raw_body)
        if not isinstance(data, dict):
            raise ValueError("Request body must be a JSON object.")
        return data
    except json.JSONDecodeError:
        raise ValueError("Request body must contain valid JSON.")


def load_products():
    if not DATA_FILE.exists():
        return {}

    try:
        with DATA_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (json.JSONDecodeError, OSError):
        return {}

    if not isinstance(data, dict):
        return {}

    products = {}
    for product_id, product in data.items():
        if not isinstance(product, dict):
            continue

        name = str(product.get("name", "")).strip()
        try:
            price = float(product.get("price", 0))
            quantity = int(product.get("quantity", 0))
        except (TypeError, ValueError):
            continue

        if product_id and name:
            products[str(product_id)] = {
                "id": str(product_id),
                "name": name,
                "price": price,
                "quantity": quantity,
            }

    return products


def save_products(products):
    clean_products = {}
    for product_id, product in products.items():
        clean_products[product_id] = {
            "name": product["name"],
            "price": product["price"],
            "quantity": product["quantity"],
        }

    with DATA_FILE.open("w", encoding="utf-8") as file:
        json.dump(clean_products, file, indent=4)


class InventoryStore:
    def __init__(self):
        self.products = load_products()

    def all_products(self):
        return [
            {
                "id": product_id,
                "name": product["name"],
                "price": product["price"],
                "quantity": product["quantity"],
                "value": round(product["price"] * product["quantity"], 2),
                "status": self.stock_status(product["quantity"]),
            }
            for product_id, product in sorted(self.products.items())
        ]

    def find_product(self, product_id):
        product_id = self.clean_id(product_id)
        product = self.products.get(product_id)
        if not product:
            return None

        return {
            "id": product_id,
            "name": product["name"],
            "price": product["price"],
            "quantity": product["quantity"],
            "value": round(product["price"] * product["quantity"], 2),
            "status": self.stock_status(product["quantity"]),
        }

    def add_product(self, payload):
        product_id = self.clean_id(payload.get("id"))
        name = self.clean_name(payload.get("name"))
        price = self.clean_price(payload.get("price"))
        quantity = self.clean_quantity(payload.get("quantity"))

        if not product_id:
            raise ValueError("Product ID is required.")
        if not name:
            raise ValueError("Product name is required.")
        if price is None:
            raise ValueError("Price must be a number greater than or equal to 0.")
        if quantity is None:
            raise ValueError("Quantity must be a whole number greater than or equal to 0.")
        if product_id in self.products:
            raise ValueError("Product ID already exists.")

        self.products[product_id] = {
            "name": name,
            "price": price,
            "quantity": quantity,
        }
        save_products(self.products)
        return self.find_product(product_id)

    def update_product(self, product_id, payload):
        product_id = self.clean_id(product_id)
        if product_id not in self.products:
            raise KeyError("Product not found.")

        updated = dict(self.products[product_id])

        if "name" in payload:
            name = self.clean_name(payload.get("name"))
            if not name:
                raise ValueError("Product name is required.")
            updated["name"] = name

        if "price" in payload:
            price = self.clean_price(payload.get("price"))
            if price is None:
                raise ValueError("Price must be a number greater than or equal to 0.")
            updated["price"] = price

        if "quantity" in payload:
            quantity = self.clean_quantity(payload.get("quantity"))
            if quantity is None:
                raise ValueError("Quantity must be a whole number greater than or equal to 0.")
            updated["quantity"] = quantity

        self.products[product_id] = updated
        save_products(self.products)
        return self.find_product(product_id)

    def delete_product(self, product_id):
        product_id = self.clean_id(product_id)
        if product_id not in self.products:
            raise KeyError("Product not found.")

        deleted = self.find_product(product_id)
        del self.products[product_id]
        save_products(self.products)
        return deleted

    def summary(self):
        products = self.all_products()
        total_items = sum(product["quantity"] for product in products)
        total_value = round(sum(product["value"] for product in products), 2)
        low_stock = sum(1 for product in products if product["quantity"] <= 5)

        return {
            "product_count": len(products),
            "total_items": total_items,
            "total_value": total_value,
            "low_stock": low_stock,
        }

    @staticmethod
    def stock_status(quantity):
        if quantity == 0:
            return "Out of stock"
        if quantity <= 5:
            return "Low stock"
        return "In stock"

    @staticmethod
    def clean_id(value):
        return str(value or "").strip()

    @staticmethod
    def clean_name(value):
        return str(value or "").strip()

    @staticmethod
    def clean_price(value):
        try:
            price = float(value)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(price) or price < 0:
            return None
        return round(price, 2)

    @staticmethod
    def clean_quantity(value):
        try:
            quantity = int(value)
            if isinstance(value, float) and not value.is_integer():
                return None
        except (TypeError, ValueError, OverflowError):
            return None
        if isinstance(value, bool) or quantity < 0:
            return None
        return quantity


store = InventoryStore()


class InventoryRequestHandler(SimpleHTTPRequestHandler):
    server_version = "InventoryManagementSystem/1.0"

    def translate_path(self, path):
        parsed = urlparse(path)
        # Only serve the public frontend, not source code, data or other files.
        allowed = {"/": "index.html", "/index.html": "index.html",
                   "/style.css": "style.css", "/app.js": "app.js"}
        return str(BASE_DIR / allowed.get(parsed.path, ".not-found"))

    def log_message(self, format, *args):
        print("%s - %s" % (self.address_string(), format % args))

    def do_GET(self):
        parsed = urlparse(self.path)

        if parsed.path == "/api/products":
            self.send_success(
                {
                    "products": store.all_products(),
                    "summary": store.summary(),
                    "message": "Products loaded successfully.",
                }
            )
            return

        if parsed.path == "/api/search":
            query = parse_qs(parsed.query)
            product_id = query.get("id", [""])[0]
            product = store.find_product(product_id)
            if product:
                self.send_success(
                    {
                        "product": product,
                        "message": "Product found successfully.",
                    }
                )
            else:
                self.send_error_json(404, "Product not found.")
            return

        if parsed.path.startswith("/api/"):
            self.send_error_json(404, "API route not found.")
            return

        return super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)

        if parsed.path != "/api/products":
            self.send_error_json(404, "API route not found.")
            return

        try:
            payload = read_json_body(self)
            product = store.add_product(payload)
        except ValueError as error:
            self.send_error_json(400, str(error))
            return

        self.send_success(
            {
                "product": product,
                "summary": store.summary(),
                "message": "Product added successfully.",
            },
            status=201,
        )

    def do_PUT(self):
        parsed = urlparse(self.path)
        parts = parsed.path.strip("/").split("/")

        if len(parts) != 3 or parts[:2] != ["api", "products"]:
            self.send_error_json(404, "API route not found.")
            return

        product_id = unquote(parts[2])

        try:
            payload = read_json_body(self)
            product = store.update_product(product_id, payload)
        except ValueError as error:
            self.send_error_json(400, str(error))
            return
        except KeyError as error:
            self.send_error_json(404, str(error).strip("'"))
            return

        self.send_success(
            {
                "product": product,
                "summary": store.summary(),
                "message": "Product updated successfully.",
            }
        )

    def do_DELETE(self):
        parsed = urlparse(self.path)
        parts = parsed.path.strip("/").split("/")

        if len(parts) != 3 or parts[:2] != ["api", "products"]:
            self.send_error_json(404, "API route not found.")
            return

        try:
            deleted = store.delete_product(unquote(parts[2]))
        except KeyError as error:
            self.send_error_json(404, str(error).strip("'"))
            return

        self.send_success(
            {
                "product": deleted,
                "summary": store.summary(),
                "message": "Product deleted successfully.",
            }
        )

    def send_success(self, payload, status=200):
        self.send_json(status, payload)

    def send_error_json(self, status, message):
        self.send_json(status, {"message": message, "status": "error"})

    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def guess_type(self, path):
        mimetype, encoding = mimetypes.guess_type(path)
        if path.endswith(".css"):
            return "text/css"
        if path.endswith(".js"):
            return "application/javascript"
        return mimetype or "application/octet-stream"


def run_server():
    server = ThreadingHTTPServer((HOST, PORT), InventoryRequestHandler)
    print("Inventory Management System")
    print(f"Frontend: http://{HOST}:{PORT}")
    print("Press Ctrl+C to stop the server.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nSystem closed.")
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()

"""Smoke tests for CRUD, validation, and static asset handling."""
import json
import threading
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from http.server import ThreadingHTTPServer
import Inventry_Managment_System as app


class InventorySmokeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.original_data_file = app.DATA_FILE
        self.original_store = app.store
        app.DATA_FILE = Path(self.temp.name) / "inventory.json"
        app.store = app.InventoryStore()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), app.InventoryRequestHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        app.DATA_FILE = self.original_data_file
        app.store = self.original_store
        self.temp.cleanup()

    def request(self, method, path, data=None):
        body = json.dumps(data).encode() if data is not None else None
        req = Request(self.base + path, data=body, method=method,
                      headers={"Content-Type": "application/json"})
        try:
            with urlopen(req, timeout=5) as response:
                return response.status, json.load(response)
        except HTTPError as response:
            return response.code, json.load(response)

    def test_crud_and_summary(self):
        status, data = self.request("POST", "/api/products",
                                    {"id": "A 1", "name": "Notebook", "price": 5, "quantity": 4})
        self.assertEqual(status, 201)
        self.assertEqual(data["summary"]["total_value"], 20)
        self.assertEqual(self.request("GET", "/api/search?id=A%201")[1]["product"]["name"], "Notebook")
        data = self.request("PUT", "/api/products/A%201", {"quantity": 12})[1]
        self.assertEqual(data["product"]["status"], "In stock")
        self.assertEqual(app.InventoryStore().find_product("A 1")["quantity"], 12)
        self.assertEqual(self.request("DELETE", "/api/products/A%201")[0], 200)
        self.assertEqual(self.request("GET", "/api/products")[1]["summary"]["product_count"], 0)

    def test_validation(self):
        for payload in [[], {"id": "A", "name": "x", "price": -1, "quantity": 1},
                        {"id": "A", "name": "x", "price": "nan", "quantity": 1},
                        {"id": "A", "name": "x", "price": 1, "quantity": 1.5}]:
            with self.subTest(payload=payload):
                self.assertEqual(self.request("POST", "/api/products", payload)[0], 400)

    def test_static_file_allowlist(self):
        with urlopen(self.base + "/", timeout=5) as response:
            self.assertEqual(response.status, 200)
        for path in ["/inventory.json", "/Inventry_Managment_System.py", "/../anas.zip"]:
            with self.subTest(path=path), self.assertRaises(HTTPError) as error:
                urlopen(self.base + path, timeout=5)
            self.assertEqual(error.exception.code, 404)


if __name__ == "__main__":
    unittest.main()

# Inventory Management System

A Python and web-based inventory application for managing products, stock levels and total inventory value. Developed for an educational programming project by Annas, Qasam and Usama.

## Features
- Add, list, search, update and delete products via a web interface
- Inventory summary and stock status (in stock, low stock, out of stock)
- JSON file storage and a Python HTTP API
- Input validation and straightforward responsive interface

## Technology
Python (standard library) · HTML · CSS · JavaScript · JSON

## Quick start

Requires Python 3. No third-party Python packages are needed.

```bash
git clone https://github.com/usamaalikramat-blip/Inventory-Management-System-using-Python-HTML-CSS-JavaScript.git
cd Inventory-Management-System-using-Python-HTML-CSS-JavaScript
python Inventry_Managment_System.py
```

Open `http://127.0.0.1:8000` in your browser. Set the `IMS_PORT` environment variable to choose a different local port. Press Ctrl+C to stop the server.

## Repository structure

| File | Purpose |
| --- | --- |
| `Inventry_Managment_System.py` | HTTP server, inventory store and API |
| `index.html` | Dashboard and forms |
| `style.css` | Interface styling |
| `app.js` | Client-side interactions and API requests |
| `inventory.json` | Empty starter data store |
| `test_inventory.py` | Automated smoke tests |
| `anas.zip` | Original project archive, preserved for reference |

The source files were extracted from the original project ZIP; logs and Python bytecode are intentionally excluded. The extracted source also includes small validation, URL handling and input-rendering safeguards.

## API
| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/products` | List products and summary |
| GET | `/api/search?id=PRODUCT_ID` | Find a product |
| POST | `/api/products` | Add a product |
| PUT | `/api/products/PRODUCT_ID` | Update a product |
| DELETE | `/api/products/PRODUCT_ID` | Delete a product |

## Tests
```bash
python -m unittest -v test_inventory.py
```

The tests use temporary data and exercise CRUD, summary calculations, request validation and static file handling.

## Future improvements
- User authentication and role-based access
- Database-backed persistence and concurrent-write handling
- Reports, categories and barcode integration

**Usage note:** This is a local educational application, not a hardened multi-user production service. It binds to localhost by default and has no authentication. Do not expose it directly to the internet.

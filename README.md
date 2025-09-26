# Inventory Management Flask API

## 1. Project Description
This is a backend API built with **Flask** to manage inventory in a warehouse.  
It allows you to:
- Create, Read, Update, and Delete (CRUD) products.
- Increase and decrease stock quantities safely (no negative stock).
- Prevent removal of stock if insufficient quantity is available.
- Define a low-stock threshold for products and list products below that threshold.
- Run automated tests for all critical stock logic.

---

## 2. Setup and Run Locally

### Clone and Install
```bash
git clone <your-repo-url>
cd inventory-management-flask

python -m venv venv
source venv/bin/activate   # macOS/Linux
venv\Scripts\activate      # Windows

pip install -r requirements.txt

Initialize Database
   -> flask --app app init-db
Run the Application
   -> flask --app app run
Server will start at: http://127.0.0.1:5000



3. Running Tests
We use pytest for unit testing.
Run all tests with:
    cmd -> pytest -v
This runs tests for:
   - Increasing stock
   - Decreasing stock (valid and insufficient cases)
   - Preventing negative stock values
   - Low-stock product listing

4. Assumptions and Design Choices
   - SQLite is used as the default database for simplicity. You can override with a different database by setting DATABASE_URL in environment variables.

   - Marshmallow is used for input validation and schema serialization.

   - Stock operations are separate endpoints (/increase, /decrease) to enforce clear semantics instead of overloading the update endpoint.

   - db.create_all() is only invoked through the CLI command flask init-db, keeping initialization explicit and avoiding hidden database changes on app startup.

   - Unit tests use an in-memory SQLite database (sqlite:///:memory:) for speed and isolation.
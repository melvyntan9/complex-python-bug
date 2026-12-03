# Stockroom

A local inventory and order workspace built with Python, Django 5.2, and SQLite.
Browse a seeded catalog, record deliveries, reserve stock, dispatch orders, and
follow every operation in an activity timeline. Prices are in USD.

## Start locally

Requires Python 3.10 or newer.

On macOS or Linux:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
DEBUG=1 python manage.py runserver 127.0.0.1:8000
```

On Windows, in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
$env:DEBUG = "1"
python manage.py runserver 127.0.0.1:8000
```

Open **http://127.0.0.1:8000/**.
The seed command is repeatable: existing products, inventory, and orders are retained.

This is a **local, single-user demo**, without login or multi-user access control.
Keep the server bound to localhost; it is not intended for public deployment.
Debugging is off by default. `DEBUG=1` enables Django's local static-file serving.
The application uses `DJANGO_SECRET_KEY` if set, otherwise a fresh random key on
each process start; restarting without a persistent key clears browser message
sessions, not inventory. Store any persistent key outside source control.

## Everyday operations

* **Overview:** live counts, catalog availability, recent orders, and activity.
* **Inventory → Receive:** enter positive units and an optional delivery reference.
* **Orders → Create order:** choose a customer, product, and quantity to create a
  draft. Each order contains one product and captures its current price.
* **Reserve stock:** allocate available units. Draft orders do not hold stock.
* **Dispatch shipment:** ship all or part of the remaining quantity. Shipped units
  leave physical inventory.
* **Cancel remaining units:** close a draft or an open order. Already shipped
  units remain recorded; closed orders cannot be changed.
* **Activity:** inspect the latest 200 saved operations, timestamped in UTC.

On hand is physical inventory, reserved is allocated stock, and available is
on hand minus reserved. All successful stock and order changes are saved
atomically with activity records. Data persists in `db.sqlite3` across restarts.

## Known bug

Cancelling a partially shipped order can break another order for the same product:

1. Reserve stock for two orders of the same product.
2. Partially ship the first order, then click **Cancel remaining units**.
3. Try to dispatch the second order.

The second order may fail to ship even though its stock was reserved. The
available stock count may also be too high.

### Example

Start with a product that has **30 units on hand** and **0 reserved**, with no
other open orders for that product:

1. Create order A for **10 units** and order B for **8 units** of that product.
   Reserve both orders. Inventory shows **18 reserved** and **12 available**.
2. Dispatch **4 units** from order A. Inventory now shows **26 on hand**,
   **14 reserved**, and **12 available**. Order A has **6 units** left to ship.
3. Click **Cancel remaining units** on order A.
4. Try to dispatch all **8 units** of order B.

**Expected:** after cancellation, order B still holds its **8 reserved units**,
so inventory shows **26 on hand**, **8 reserved**, and **18 available**.
Dispatching order B succeeds.

**Actual:** after cancellation, inventory shows **26 on hand**, only
**4 reserved**, and **22 available**. Order B still appears reserved, but
dispatching its 8 units fails with **“There is not enough reserved stock to ship
these units.”** The available count overstates unallocated stock by **4 units**.

## Tests

```bash
python manage.py test
python manage.py check
```

The application is organized into models, forms, transactional services,
selectors, views, templates, static assets, and an idempotent demo seed command.

# ShopSphere

A small e-commerce webapp built with Flask + SQLAlchemy. Users can register
(as a "regular" or "premium" member), browse products, add them to a cart,
and check out to place an order. Premium members are supposed to get an
extra discount on every product's price.

## Architecture

The app is split into layers:

- `app.py` — application factory, wires everything together
- `config.py` / `extensions.py` — configuration and the shared `db` instance
- `models/` — SQLAlchemy models: `User`, `Product`, `Order`, `OrderItem`
- `repositories/` — data-access functions for each model
- `services/` — business logic (`auth_service`, `pricing_service`,
  `cart_service`, `order_service`)
- `api/` — Flask blueprints (routes) for auth, products, cart, and orders
- `utils/` — cross-cutting helpers (password hashing, login-required
  decorator, a small result-caching decorator)
- `templates/` / `static/` — server-rendered HTML pages

## Running it

```powershell
# from the project root
python -m venv .venv

# Call the venv's python/pip directly by path — this avoids PowerShell's
# script-execution-policy restrictions, which otherwise block
# .venv\Scripts\Activate.ps1 on many locked-down machines.
.venv\Scripts\python.exe -m pip install -r requirements.txt

.venv\Scripts\python.exe seed.py   # creates shop.db with sample products and two demo users
.venv\Scripts\python.exe app.py    # starts the dev server on http://127.0.0.1:5000
```

If you'd rather activate the venv normally (so plain `python`/`pip` work),
run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first, then
`.venv\Scripts\Activate.ps1`.

Demo accounts created by `seed.py`:

- `alice` / `password123` — regular member
- `priya` / `password123` — premium member

Visit `http://127.0.0.1:5000`, log in, browse products, add items to your
cart, and check out.

## Known bug (for debugging practice)

There is one bug in this app. In plain terms:

**Premium members don't reliably get their extra discount.** A product's
price is supposed to depend on who is looking at it (premium members should
see a lower price than regular members for the same product). Instead, once
*any* member looks up a product's price, every other member who looks up
that *same* product afterwards sees that first price too — even if they're
a different kind of member who should see a different number. Logging out
and back in, or being a different user, doesn't fix it; only looking up a
*different* product gives a fresh (and currently correct) result.

This only shows up when you compare what a regular member and a premium
member each see for the *same* product — looking at it from only one
account at a time looks totally fine.

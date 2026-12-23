# JewelNest — Jewellery E-Commerce & Management Platform (Agile Sprints 1–5)

JewelNest is a full-stack Python/Flask + MySQL (plain SQL via `PyMySQL`, **no ORM**) web application implementing all 5 Agile Sprints:
- **Sprint 1:** Registration, Email Verification, Login/Logout, Password Reset, Profile & Delivery Addresses, Notifications
- **Sprint 2:** Category/Collection Browsing, Search/Filter/Sort, Product Details, Gold & Silver Purity Guide, Weight & Indicative Price Breakdown, Multi-Image Gallery with Zoom & 360° Sequence Viewer
- **Sprint 3:** Wishlist, Product Comparison, Shopping Cart, Order Requests, Price Negotiation & Shop Chat, Custom Jewellery Design Requests
- **Sprint 4:** Wedding Consultation Bookings, Workshop Manufacturing Progress Milestones, Delivery/Collection Tracking, Return & Exchange Requests, Buyback Policy & Valuation Estimator, Verified Customer Reviews & Moderation, Help Desk Support
- **Sprint 5:** Staff Product Management, Inventory Stock Control & Audit Logs, Staff Role Administration, Management Dashboard, Date-Range Reports & CSV Export, Website Content/Banners/Policies CMS

> **Academic Prototype Notice:** All gold/silver rates, product records, weights, buyback estimates, and NPR totals are **indicative / demonstrative** synthetic data only. No live market feeds or live payment gateways are connected. Authorised JewelNest staff must confirm final prices before order acceptance.

---

## Tech Stack

- **Backend:** Python 3.15, Flask 3.1.0, Flask-WTF 1.2.2 (CSRF protection on every POST form), Werkzeug 3.1.9 (`generate_password_hash` / `check_password_hash`)
- **Database:** MySQL 8.0 (`InnoDB`, `utf8mb4`), strictly parameterised SQL via `PyMySQL 1.1.1` (zero ORM)
- **Templates & Frontend:** Jinja2 (`base.html` template inheritance + per-page CSS/JS blocks), HTML5, CSS3, vanilla JavaScript
- **Testing:** `pytest 9.2.0` against an isolated `jewelnest_test` MySQL schema

---

## Setup Instructions

### 1. Virtual Environment & Dependencies

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
cd AI40A_group1_jewellery-website
pip install -r requirements.txt
```

### 2. Environment Configuration

```powershell
Copy-Item .env.example .env
```

Configure `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME=jewelnest`, `TEST_DB_NAME=jewelnest_test`, `SECRET_KEY`, and `MAIL_MODE=console` (or `smtp`).

### 3. Database Setup

```powershell
mysql -u root -p < database/schema.sql
mysql -u root -p jewelnest < database/seed.sql
```

### 4. Run Application & Tests

```powershell
python run.py
# Or run full automated test suite:
pytest -v
```

---

## Demo Accounts (All 6 Roles, Synthetic Data)

| Role | Email | Password | Access Scope |
|---|---|---|---|
| `customer` | `sumit@jewelnest.local` | `Nest@2026!` | Customer profile, wishlist, cart, orders, chat, custom design, bookings, reviews, helpdesk |
| `admin` | `admin@jewelnest.local` | `Admin@2026!` | Staff management, CMS banners/policies, dashboard, reports, all operational views |
| `manager` | `manager@jewelnest.local` | `Manager@2026!` | Management dashboard, reports & CSV export, operational oversight |
| `shop_staff` | `shop@jewelnest.local` | `Staff@2026!` | Products, orders, negotiations, bookings, custom designs, reviews, helpdesk |
| `inventory_staff` | `inventory@jewelnest.local` | `Inventory@2026!` | Stock levels, low-stock thresholds, inventory change history |
| `workshop_staff` | `workshop@jewelnest.local` | `Workshop@2026!` | Manufacturing milestones & delivery tracking updates |

---

## Separate Module Architecture (Models & Controllers per Topic)

| Sprint | Topic | Model File | Controller / Blueprint File |
|---|---|---|---|
| **Core** | Base & Database | `app/models/base_model.py`, `app/services/database.py` | `app/controllers/base_controller.py` |
| **Sprint 1** | Auth (US-01..US-04) | `app/models/user_model.py`, `app/models/token_model.py` | `app/controllers/auth_controller.py` (`auth`) |
| **Sprint 1** | Profile & Addresses (US-05) | `app/models/address_model.py`, `app/models/activity_log_model.py` | `app/controllers/profile_controller.py` (`profile`) |
| **Sprint 1** | Notifications (US-24) | `app/models/notification_model.py` | `app/controllers/notifications_controller.py` (`notifications`) |
| **Sprint 2** | Catalogue, Search, Details, Purity, Pricing, Images (US-06..US-11) | `app/models/catalogue_model.py`, `app/models/product_model.py` | `app/controllers/catalogue_controller.py` (`catalogue`) |
| **Sprint 3** | Wishlist | `app/models/wishlist_model.py` | `app/controllers/wishlist_controller.py` (`wishlist`) |
| **Sprint 3** | Product Comparison | `app/models/comparison_model.py` | `app/controllers/comparison_controller.py` (`comparison`) |
| **Sprint 3** | Shopping Cart | `app/models/cart_model.py` | `app/controllers/cart_controller.py` (`cart`) |
| **Sprint 3** | Order Requests | `app/models/order_model.py` | `app/controllers/order_controller.py` (`orders`) |
| **Sprint 3** | Price Negotiation & Chat | `app/models/negotiation_model.py` | `app/controllers/negotiation_controller.py` (`negotiations`) |
| **Sprint 3** | Custom Jewellery Design | `app/models/custom_design_model.py` | `app/controllers/custom_design_controller.py` (`custom_design`) |
| **Sprint 4** | Wedding Bookings | `app/models/booking_model.py` | `app/controllers/booking_controller.py` (`bookings`) |
| **Sprint 4** | Manufacturing Progress | `app/models/manufacturing_model.py` | `app/controllers/manufacturing_controller.py` (`manufacturing`) |
| **Sprint 4** | Delivery Tracking | `app/models/delivery_model.py` | `app/controllers/delivery_controller.py` (`delivery`) |
| **Sprint 4** | Return & Exchange | `app/models/return_exchange_model.py` | `app/controllers/return_exchange_controller.py` (`returns`) |
| **Sprint 4** | Buyback Policy & Valuation | `app/models/buyback_model.py` | `app/controllers/buyback_controller.py` (`buyback`) |
| **Sprint 4** | Customer Reviews | `app/models/review_model.py` | `app/controllers/review_controller.py` (`reviews`) |
| **Sprint 4** | Help Desk Support | `app/models/helpdesk_model.py` | `app/controllers/helpdesk_controller.py` (`helpdesk`) |
| **Sprint 5** | Product Management | `app/models/product_management_model.py` | `app/controllers/product_management_controller.py` (`staff_products`) |
| **Sprint 5** | Inventory Management | `app/models/inventory_model.py` | `app/controllers/inventory_controller.py` (`inventory`) |
| **Sprint 5** | Staff Administration | `app/models/staff_admin_model.py` | `app/controllers/staff_admin_controller.py` (`staff_admin`) |
| **Sprint 5** | Admin / Manager Dashboard | `app/models/dashboard_model.py` | `app/controllers/dashboard_controller.py` (`dashboard`) |
| **Sprint 5** | Reports & Analytics | `app/models/reports_model.py` | `app/controllers/reports_controller.py` (`reports`) |
| **Sprint 5** | Website Content CMS | `app/models/cms_model.py` | `app/controllers/cms_controller.py` (`cms`) |

---

## Automated Tests

- `tests/test_auth.py` — Sprint 1 auth (registration, verification, login/logout, lockout, password reset)
- `tests/test_profile.py` — Sprint 1 profile & address ownership protection
- `tests/test_notifications.py` — Sprint 1 notifications & isolation
- `tests/test_catalogue.py` — Sprint 2 browsing, empty states, search, filters, sorting, pagination
- `tests/test_product_details_pricing_images.py` — Sprint 2 details, purity, breakdown, image uploads, error pages
- `tests/test_sprint3.py` — Sprint 3 wishlist, comparison, cart, orders, negotiations, custom designs
- `tests/test_sprint4.py` — Sprint 4 bookings, manufacturing, delivery, returns, buyback, reviews, helpdesk
- `tests/test_sprint5.py` — Sprint 5 product management, inventory, staff admin, dashboard, reports/CSV, CMS

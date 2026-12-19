# Hotel Reservation Management System

A modular, Object-Oriented **Python 3** console application for managing hotel customers, rooms, reservations, check-in/check-out lifecycles, and payments — backed by **Excel-compatible UTF-8 CSV storage** with **zero external runtime dependencies**.

---

## Key Features

- **Customer Management**
  - Auto-generated IDs (`C001`, `C002`, ...) with `O(1)` dictionary lookups
  - Strict validation via `Validator` (letters-only names, unique 9–12 digit ID card, normalized gender)
  - Flexible **`phone` field** accepts:
    - Phone number (`0` + 8–9 digits, e.g., `0972121888`)
    - Full email address (e.g., `Vath@Yahoo.COM` → `vath@yahoo.com`)
    - Username with digits → **auto-completes `@gmail.com`** (e.g., `Dari123` → `dari123@gmail.com`)
  - Display table, keyword search, selective update, and active-reservation delete lock
- **Room Management**
  - Three polymorphic room tiers inheriting from abstract `Room(ABC)`:
    - **StandardRoom** (1 bed) — `Wi-Fi, TV, Air Conditioning`
    - **DeluxeRoom** (2 beds) — `Wi-Fi, TV, Air Conditioning, Free-Breakfast`
    - **SuiteRoom** (3 beds) — `Wi-Fi, TV, Air Conditioning, Free-breakfast, Laundry service`
  - Pre-populated with **14 rooms across 3 floors** (`101–103`, `201–205`, `301–306`), all 3 types on every floor
  - Atomic updates (validates all inputs before modifying memory), duplicate-ID protection, price sorting, and derived display status (`Occupied` → `Reserved` → `Available`)
- **Reservation Management**
  - Prevents double bookings with strict overlap detection (`check_in < new_out and new_in < check_out`), allowing same-day check-out → check-in
  - Allows future non-overlapping bookings even when a room is currently `Checked-In`
  - Full lifecycle: `Reserved` → `Checked-In` → `Checked-Out`, or `Cancelled` before check-in
  - Automatically synchronizes `room.is_available` across both `reservations.csv` and `rooms.csv`
- **Payment Management & Refunds**
  - Polymorphic `Payment(ABC)` with `CashPayment` (calculates change) and `CardPayment` (exact amount match)
  - Direct `1:1` ID link (`payment_id = reservation_id`) with itemized receipt printing
  - **Extended Stay (`diff > 0`):** collects additional payment (or restores old dates if cancelled)
  - **Shortened Stay (`diff < 0`):** **no-fee (0%) partial refund** for unused nights via `refund_date_change()` / `refund_for_date_change()` / `_refund_date_change()`, keeping payment status `PAID`
  - **Full Cancellation (before check-in):** 10% cancellation fee kept, 90% refunded (calculated from current remaining `amount_paid`)
- **Excel-Compatible CSV Storage**
  - Auto-creates folders and CSV headers if missing via `CsvHandler`
  - UTF-8-SIG reading handles Microsoft Excel BOM cleanly
  - Console output uses Excel-like ASCII tables via `table_formatter.py`

---

## Project Structure

```text
Hotel_Management_System/
├── main.py                                          # Hotel CLI controller & menu loops
├── models/
│   ├── customer.py                                  # Validator, Person, Customer
│   ├── room.py                                      # Room (ABC), Standard/Deluxe/Suite, ROOM_TYPE_MAP
│   ├── reservation.py                               # Reservation entity & overlap logic
│   └── payment.py                                   # Payment (ABC), Cash/Card, refund & date-change refund
├── services/
│   ├── customer_service.py                          # Customer CRUD + CSV persistence
│   ├── room_service.py                              # Room CRUD, availability, sort + CSV persistence
│   ├── reservation_service.py                       # Booking lifecycle, locks + CSV persistence
│   └── payment_service.py                           # Payment processing, refunds + CSV persistence
├── utils/
│   ├── csv_handler.py                               # UTF-8 CSV read/write helper
│   └── table_formatter.py                           # ASCII grid table printer
├── data/
│   ├── customers.csv                                # 5 current customer records
│   ├── rooms.csv                                    # 14 rooms (Floors 100, 200, 300)
│   ├── reservations.csv                             # 7 current reservation records
│   └── payments.csv                                 # 7 current payment records
├── Hotel_Reservation_Management_System_Presentation.pptx
├── Hotel_Reservation_Management_System_Report.docx
└── README.md
```

---

## How to Run

**Requirements:** Python 3.x (100% standard library: `abc`, `csv`, `datetime`, `math`, `pathlib`, `re`).

```bash
cd Hotel_Management_System
python main.py
```

### Main Menu Options
1. **Customer Management** — Register, Display All, Search, Update, Delete
2. **Room Management** — Add, Display All, Update, Delete, Check Available, Sort by Price
3. **Reservation Management** — Make, Display All, Search, Change Dates, Check-In, Check-Out, Cancel & Refund
4. **Show Payments** — Display All Payments, Search Payment / Receipt by ID
0. **Exit**

---

## Data Files (`data/*.csv`)

| File | Columns | Current Rows |
|---|---|---:|
| `customers.csv` | `customer_id, name, id_card, phone, gender` | 5 |
| `rooms.csv` | `room_number, room_type, beds, price, status, amenities` | 14 |
| `reservations.csv` | `reservation_id, customer_id, guest_name, room_number, check_in, check_out, nights, total_price, status, payment` | 7 |
| `payments.csv` | `payment_id, reservation_id, customer_name, room_number, check_in, check_out, total_nights, price_per_night, total_cost, payment_method, amount_paid, status` | 7 |

---

## Recent Fixes & Improvements

1. **No-Fee Partial Refund on Shortened Stays:** Added `Payment.refund_date_change()`, `PaymentService.refund_for_date_change()`, and `Hotel._refund_date_change()` so shortening a paid stay (e.g., 2 nights → 1 night) refunds unused nights with **0% fee** while keeping status `PAID` (declining restores old dates).
2. **Phone / Email / Auto-`@gmail.com` Input:** Updated `Validator.normalize_phone()` and `validate_phone()` so the single `phone` variable accepts phone numbers, full emails, or `username` + digits (auto-appends `@gmail.com`).
3. **Removed Duplicate `cancel_reservation()`:** Deleted the shadowed first definition in `services/reservation_service.py` so only the active pre-check-in cancellation method remains.
4. **Atomic `RoomService.update_room()`:** Validated `new_price` and `new_beds` before mutating any attribute on the in-memory `Room` object, preventing partial state corruption on invalid input.
5. **14 Rooms & Synced Amenities:** Populated Floors 100 (3), 200 (5), and 300 (6) with all 3 room types on every floor and synced amenities from `models/room.py` into `data/rooms.csv`.

---

## Verification

Verified with `py_compile` across all 11 Python files, read-only reload of all live `data/*.csv` files, and **14/14 automated functional tests** (isolated temporary CSVs) covering customer validation, auto-`@gmail.com`, duplicate guards, atomic room updates, date overlaps, occupied-room future bookings, Cash/Card payments, no-fee date-change refunds, 10% cancellation refunds, active-reservation locks, non-mutating sorting, and full CSV persistence.

> **Historical Data Note:** Existing record `R005` (`Somnang`, Room `301`) in `data/payments.csv` still shows `total_cost=45.0` / `amount_paid=90.0` because it was shortened before the new no-fee date-change refund feature was added.

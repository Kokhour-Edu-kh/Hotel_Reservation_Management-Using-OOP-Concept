from pathlib import Path

from models.reservation import Reservation
from utils.csv_handler import CsvHandler
from utils.table_formatter import print_table

DEFAULT_RESERVATIONS_FILE = Path(__file__).resolve().parent.parent / "data" / "reservations.csv"
RESERVATION_HEADERS = [
    "reservation_id",
    "customer_id",
    "guest_name",
    "room_number",
    "check_in",
    "check_out",
    "nights",
    "total_price",
    "status",
    "payment",
]
ACTIVE_STATUSES = ("Booked", "Reserved", "Checked-In")


class ReservationService:
    """Manages hotel reservations with CSV persistence."""

    def __init__(self, room_service, data_file=DEFAULT_RESERVATIONS_FILE):
        self.room_service = room_service
        self.reservations = []
        self.csv = CsvHandler(data_file, RESERVATION_HEADERS)
        self.load()

    def load(self):
        """Load reservations from the CSV file and link each to its Room object."""
        self.reservations = []
        for row in self.csv.read_rows():
            room_number = str(row.get("room_number", "")).strip()
            room = self.room_service.find_room(room_number)
            if room is None:
                continue
            res_id = row.get("reservation_id") or row.get("booking_id")
            reservation = Reservation(
                reservation_id=res_id,
                guest_name=row["guest_name"],
                room=room,
                check_in=row["check_in"],
                check_out=row["check_out"],
                status=row.get("status", "Reserved"),
                payment=row.get("payment", "Unpaid"),
                customer_id=row.get("customer_id") or "",
            )
            self.reservations.append(reservation)

    def save(self):
        """Persist all reservation records to the CSV file."""
        records = [reservation.to_dict() for reservation in self.reservations]
        self.csv.write_rows(records)

    def has_active_reservation(self, room_number):
        """Return True if the room has an active (Reserved/Booked or Checked-In) reservation."""
        target = str(room_number).strip().lower()
        return any(
            r.room.room_number.lower() == target and r.status in ACTIVE_STATUSES
            for r in self.reservations
        )

    def has_active_customer_reservation(self, customer_id):
        """Return True if the customer has an active reservation."""
        target = str(customer_id).strip().upper()
        return any(
            r.customer_id == target and r.status in ACTIVE_STATUSES
            for r in self.reservations
        )

    def get_active_reserved_room_numbers(self):
        """Return lowercase room numbers that currently have a Reserved/Booked reservation."""
        return {
            r.room.room_number.lower()
            for r in self.reservations
            if r.status in ("Booked", "Reserved")
        }

    def has_conflict(self, room_number, check_in, check_out, ignore_number=None):
        target_room = str(room_number).strip().lower()
        ignore_id = str(ignore_number).strip().upper() if ignore_number else None
        for reservation in self.reservations:
            if ignore_id and reservation.number == ignore_id:
                continue
            if (
                reservation.room.room_number.lower() == target_room
                and reservation.overlaps(check_in, check_out)
            ):
                return True
        return False

    def generate_reservation_id(self, payment_service=None):
        """Return the first unused reservation ID across reservations and payments.

        Uses 3-digit format (R001-R999) and automatically expands to R1000+ if R001-R999
        are all taken (including when R999 already exists).
        """
        existing = {r.number for r in self.reservations}
        num = 1
        while True:
            candidate = f"R{num:03d}" if num <= 999 else f"R{num}"
            paid_exists = (
                payment_service is not None
                and payment_service.search_payment(candidate) is not None
            )
            if candidate not in existing and not paid_exists:
                return candidate
            num += 1

    def make_reservation(self, number, guest_name, room_number, check_in, check_out, customer_id=""):
        reservation_id = str(number).strip().upper()
        if any(r.number == reservation_id for r in self.reservations):
            raise ValueError(f"Reservation '{reservation_id}' already exists.")

        room = self.room_service.find_room(room_number)
        if room is None:
            raise KeyError(f"Room '{room_number}' does not exist.")

        has_checked_in = any(
            r.room.room_number.lower() == room.room_number.lower() and r.status == "Checked-In"
            for r in self.reservations
        )
        if not room.is_available and not has_checked_in:
            raise ValueError(f"Room '{room.room_number}' is currently unavailable.")

        if self.has_conflict(room.room_number, check_in, check_out):
            raise ValueError(f"No double reservation! Room '{room.room_number}' is already reserved.")

        reservation = Reservation(
            reservation_id=reservation_id,
            guest_name=guest_name,
            room=room,
            check_in=check_in,
            check_out=check_out,
            customer_id=customer_id,
        )
        self.reservations.append(reservation)
        self.save()
        return reservation

    def display_reservations_table(self, items):
        if not items:
            print("No reservation found.")
            return

        headers = [
            "Reservation ID",
            "Customer ID",
            "Guest Name",
            "Room",
            "Check-In",
            "Check-Out",
            "Nights",
            "Total Price",
            "Status",
            "Payment",
        ]
        rows = [
            [
                r.number,
                r.customer_id or "-",
                r.guest_name,
                r.room.room_number,
                r.check_in.strftime("%Y-%m-%d"),
                r.check_out.strftime("%Y-%m-%d"),
                str(r.nights()),
                f"${r.total_price():.2f}",
                r.status,
                r.payment,
            ]
            for r in items
        ]
        print_table(headers, rows, right_align=(6, 7))

    def display_reservations(self, items=None):
        records = self.reservations if items is None else items
        if not records:
            print("No reservation found.")
            return
        self.display_reservations_table(records)

    def search_reservations(self, keyword):
        kw = str(keyword).strip().lower()
        if not kw:
            return []
        return [
            r for r in self.reservations
            if kw == r.number.lower()
            or kw in r.guest_name.lower()
            or kw == r.room.room_number.lower()
            or kw == r.status.lower()
            or (r.customer_id and kw == r.customer_id.lower())
        ]

    def change_dates(self, number, new_in, new_out):
        reservation = self.find_by_number(number)
        if reservation.status in ("Cancelled", "Checked-Out"):
            raise ValueError(f"Cannot change dates for a {reservation.status} reservation.")
        if new_out <= new_in:
            raise ValueError("Check-out must be after check-in.")
        if self.has_conflict(
            reservation.room.room_number, new_in, new_out, ignore_number=reservation.number
        ):
            raise ValueError(
                f"Double reservation prevented: Room {reservation.room.room_number} is busy."
            )
        reservation.check_in = new_in
        reservation.check_out = new_out
        self.save()
        return reservation

    def cancel_reservation(self, number, payment_status=None):
        """Cancel a reservation only before check-in."""
        reservation = self.find_by_number(number)
        if reservation.status not in ("Booked", "Reserved"):
            if reservation.status == "Checked-In":
                raise ValueError("Cannot cancel reservation after check-in!")
            raise ValueError(f"Cannot cancel a {reservation.status} reservation.")
        reservation.status = "Cancelled"
        if payment_status is not None:
            reservation.payment = payment_status
        self.save()
        return reservation

    def remove_reservation(self, number):
        """Remove a reservation record (e.g., if direct payment is cancelled)."""
        reservation = self.find_by_number(number)
        self.reservations.remove(reservation)
        self.save()
        return reservation

    def delete_cancelled(self, cutoff_date):
        before = len(self.reservations)
        self.reservations = [
            r for r in self.reservations
            if not (r.status == "Cancelled" and r.check_out <= cutoff_date)
        ]
        deleted = before - len(self.reservations)
        if deleted > 0:
            self.save()
        return deleted

    def check_in(self, number):
        reservation = self.find_by_number(number)
        if reservation.status not in ("Booked", "Reserved"):
            raise ValueError(f"Cannot check in from status '{reservation.status}'.")
        if not reservation.room.is_available:
            raise ValueError(f"Room '{reservation.room.room_number}' is currently occupied.")
        reservation.status = "Checked-In"
        reservation.room.is_available = False
        self.save()
        self.room_service.save()
        return reservation

    def check_out(self, number):
        reservation = self.find_by_number(number)
        if reservation.status != "Checked-In":
            raise ValueError(f"Cannot check out from status '{reservation.status}'.")
        reservation.status = "Checked-Out"
        reservation.room.is_available = True
        self.save()
        self.room_service.save()
        return reservation

    def update_status(self, number, new_status):
        if new_status not in Reservation.VALID_STATUSES:
            raise ValueError(f"Status must be one of: {Reservation.VALID_STATUSES}")
        reservation = self.find_by_number(number)
        reservation.status = new_status
        self.save()
        return reservation

    def mark_paid(self, number):
        reservation = self.find_by_number(number)
        reservation.payment = "Paid"
        self.save()
        return reservation

    def find_by_number(self, number):
        target = str(number).strip().lower()
        for reservation in self.reservations:
            if reservation.number.lower() == target:
                return reservation
        raise KeyError(f"Reservation '{number}' not found.")

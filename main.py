from datetime import datetime
from math import isfinite

from models.room import StandardRoom, DeluxeRoom, SuiteRoom
from models.payment import CashPayment, CardPayment
from services.customer_service import CustomerService
from services.room_service import RoomService
from services.reservation_service import ReservationService
from services.payment_service import PaymentService


ROOM_MENU_CLASSES = {
    "1": StandardRoom,
    "2": DeluxeRoom,
    "3": SuiteRoom,
}

PAYMENT_MENU_CLASSES = {
    "1": CashPayment,
    "2": CardPayment,
}


class Hotel:
    """Main OOP Controller coordinating Customers, Rooms, Reservations, and Payments."""

    def __init__(self):
        self.customer_service = CustomerService()
        self.room_service = RoomService()
        self.reservation_service = ReservationService(self.room_service)
        self.payment_service = PaymentService()

    @staticmethod
    def _prompt(message):
        return input(f"\t\t{message}")

    @staticmethod
    def _parse_date(date_str):
        return datetime.strptime(date_str.strip(), "%Y-%m-%d")

    @classmethod
    def _ask_yes_no(cls, prompt, default=True):
        while True:
            answer = cls._prompt(prompt).strip().lower()
            if answer == "":
                return default
            if answer in ("y", "yes"):
                return True
            if answer in ("n", "no"):
                return False
            print("\t\tPlease enter 'y' or 'n'.")

    @classmethod
    def _ask_optional_yes_no(cls, prompt):
        while True:
            answer = cls._prompt(prompt).strip().lower()
            if answer == "":
                return None
            if answer in ("y", "yes"):
                return True
            if answer in ("n", "no"):
                return False
            print("\t\tPlease enter 'y', 'n', or press Enter to skip.")

    def customer_menu(self):
        while True:
            print("\n\t\t--- Customer Management ---")
            print("\t\t1. Register Customer")
            print("\t\t2. Display All Customers")
            print("\t\t3. Search Customer")
            print("\t\t4. Update Customer")
            print("\t\t5. Delete Customer")
            print("\t\t0. Back to Main Menu")
            choice = self._prompt("Choose: ").strip()

            try:
                if choice == "1":
                    name = self._prompt("Name: ")
                    id_card = self._prompt("ID Card (9-12 digits): ")
                    phone = self._prompt("Phone (0xxxxxxxxx) or Email/username123: ")
                    gender = self._prompt("Gender (Male/Female): ")
                    customer = self.customer_service.register_customer(
                        name, id_card, phone, gender
                    )
                    print("\t\tRegistered:", customer)

                elif choice == "2":
                    self.customer_service.display_all_customers()

                elif choice == "3":
                    results = self.customer_service.search_customers(
                        self._prompt("Keyword: ")
                    )
                    if results:
                        self.customer_service.display_customers_table(results)
                    else:
                        print("\t\tNo match found.")

                elif choice == "4":
                    if self.customer_service.count() == 0:
                        print("\t\tNo customers registered yet.")
                        continue
                    self.customer_service.display_all_customers()
                    cid = self._prompt("Customer ID: ")
                    print("\t\tLeave blank to keep current value.")
                    updated = self.customer_service.update_customer(
                        cid,
                        name=self._prompt("New Name: ") or None,
                        id_card=self._prompt("New ID Card: ") or None,
                        phone=self._prompt("New Phone or Email/username123: ") or None,
                        gender=self._prompt("New Gender: ") or None,
                    )
                    print("\t\tUpdated:", updated)

                elif choice == "5":
                    if self.customer_service.count() == 0:
                        print("\t\tNo customers registered yet.")
                        continue
                    self.customer_service.display_all_customers()
                    cid = self._prompt("Customer ID: ")
                    if self.reservation_service.has_active_customer_reservation(cid):
                        print(
                            f"\t\tCannot delete customer {cid.strip().upper()}: "
                            "customer has an active reservation until checkout."
                        )
                        continue
                    print("\t\tDeleted:", self.customer_service.delete_customer(cid))

                elif choice == "0":
                    break
                else:
                    print("\t\tInvalid option.")
            except ValueError as e:
                print(f"\t\tError: {e}")

    def room_menu(self):
        while True:
            print("\n\t\t--- Room Management ---")
            print("\t\t1. Add Room")
            print("\t\t2. Display All Rooms")
            print("\t\t3. Update Room")
            print("\t\t4. Delete Room")
            print("\t\t5. Check Available Rooms")
            print("\t\t6. Sort Rooms by Price")
            print("\t\t0. Back to Main Menu")
            choice = self._prompt("Choose: ").strip()

            try:
                reserved_rooms = self.reservation_service.get_active_reserved_room_numbers()

                if choice == "1":
                    print("\t\tTypes: 1. Standard  2. Deluxe  3. Suite")
                    rtype = self._prompt("Select type (1-3): ").strip()
                    room_cls = ROOM_MENU_CLASSES.get(rtype)
                    if room_cls is None:
                        print("\t\tInvalid room type.")
                        continue

                    rnum = self._prompt("Room number: ").strip()
                    if not rnum:
                        print("\t\tRoom number cannot be empty.")
                        continue
                    if self.room_service.is_duplicate_room(rnum):
                        existing = self.room_service.find_room(rnum)
                        print(
                            f"\t\tRoom {rnum} already exists ({existing.get_room_type()}). "
                            "Duplicate room ID is not allowed."
                        )
                        continue

                    price = float(self._prompt("Price per night: "))
                    is_available = self._ask_yes_no(
                        "Is it available? (y/n, default y): ", default=True
                    )
                    room = room_cls(rnum, price, is_available=is_available)
                    self.room_service.add_room(room)

                elif choice == "2":
                    self.room_service.display_all_rooms(reserved_rooms=reserved_rooms)

                elif choice == "3":
                    if not self.room_service.rooms:
                        print("\t\tNo rooms in the system.")
                        continue
                    self.room_service.display_all_rooms(reserved_rooms=reserved_rooms)
                    rnum = self._prompt("Room number: ").strip()
                    if self.room_service.find_room(rnum) is None:
                        print(f"\t\tRoom {rnum} not found.")
                        continue
                    if self.reservation_service.has_active_reservation(rnum):
                        print(
                            f"\t\tCannot update Room {rnum}: room has an active reservation "
                            "until the customer checks out."
                        )
                        continue

                    price_str = self._prompt("New price (Enter to skip): ").strip()
                    new_avail = self._ask_optional_yes_no(
                        "Available? (y/n, Enter to skip): "
                    )
                    beds_str = self._prompt("New beds (Enter to skip): ").strip()

                    new_price = float(price_str) if price_str else None
                    new_beds = int(beds_str) if beds_str else None

                    self.room_service.update_room(rnum, new_price, new_avail, new_beds)

                elif choice == "4":
                    if not self.room_service.rooms:
                        print("\t\tNo rooms in the system.")
                        continue
                    self.room_service.display_all_rooms(reserved_rooms=reserved_rooms)
                    rnum = self._prompt("Room number: ").strip()
                    if self.reservation_service.has_active_reservation(rnum):
                        print(
                            f"\t\tCannot delete Room {rnum}: room has an active reservation "
                            "until the customer checks out."
                        )
                        continue
                    self.room_service.delete_room(rnum)

                elif choice == "5":
                    avail_rooms = self.room_service.check_availability(
                        reserved_rooms=reserved_rooms
                    )
                    self.room_service.display_rooms_table(
                        avail_rooms, reserved_rooms=reserved_rooms
                    )

                elif choice == "6":
                    desc = self._prompt("High to low? (y/n): ").strip().lower() == "y"
                    sorted_rooms = self.room_service.sort_rooms_by_price(descending=desc)
                    self.room_service.display_rooms_table(
                        sorted_rooms, reserved_rooms=reserved_rooms
                    )

                elif choice == "0":
                    break
                else:
                    print("\t\tInvalid option.")
            except ValueError as e:
                print(f"\t\tError: {e}")

    def reservation_menu(self):
        while True:
            print("\n\t\t--- Reservation Management ---")
            print("\t\t1. Make Reservation")
            print("\t\t2. Display All Reservations")
            print("\t\t3. Search Reservations")
            print("\t\t4. Change Reservation Dates")
            print("\t\t5. Check-In")
            print("\t\t6. Check-Out")
            print("\t\t7. Cancel & Refund Reservation")
            print("\t\t0. Back to Main Menu")
            choice = self._prompt("Choose: ").strip()

            try:
                if choice == "1":
                    if self.customer_service.count() == 0:
                        print("\t\tNo customers registered yet. Please register a customer first.")
                        continue
                    if not self.room_service.rooms:
                        print("\t\tNo rooms in the system. Please add a room first.")
                        continue

                    self.customer_service.display_all_customers()
                    for i in range (1, 999):
                        res_num = f"R{i:03d}"
                        i += 1  #######this code changed3
                    if not res_num:
                        print("\t\tReservation ID cannot be empty.")
                        continue
                    if self.payment_service.is_paid(res_num) or self.payment_service.search_payment(res_num):
                        print(f"\t\tReservation/Payment ID '{res_num.upper()}' already exists.")
                        continue

                    cust_id = self._prompt("Customer ID (e.g., C001): ").strip()
                    customer = self.customer_service.get_customer(cust_id)
                    if not customer:
                        print("\t\tCustomer not found! Please register the customer first.")
                        continue

                    reserved_rooms = self.reservation_service.get_active_reserved_room_numbers()
                    self.room_service.display_all_rooms(reserved_rooms=reserved_rooms)
                    room_num = self._prompt("Room Number: ").strip()
                    check_in = self._parse_date(self._prompt("Check-in (YYYY-MM-DD): "))
                    check_out = self._parse_date(self._prompt("Check-out (YYYY-MM-DD): "))

                    reservation = self.reservation_service.make_reservation(
                        res_num,
                        customer.name,
                        room_num,
                        check_in,
                        check_out,
                        customer_id=customer.customer_id,
                    )
                    print("\t\tReservation created:", reservation)
                    if not self._process_reservation_payment(reservation):
                        self.reservation_service.remove_reservation(reservation.number)
                        print("\t\tPayment cancelled. Reservation was not completed.")

                elif choice == "2":
                    self.reservation_service.display_reservations()

                elif choice == "3":
                    results = self.reservation_service.search_reservations(
                        self._prompt("Keyword: ")
                    )
                    self.reservation_service.display_reservations(results)

                elif choice == "4":
                    if not self.reservation_service.reservations:
                        print("\t\tNo reservation found.")
                        continue
                    self.reservation_service.display_reservations()
                    res_num = self._prompt("Reservation ID: ").strip()
                    reservation = self.reservation_service.find_by_number(res_num)
                    old_in = reservation.check_in
                    old_out = reservation.check_out

                    new_in = self._parse_date(self._prompt("New Check-in (YYYY-MM-DD): "))
                    new_out = self._parse_date(self._prompt("New Check-out (YYYY-MM-DD): "))
                    updated = self.reservation_service.change_dates(res_num, new_in, new_out)
                    self._handle_date_change_payment(updated, old_in, old_out)

                elif choice == "5":
                    if not self.reservation_service.reservations:
                        print("\t\tNo reservation found.")
                        continue
                    self.reservation_service.display_reservations()
                    res_num = self._prompt("Reservation ID: ").strip()
                    reservation = self.reservation_service.check_in(res_num)
                    print("\t\tChecked-In:", reservation)

                elif choice == "6":
                    if not self.reservation_service.reservations:
                        print("\t\tNo reservation found.")
                        continue
                    self.reservation_service.display_reservations()
                    res_num = self._prompt("Reservation ID: ").strip()
                    reservation = self.reservation_service.check_out(res_num)
                    print("\t\tChecked-Out:", reservation)

                elif choice == "7":
                    if not self.reservation_service.reservations:
                        print("\t\tNo reservation found.")
                        continue
                    self.reservation_service.display_reservations()
                    res_num = self._prompt("Reservation ID: ").strip()
                    reservation = self.reservation_service.find_by_number(res_num)

                    if reservation.status not in ("Booked", "Reserved"):
                        if reservation.status == "Checked-In":
                            raise ValueError("Cannot cancel reservation after check-in!")
                        raise ValueError(f"Cannot cancel a {reservation.status} reservation.")

                    if self.payment_service.is_paid(reservation.number):
                        existing_payment = self.payment_service.find_by_reservation(reservation.number)
                        paid_amount = existing_payment.amount_paid
                        fee = round(paid_amount * 0.10, 2)
                        refund_amount = round(paid_amount - fee, 2)

                        print("\n\t\t--- Cancel & Refund Summary ---")
                        print(f"\t\tReservation ID        : {reservation.number}")
                        print(f"\t\tTotal Paid            : ${paid_amount:.2f}")
                        print(f"\t\tCancellation Fee (10%): ${fee:.2f}")
                        print(f"\t\tRefund to Customer    : ${refund_amount:.2f}")

                        if not self._ask_yes_no("Confirm cancel and refund? (y/n): ", default=False):
                            print("\t\tCancellation aborted.")
                            continue

                        cancelled = self.reservation_service.cancel_reservation(
                            reservation.number, payment_status="Refunded"
                        )
                        payment, fee, refund_amount = self.payment_service.refund_payment(
                            reservation.number, fee_rate=0.10
                        )
                        payment.display_receipt()
                        print(
                            f"\t\tCancelled & Refunded ${refund_amount:.2f} "
                            f"(10% fee kept: ${fee:.2f}):",
                            cancelled,
                        )
                    else:
                        if not self._ask_yes_no("Confirm cancel reservation? (y/n): ", default=False):
                            print("\t\tCancellation aborted.")
                            continue
                        cancelled = self.reservation_service.cancel_reservation(reservation.number)
                        print("\t\tCancelled:", cancelled)

                elif choice == "0":
                    break
                else:
                    print("\t\tInvalid option.")
            except (ValueError, KeyError) as e:
                print(f"\t\tError: {e}")

    def _process_reservation_payment(self, reservation):
        """Prompt the user to pay for a newly created reservation directly using the matching ID."""
        if self.payment_service.is_paid(reservation.number):
            print("\t\tThis reservation is already paid!")
            return True

        pay_id = reservation.number
        check_in_str = reservation.check_in.strftime("%Y-%m-%d")
        check_out_str = reservation.check_out.strftime("%Y-%m-%d")

        print("\n\t\t--- Reservation Payment ---")
        print(f"\t\tReservation / Payment ID : {pay_id}")
        print(f"\t\tCustomer                 : {reservation.guest_name}")
        print(f"\t\tRoom                     : {reservation.room.room_number}")
        print(f"\t\tTotal Amount Due         : ${reservation.total_price():.2f}")

        while True:
            try:
                print("\t\tPayment Method: \n\t\t1. Cash  \n\t\t2. Card  \n\t\t0. Cancel Reservation")
                method = self._prompt("Choose method (1-2, or 0 to cancel): ").strip()
                if method == "0":
                    return False

                payment_cls = PAYMENT_MENU_CLASSES.get(method)
                if payment_cls is None:
                    print("\t\tInvalid payment method.")
                    continue

                payment = payment_cls(
                    pay_id,
                    reservation.number,
                    reservation.guest_name,
                    reservation.room.room_number,
                    check_in_str,
                    check_out_str,
                    reservation.room.price,
                )

                amount = float(self._prompt("Enter payment amount: $"))
                self.payment_service.make_payment(payment, amount)
                self.reservation_service.mark_paid(reservation.number)
                payment.display_receipt()
                return True
            except ValueError as e:
                print(f"\t\tError: {e}")
                print("\t\tPlease try again.")

    def _handle_date_change_payment(self, reservation, old_in, old_out):
        """Handle payment differences when reservation dates are changed."""
        if not self.payment_service.is_paid(reservation.number):
            print("\t\tUpdated:", reservation)
            return

        existing_payment = self.payment_service.find_by_reservation(reservation.number)
        old_nights = (old_out - old_in).days
        already_paid = (
            existing_payment.amount_paid
            if existing_payment is not None
            else reservation.room.calculate_total(old_nights)
        )
        new_total = reservation.total_price()
        diff = round(new_total - already_paid, 2)

        if diff == 0:
            self.payment_service.update_payment_dates(
                reservation.number, reservation.check_in, reservation.check_out, additional_paid=0.0
            )
            print(
                f"\t\tTotal cost (${new_total:.2f}) is equal to your previous payment. "
                "No extra payment needed."
            )
            print("\t\tUpdated:", reservation)
            return

        if diff < 0:
            self._refund_date_change(reservation, old_in, old_out, already_paid, new_total)
            return

        print("\n\t\t--- Additional Payment Required ---")
        print("\t\tAlert: Extended stay requires additional payment!")
        print(f"\t\tPrevious Paid : ${already_paid:.2f}")
        print(f"\t\tNew Total     : ${new_total:.2f}")
        print(f"\t\tAmount Due    : ${diff:.2f}")

        while True:
            try:
                print("\t\tPayment Method: 1. Cash  2. Card  0. Cancel Date Change")
                method = self._prompt("Choose method (1-2, or 0 to cancel): ").strip()
                if method == "0":
                    reservation.check_in = old_in
                    reservation.check_out = old_out
                    self.reservation_service.save()
                    print("\t\tDate change cancelled. Previous dates restored.")
                    return

                if method not in PAYMENT_MENU_CLASSES:
                    print("\t\tInvalid payment method.")
                    continue

                amount = float(self._prompt("Enter additional payment amount: $"))
                if not isfinite(amount) or amount <= 0:
                    raise ValueError("Invalid payment amount!")

                if method == "1":
                    if amount < diff:
                        raise ValueError("Insufficient payment!")
                    change = amount - diff
                    print("\n\t\tCash payment successful!")
                    print(f"\t\tCash received: ${amount:.2f}")
                    print(f"\t\tChange       : ${change:.2f}")
                else:
                    if round(amount, 2) != diff:
                        raise ValueError("Card payment must match the additional amount due!")
                    print("\n\t\tCard payment successful!")

                updated_payment = self.payment_service.update_payment_dates(
                    reservation.number,
                    reservation.check_in,
                    reservation.check_out,
                    additional_paid=diff,
                )
                if updated_payment:
                    updated_payment.display_receipt()
                print("\t\tUpdated:", reservation)
                return
            except ValueError as e:
                print(f"\t\tError: {e}")
                print("\t\tPlease try again.")

    def _refund_date_change(self, reservation, old_in, old_out, already_paid, new_total):
        """Refund unused nights with no fee when a paid reservation is shortened."""
        old_nights = (old_out - old_in).days
        new_nights = reservation.nights()
        unused_nights = max(0, old_nights - new_nights)
        refund_amount = round(already_paid - new_total, 2)

        print("\n\t\t--- Date Change Refund Summary (No Fee) ---")
        print(f"\t\tReservation ID     : {reservation.number}")
        print(
            f"\t\tPrevious Stay      : {old_in.strftime('%Y-%m-%d')} to "
            f"{old_out.strftime('%Y-%m-%d')} ({old_nights} night(s))"
        )
        print(
            f"\t\tNew Stay           : {reservation.check_in.strftime('%Y-%m-%d')} to "
            f"{reservation.check_out.strftime('%Y-%m-%d')} ({new_nights} night(s))"
        )
        print(f"\t\tUnused Nights      : {unused_nights}")
        print(f"\t\tPrevious Paid      : ${already_paid:.2f}")
        print(f"\t\tNew Total          : ${new_total:.2f}")
        print("\t\tRefund Fee (0%)    : $0.00 (No fee)")
        print(f"\t\tRefund to Customer : ${refund_amount:.2f}")

        if not self._ask_yes_no("Confirm date change and refund? (y/n): ", default=False):
            reservation.check_in = old_in
            reservation.check_out = old_out
            self.reservation_service.save()
            print("\t\tDate change cancelled. Previous dates restored.")
            return

        updated_payment, refunded = self.payment_service.refund_for_date_change(
            reservation.number, reservation.check_in, reservation.check_out
        )
        updated_payment.display_receipt()
        print(
            f"\t\tDates updated! Refunded ${refunded:.2f} for {unused_nights} unused night(s) "
            "(0% fee)."
        )
        print("\t\tUpdated:", reservation)

    def payment_menu(self):
        while True:
            print("\n\t\t--- Payment Records ---")
            print("\t\t1. Display All Payments")
            print("\t\t2. Search Payment by ID")
            print("\t\t0. Back to Main Menu")
            choice = self._prompt("Choose: ").strip()

            if choice == "1":
                self.payment_service.display_payments()

            elif choice == "2":
                pay_id = self._prompt("Enter Payment / Reservation ID: ").strip()
                payment = self.payment_service.search_payment(pay_id)
                if payment:
                    payment.display_receipt()
                else:
                    print("\t\tPayment not found.")

            elif choice == "0":
                break
            else:
                print("\t\tInvalid option.")

    def run(self):
        while True:
            print("\n\t\t========================================")
            print("\t\t       HOTEL MANAGEMENT SYSTEM")
            print("\t\t========================================")
            print("\t\t1. Customer Management")
            print("\t\t2. Room Management")
            print("\t\t3. Reservation Management")
            print("\t\t4. Show Payments")
            print("\t\t0. Exit")
            print("\t\t========================================")

            choice = self._prompt("Select a module: ").strip()

            if choice == "1":
                self.customer_menu()
            elif choice == "2":
                self.room_menu()
            elif choice == "3":
                self.reservation_menu()
            elif choice == "4":
                self.payment_menu()
            elif choice == "0":
                print("\t\tExiting Hotel Management System. Goodbye!")
                break
            else:
                print("\t\tInvalid choice. Please try again.")


if __name__ == "__main__":
    app = Hotel()
    app.run()

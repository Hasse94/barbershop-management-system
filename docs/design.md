# Domain Design

## AppointmentStatus (Enum)
- Values: SCHEDULED, COMPLETED, CANCELLED, NO_SHOW

## Service
- Attributes: id, name, price, duration_minutes, is_active
- Methods: update_price(new_price), deactivate()
- Private: _price (never negative), _is_active

## Barber
- Attributes: id, name, phone, is_active
- Methods: deactivate(), activate()
- Private: _is_active (only changes through methods)
- Note: does NOT store its own appointment list (the database is the single source of truth)

## Customer
- Attributes: id, name, phone, email
- Methods: update_contact(phone, email)
- Private: _phone, _email (validated inside update_contact)

## AppointmentItem
- Attributes: service, price, duration_minutes
- Purpose: a snapshot of the service's price and duration at booking time
- Belongs to: one Appointment

## Appointment
- Attributes: id, customer, barber, items, start_time, status, tip
- Calculated: end_time, total_price, total_duration (only end_time is also stored in the database)
- Methods: complete(tip), cancel(), mark_no_show()
- Private: _status, _tip, _items
- Rules:
  - Status can only change from SCHEDULED; final states never change
  - Tip can only be added when completing, and must be >= 0
- Contains: Customer, Barber, list of AppointmentItems (composition)

## BookingService
- Replaced the in-memory BarberShop class from Phase 1
- Methods: book(), availability(), get(), page_for_barber(), complete(tip), cancel(), mark_no_show()
- Booking rules: barber and services must be active, no time in the past, inside the barber's working hours, no overlap with the barber's other appointments
- Loads and saves through the repositories. Earnings are calculated in `reports.py`.

from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
import random

app = Flask(__name__)
app.secret_key = "hotel_booking_secret"

DATABASE = "hotel.db"


# ---------------- DATABASE CONNECTION ----------------

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# ---------------- CREATE DATABASE ----------------

def init_db():

    conn = get_db()

    # Create rooms table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS rooms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_number TEXT UNIQUE NOT NULL,
            room_type TEXT NOT NULL,
            price REAL NOT NULL,
            capacity INTEGER NOT NULL,
            facilities TEXT
        )
    """)

    # Create bookings table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_id TEXT UNIQUE NOT NULL,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            room_number TEXT NOT NULL,
            room_type TEXT NOT NULL,
            checkin TEXT NOT NULL,
            checkout TEXT NOT NULL,
            guests INTEGER NOT NULL
        )
    """)

    # Check whether rooms already exist
    count = conn.execute(
        "SELECT COUNT(*) FROM rooms"
    ).fetchone()[0]

    if count == 0:

        rooms = [
            ("101", "Single", 1500, 1,
             "Wi-Fi, TV, Breakfast"),

            ("102", "Single", 1500, 1,
             "Wi-Fi, TV, Breakfast"),

            ("201", "Double", 2500, 2,
             "Wi-Fi, TV, AC, Breakfast"),

            ("202", "Double", 2500, 2,
             "Wi-Fi, TV, AC, Breakfast"),

            ("301", "Deluxe", 3500, 3,
             "Wi-Fi, TV, AC, Mini Bar"),

            ("302", "Deluxe", 3500, 3,
             "Wi-Fi, TV, AC, Mini Bar"),

            ("401", "Suite", 5000, 4,
             "Wi-Fi, TV, AC, Kitchen, Breakfast")
        ]

        conn.executemany("""
            INSERT INTO rooms
            (room_number, room_type, price, capacity, facilities)
            VALUES (?, ?, ?, ?, ?)
        """, rooms)

    conn.commit()
    conn.close()


# ---------------- HOME ----------------

@app.route("/")
def index():

    return render_template("index.html")


# ---------------- ROOMS ----------------

@app.route("/rooms")
def rooms():

    room_type = request.args.get("room_type", "")

    conn = get_db()

    if room_type:

        rooms = conn.execute("""
            SELECT *
            FROM rooms
            WHERE room_type = ?
        """, (room_type,)).fetchall()

    else:

        rooms = conn.execute("""
            SELECT *
            FROM rooms
        """).fetchall()

    conn.close()

    return render_template(
        "rooms.html",
        rooms=rooms
    )


# ---------------- BOOKING PAGE ----------------

@app.route("/book/<room_number>")
def booking(room_number):

    conn = get_db()

    room = conn.execute("""
        SELECT *
        FROM rooms
        WHERE room_number = ?
    """, (room_number,)).fetchone()

    conn.close()

    if room is None:

        flash("Room not found!", "error")

        return redirect(url_for("rooms"))

    return render_template(
        "booking.html",
        room=room
    )


# ---------------- SAVE BOOKING ----------------

@app.route("/book", methods=["POST"])
def create_booking():

    # Get form data
    name = request.form.get("name")
    phone = request.form.get("phone")
    room_number = request.form.get("room_number")
    room_type = request.form.get("room_type")
    checkin = request.form.get("checkin")
    checkout = request.form.get("checkout")
    guests = request.form.get("guests")

    # Check empty fields
    if not all([
        name,
        phone,
        room_number,
        room_type,
        checkin,
        checkout,
        guests
    ]):

        flash(
            "Please fill all the fields!",
            "error"
        )

        return redirect(
            url_for(
                "booking",
                room_number=room_number
            )
        )

    # Check dates
    if checkout <= checkin:

        flash(
            "Check-out date must be after check-in date!",
            "error"
        )

        return redirect(
            url_for(
                "booking",
                room_number=room_number
            )
        )

    conn = get_db()

    # Check room
    room = conn.execute("""
        SELECT *
        FROM rooms
        WHERE room_number = ?
    """, (room_number,)).fetchone()

    if room is None:

        conn.close()

        flash(
            "Selected room does not exist!",
            "error"
        )

        return redirect(url_for("rooms"))

    # Check guest capacity
    if int(guests) > room["capacity"]:

        conn.close()

        flash(
            "Number of guests exceeds room capacity!",
            "error"
        )

        return redirect(
            url_for(
                "booking",
                room_number=room_number
            )
        )

    # Check existing booking
    existing = conn.execute("""
        SELECT *
        FROM bookings
        WHERE room_number = ?
        AND checkin < ?
        AND checkout > ?
    """, (
        room_number,
        checkout,
        checkin
    )).fetchone()

    if existing:

        conn.close()

        flash(
            "Sorry! This room is already booked for these dates.",
            "error"
        )

        return redirect(
            url_for(
                "booking",
                room_number=room_number
            )
        )

    # Generate booking ID
    booking_id = "HB" + str(
        random.randint(10000, 99999)
    )

    # Make sure ID is unique
    while conn.execute(
        "SELECT * FROM bookings WHERE booking_id = ?",
        (booking_id,)
    ).fetchone():

        booking_id = "HB" + str(
            random.randint(10000, 99999)
        )

    # INSERT BOOKING
    conn.execute("""
        INSERT INTO bookings
        (
            booking_id,
            customer_name,
            phone,
            room_number,
            room_type,
            checkin,
            checkout,
            guests
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        booking_id,
        name,
        phone,
        room_number,
        room_type,
        checkin,
        checkout,
        int(guests)
    ))

    conn.commit()
    conn.close()

    # Go to confirmation
    return redirect(
        url_for(
            "confirmation",
            booking_id=booking_id
        )
    )


# ---------------- CONFIRMATION ----------------

@app.route("/confirmation/<booking_id>")
def confirmation(booking_id):

    conn = get_db()

    booking = conn.execute("""
        SELECT *
        FROM bookings
        WHERE booking_id = ?
    """, (booking_id,)).fetchone()

    conn.close()

    if booking is None:

        return "Booking not found!"

    return render_template(
        "confirmation.html",
        booking=booking
    )


# ---------------- CANCEL PAGE ----------------

@app.route("/cancel")
def cancel():

    return render_template("cancel.html")


# ---------------- CANCEL BOOKING ----------------

@app.route("/cancel-booking", methods=["POST"])
def cancel_booking():

    booking_id = request.form.get("booking_id")

    conn = get_db()

    booking = conn.execute("""
        SELECT *
        FROM bookings
        WHERE booking_id = ?
    """, (booking_id,)).fetchone()

    if booking is None:

        conn.close()

        flash(
            "Booking ID not found!",
            "error"
        )

        return redirect(url_for("cancel"))

    conn.execute("""
        DELETE FROM bookings
        WHERE booking_id = ?
    """, (booking_id,))

    conn.commit()
    conn.close()

    flash(
        "Booking cancelled successfully!",
        "success"
    )

    return redirect(url_for("cancel"))


# ---------------- ADMIN ----------------

@app.route("/admin")
def admin():

    conn = get_db()

    bookings = conn.execute("""
        SELECT *
        FROM bookings
        ORDER BY id DESC
    """).fetchall()

    total_rooms = conn.execute("""
        SELECT COUNT(*)
        FROM rooms
    """).fetchone()[0]

    booked_rooms = conn.execute("""
        SELECT COUNT(DISTINCT room_number)
        FROM bookings
    """).fetchone()[0]

    available_rooms = total_rooms - booked_rooms

    conn.close()

    return render_template(
        "admin.html",
        bookings=bookings,
        total_rooms=total_rooms,
        booked_rooms=booked_rooms,
        available_rooms=available_rooms
    )


# ---------------- START APPLICATION ----------------

if __name__ == "__main__":

    init_db()

    app.run(debug=True)
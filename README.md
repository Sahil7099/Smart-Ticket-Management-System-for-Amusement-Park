# 🎢 FunWorld – Smart Amusement Park Ticket System

A full-stack ticket management system with a Python (Flask) + MySQL backend and a vanilla HTML/CSS/JS frontend.

---

## 📁 Project Structure

```
amusement_park/
├── app.py                  ← Flask backend (run this)
├── database.sql            ← MySQL schema + seed data (run this first)
├── requirements.txt        ← Python dependencies
├── .env                     ← Your email credentials (copy from _env / .env.example)
└── templates/
    └── index.html          ← Frontend UI
```

---

## ⚡ Quick Start (VS Code)

### 1. Set up the database
Run `database.sql` against your local MySQL server (e.g. via MySQL Workbench, the `mysql` CLI, or phpMyAdmin). It creates the `amusementpark` database and seeds the ticket types and rides.

### 2. Configure the backend
Open `app.py` and set your MySQL password in `DB_CONFIG`.

Copy `_env` to `.env` in the same folder as `app.py` and fill in your own Gmail address + [App Password](https://myaccount.google.com/apppasswords) so booking confirmation emails can be sent. If you skip this step, booking still works — emails are just skipped.

> ⚠️ **Never commit your `.env` file or a `_env`/`.env.example` containing real credentials to a public repo.** Treat your SMTP App Password and Gemini API key like passwords.

Optionally, set a `GEMINI_API_KEY` environment variable to power the AI Crowd Forecast page (a free key is available at [aistudio.google.com](https://aistudio.google.com/app/apikey)).

### 3. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the server
```bash
python app.py
```

### 5. Open in browser
Visit: **http://127.0.0.1:5000**

---

## 🎟️ Features

| Feature | Description |
|---|---|
| **Dashboard** | Live stats — tickets sold today, check-ins today, most popular ticket type, daily visitor trend chart |
| **Book Ticket** | 5 ticket types, optional parking slot booking, QR code generated instantly, **copy ticket ID** button, email confirmation |
| **All Tickets** | Search, filter, view status, copy any ticket ID with one click |
| **Check-in** | Look up a ticket by ID and check the visitor in — **only allowed on the ticket's exact visit date**, not before or after |
| **Rides Status** | View & toggle ride status (Open / Closed / Maintenance) |
| **AI Crowd Forecast** | Gemini-powered analysis of booking data to predict busy/quiet days |

> 💡 Total revenue is intentionally **not** shown anywhere on the dashboard — only operational stats (tickets sold, check-ins, popularity) are surfaced.

### Ticket Types
- 🧒 Child (₹599) · 🎢 Adult (₹999) · 👴 Senior (₹699)
- 👨‍👩‍👧‍👦 Family Pack 2+2 (₹2,999) · ⭐ VIP Pass (₹3,999)

### Parking (optional add-on at booking)
- 🅿️ 3 zones (A/B/C) × 24 slots each
- Fees: 🏍️ Bike ₹20 · 🚗 Car ₹50 · 🚌 Bus/Van ₹100

---

## 🔌 REST API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/ticket-types` | All ticket categories |
| POST | `/api/book` | Book a new ticket (+ optional parking) |
| GET | `/api/parking/availability?date=&zone=` | Booked slots for a date + zone |
| GET | `/api/tickets` | All tickets, newest first |
| POST | `/api/checkin` | Check in a ticket by ID — rejected if the ticket is cancelled, already used, or it isn't the ticket's visit date |
| GET | `/api/stats` | Dashboard stats: tickets sold today, check-ins, most popular type, daily visitor trend |
| GET | `/api/rides` | Ride list & status |
| PATCH | `/api/rides/<id>` | Update a ride's status / wait time |
| GET | `/api/forecast` | AI-generated crowd forecast (busy/quiet days) |

---

## 🛠️ Tech Stack
- **Backend**: Python 3 · Flask · MySQL (`mysql-connector-python`) · qrcode · smtplib
- **Frontend**: Vanilla HTML/CSS/JS + Chart.js (no framework needed)
- **Database**: MySQL, schema + seed data in `database.sql` (8 rides, 5 ticket types)
- **AI**: Google Gemini (free tier) for the Crowd Forecast page
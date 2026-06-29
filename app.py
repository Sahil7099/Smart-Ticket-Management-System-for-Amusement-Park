from flask import Flask, render_template, request, jsonify
import mysql.connector
import uuid, qrcode, io, base64
from datetime import datetime, date
import json, urllib.request, os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
from dotenv import load_dotenv

# ── Load .env file (if present) so SMTP/Gemini creds don't need to be
#    set manually in the terminal every time the server starts ──────
load_dotenv()

app = Flask(__name__)

# ── DB Config ─────────────────────────────────────────────
DB_CONFIG = {
    "host":      "localhost",
    "user":      "root",
    "password":  "Sahil@2006",           # ← your MySQL password
    "database":  "amusementpark",
    "charset":   "utf8mb4",               # ✅ emoji fix
    "collation": "utf8mb4_unicode_ci"     # ✅ emoji fix
}

# ── FREE Gemini API Key ───────────────────────────────────
# 🆓 Get free key: https://aistudio.google.com/app/apikey
# Then run: set GEMINI_API_KEY=your_key   (Windows)
#       or: export GEMINI_API_KEY=your_key (Mac/Linux)
GEMINI_API_KEY = os.environ.get(
    "GEMINI_API_KEY", "AIzaSyDI_8t1Xo3NLa32tGabWyl8aGP40LW2zdk"
)

# ── 📧 Email (SMTP) Config ────────────────────────────────
# Sends the visitor a confirmation email with their QR ticket attached.
# Works out of the box with Gmail:
#   1. Turn on 2-Step Verification on the Gmail account
#   2. Create an App Password: https://myaccount.google.com/apppasswords
#   3. Set these env vars before running the server:
#        set SMTP_USER=youraddress@gmail.com        (Windows)
#        set SMTP_PASS=your16characterapppassword
#        export SMTP_USER=youraddress@gmail.com     (Mac/Linux)
#        export SMTP_PASS=your16characterapppassword
# If SMTP_USER / SMTP_PASS aren't set, booking still works fine —
# the email step is just skipped and the API returns "email_sent": false.
SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASS = os.environ.get("SMTP_PASS", "")
FROM_NAME = os.environ.get("SMTP_FROM_NAME", "FunWorld Tickets")

if SMTP_USER and SMTP_PASS:
    print(f"✅ Email configured — sending as {SMTP_USER}")
else:
    print("⚠️  Email NOT configured — create a .env file with "
          "SMTP_USER and SMTP_PASS (see .env.example).")

# ── 🅿️ Parking Config ─────────────────────────────────────
PARKING_ZONES   = ["A", "B", "C"]
SLOTS_PER_ZONE  = 24
VEHICLE_FEES    = {"Bike": 20, "Car": 50, "Bus": 100}


def get_db():
    return mysql.connector.connect(**DB_CONFIG)


# ── Email helper ───────────────────────────────────────────
def send_ticket_email(to_email, name, ticket_id, ticket_type, quantity,
                       visit_date, total_price, qr_b64, parking=None):
    """Sends the booking confirmation + QR code to the visitor's email.
    Returns True if sent, False if skipped/failed (booking is never
    blocked by an email failure)."""
    if not SMTP_USER or not SMTP_PASS:
        print("ℹ️  SMTP_USER/SMTP_PASS not set — skipping confirmation email.")
        return False
    try:
        msg = MIMEMultipart("related")
        msg["Subject"] = f"🎟️ Your FunWorld Ticket — {ticket_id}"
        msg["From"] = f"{FROM_NAME} <{SMTP_USER}>"
        msg["To"] = to_email

        parking_row = ""
        if parking and parking.get("zone"):
            parking_row = f"""
              <tr><td style="padding:6px 0;color:#5b6b7a">Parking</td>
                  <td style="padding:6px 0;text-align:right;font-weight:700">
                    Zone {parking['zone']} · Slot {parking['slot_number']} ·
                    {parking.get('vehicle_type','-')} ({parking.get('vehicle_number','-')})
                  </td></tr>"""

        html = f"""
        <div style="font-family:'Nunito',Arial,sans-serif;background:#EAF7FD;padding:28px 16px">
          <div style="max-width:480px;margin:0 auto;background:#fff;border-radius:24px;
                      overflow:hidden;box-shadow:0 10px 30px rgba(20,80,120,0.12)">
            <div style="background:linear-gradient(135deg,#1FB6E8,#2BC48A);padding:26px 28px;color:#fff">
              <div style="font-size:22px;font-weight:800">🎡 FunWorld</div>
              <div style="font-size:14px;opacity:.92;margin-top:4px">Your ticket is confirmed!</div>
            </div>
            <div style="padding:26px 28px">
              <p style="margin:0 0 18px;color:#0F2B3D;font-size:15px">
                Hi {name}, thanks for booking with us — see you at the park! 🎢
              </p>
              <div style="text-align:center;margin-bottom:18px">
                <img src="cid:qrcode" width="160" height="160" style="border:8px solid #EAF7FD;border-radius:16px">
                <div style="margin-top:10px;font-family:monospace;font-size:18px;
                            letter-spacing:3px;font-weight:800;color:#0F2B3D">{ticket_id}</div>
              </div>
              <table style="width:100%;font-size:14px;border-top:1px dashed #CFE6EF;padding-top:14px">
                <tr><td style="padding:6px 0;color:#5b6b7a">Ticket type</td>
                    <td style="padding:6px 0;text-align:right;font-weight:700">{ticket_type} × {quantity}</td></tr>
                <tr><td style="padding:6px 0;color:#5b6b7a">Visit date</td>
                    <td style="padding:6px 0;text-align:right;font-weight:700">{visit_date}</td></tr>
                {parking_row}
                <tr><td style="padding:10px 0 0;color:#5b6b7a;font-size:15px">Total paid</td>
                    <td style="padding:10px 0 0;text-align:right;font-weight:800;font-size:18px;color:#FF6F59">
                    ₹{total_price}</td></tr>
              </table>
              <p style="margin:20px 0 0;font-size:12.5px;color:#8694a0;text-align:center">
                Show the QR code above at the gate for entry &amp; parking.
              </p>
            </div>
          </div>
        </div>"""
        msg.attach(MIMEText(html, "html"))

        qr_bytes = base64.b64decode(qr_b64.split(",", 1)[1])
        qr_img = MIMEImage(qr_bytes)
        qr_img.add_header("Content-ID", "<qrcode>")
        msg.attach(qr_img)

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
            server.send_message(msg)
        return True
    except Exception as e:
        print("⚠️  Email send failed:", e)
        return False


# ── Routes ────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/ticket-types")
def ticket_types():
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM ticket_types ORDER BY id")
    rows = cur.fetchall()
    cur.close(); conn.close()
    return jsonify(rows)


@app.route("/api/book", methods=["POST"])
def book_ticket():
    data = request.json
    ticket_id = str(uuid.uuid4())[:8].upper()
    parking = data.get("parking") or {}
    want_parking = bool(parking.get("zone") and parking.get("slot_number"))

    conn = get_db()
    cur = conn.cursor(dictionary=True)

    # Make sure the chosen parking slot wasn't just taken by someone else
    # for the same date + zone.
    if want_parking:
        cur.execute("""
            SELECT id FROM tickets
            WHERE visit_date=%s AND parking_zone=%s AND parking_slot_number=%s
              AND status='active'
        """, (data["visit_date"], parking["zone"], parking["slot_number"]))
        if cur.fetchone():
            cur.close(); conn.close()
            return jsonify({
                "success": False,
                "message": "That parking slot was just taken — please pick another."
            })

    # QR Code
    qr = qrcode.QRCode(version=1, box_size=6, border=2)
    qr.add_data(ticket_id)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    qr_b64 = "data:image/png;base64," + base64.b64encode(
        buf.getvalue()).decode()

    cur.execute("SELECT price FROM ticket_types WHERE name=%s",
                (data["ticket_type"],))
    tt = cur.fetchone()
    ticket_price = (tt["price"] if tt else 0) * int(data.get("quantity", 1))
    parking_fee = VEHICLE_FEES.get(parking.get("vehicle_type"), 0) if want_parking else 0
    price = ticket_price + parking_fee

    cur.execute("""
        INSERT INTO tickets
          (id,name,email,phone,ticket_type,quantity,
           visit_date,status,total_price,booked_at,qr_code,checked_in,
           parking_zone,parking_slot_number,vehicle_type,vehicle_number,parking_fee)
        VALUES (%s,%s,%s,%s,%s,%s,%s,'active',%s,%s,%s,0,%s,%s,%s,%s,%s)
    """, (
        ticket_id,
        data["name"], data["email"], data.get("phone",""),
        data["ticket_type"], int(data.get("quantity",1)),
        data["visit_date"], price, datetime.now(), qr_b64,
        parking.get("zone"), parking.get("slot_number"),
        parking.get("vehicle_type"), parking.get("vehicle_number"),
        parking_fee
    ))
    conn.commit()
    cur.close(); conn.close()

    email_sent = send_ticket_email(
        data["email"], data["name"], ticket_id, data["ticket_type"],
        int(data.get("quantity", 1)), data["visit_date"], price, qr_b64,
        parking if want_parking else None
    )

    return jsonify({
        "success":     True,
        "ticket_id":   ticket_id,
        "qr_code":     qr_b64,
        "total_price": price,
        "parking_fee": parking_fee,
        "email_sent":  email_sent
    })


@app.route("/api/parking/availability")
def parking_availability():
    """Returns which slots are already booked for a given date + zone,
    so the frontend can grey them out on the slot map."""
    visit_date = request.args.get("date")
    zone = request.args.get("zone", "A")
    if not visit_date:
        return jsonify({"zone": zone, "total_slots": SLOTS_PER_ZONE,
                         "booked": [], "fees": VEHICLE_FEES})
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT parking_slot_number FROM tickets
        WHERE visit_date=%s AND parking_zone=%s AND status='active'
          AND parking_slot_number IS NOT NULL
    """, (visit_date, zone))
    rows = cur.fetchall()
    cur.close(); conn.close()
    return jsonify({
        "zone": zone,
        "total_slots": SLOTS_PER_ZONE,
        "booked": [r["parking_slot_number"] for r in rows],
        "fees": VEHICLE_FEES
    })


@app.route("/api/tickets")
def all_tickets():
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    cur.execute(
        "SELECT * FROM tickets ORDER BY booked_at DESC")
    rows = cur.fetchall()
    cur.close(); conn.close()
    for r in rows:
        for k, v in r.items():
            if isinstance(v, (datetime, date)):
                r[k] = str(v)
    return jsonify(rows)


@app.route("/api/checkin", methods=["POST"])
def checkin():
    tid = request.json.get("ticket_id","").upper().strip()
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM tickets WHERE id=%s", (tid,))
    ticket = cur.fetchone()
    if not ticket:
        cur.close(); conn.close()
        return jsonify({"success":False,"message":"Ticket not found"})
    if ticket["status"] != "active":
        cur.close(); conn.close()
        return jsonify({"success":False,
                        "message":"This ticket has been cancelled"})
    if ticket["checked_in"]:
        cur.close(); conn.close()
        return jsonify({"success":False,
                        "message":"Already checked in"})

    # ── Check-in is only allowed on the exact visit date ──────
    # Not before it, not after it — even if the ticket is valid
    # and unused.
    visit_date = ticket["visit_date"]
    if isinstance(visit_date, datetime):
        visit_date = visit_date.date()
    today = date.today()
    if visit_date != today:
        cur.close(); conn.close()
        pretty = visit_date.strftime("%d %b %Y")
        if visit_date > today:
            msg = (f"This ticket is valid on {pretty}. "
                   f"Check-in opens that day — not before.")
        else:
            msg = (f"This ticket was valid on {pretty} and has expired. "
                   f"It can no longer be checked in.")
        return jsonify({"success": False, "message": msg})

    cur.execute(
        "UPDATE tickets SET checked_in=1,checkin_time=%s WHERE id=%s",
        (datetime.now(), tid))
    conn.commit()
    for k,v in ticket.items():
        if isinstance(v,(datetime,date)):
            ticket[k]=str(v)
    cur.close(); conn.close()
    return jsonify({"success":True,"ticket":ticket})


@app.route("/api/stats")
def stats():
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    # Tickets sold TODAY (by booking date, not visit date) — counts
    # quantity so a single booking of e.g. 4 tickets counts as 4.
    cur.execute("""
        SELECT COALESCE(SUM(quantity),0) as c FROM tickets
        WHERE status='active' AND DATE(booked_at)=CURDATE()""")
    today_sold = cur.fetchone()["c"]
    cur.execute("""
        SELECT ticket_type, COUNT(*) as cnt FROM tickets
        WHERE status='active' GROUP BY ticket_type
        ORDER BY cnt DESC LIMIT 1""")
    pop = cur.fetchone()
    cur.execute("""
        SELECT visit_date, SUM(quantity) as visitors
        FROM tickets WHERE status='active'
        GROUP BY visit_date ORDER BY visit_date""")
    daily = cur.fetchall()
    cur.close(); conn.close()
    for d in daily:
        d["visit_date"] = str(d["visit_date"])
    return jsonify({
        "today_sold": today_sold,
        "popular_type": pop["ticket_type"] if pop else "-",
        "daily": daily
    })


@app.route("/api/rides")
def rides():
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM rides ORDER BY id")
    rows = cur.fetchall()
    cur.close(); conn.close()
    return jsonify(rows)


@app.route("/api/rides/<int:rid>", methods=["PATCH"])
def update_ride(rid):
    # NOTE: fixed missing <int:rid> in the route — the original
    # "/api/rides/" PATCH route had no id placeholder, so it would
    # have thrown a TypeError as soon as it was called.
    data = request.json
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "UPDATE rides SET status=%s, wait_time=%s WHERE id=%s",
        (data.get("status"), data.get("wait_time"), rid))
    conn.commit()
    cur.close(); conn.close()
    return jsonify({"success":True})


# ── 🤖 FREE AI Crowd Forecast (Google Gemini) ─────────────
@app.route("/api/forecast")
def forecast():
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT visit_date,
               COUNT(*)          AS bookings,
               SUM(quantity)     AS visitors,
               SUM(total_price)  AS revenue
        FROM tickets WHERE status='active'
        GROUP BY visit_date ORDER BY visit_date
    """)
    daily = cur.fetchall()
    cur.execute("""
        SELECT ticket_type, SUM(quantity) AS qty
        FROM tickets WHERE status='active'
        GROUP BY ticket_type
    """)
    by_type = cur.fetchall()
    cur.close(); conn.close()

    if not daily:
        return jsonify({
            "crowded": [{"date":"No data","visitors":0,
                "label":"—","reason":"Book tickets first"}],
            "quiet":   [{"date":"No data","visitors":0,
                "label":"—","reason":"Book tickets first"}],
            "tip": "No booking data yet. Sell tickets to see analysis.",
            "weekly_pattern": "—", "raw": []
        })

    lines = [
        f"Date:{r['visit_date']} Bookings:{r['bookings']} "
        f"Visitors:{r['visitors']} Revenue:Rs{r['revenue']}"
        for r in daily
    ]
    types = [f"{t['ticket_type']}: {t['qty']}" for t in by_type]

    prompt = (
        "You are an amusement park analyst. Analyze this data "
        "and return ONLY valid JSON, no markdown.\n\n"
        "Daily data:\n" + "\n".join(lines) +
        "\n\nTicket types:\n" + "\n".join(types) +
        '\n\nJSON format:\n'
        '{"crowded":[{"date":"YYYY-MM-DD","visitors":N,'
        '"label":"Very Busy","reason":"..."}],'
        '"quiet":[{"date":"YYYY-MM-DD","visitors":N,'
        '"label":"Quiet","reason":"..."}],'
        '"tip":"one actionable sentence",'
        '"weekly_pattern":"brief weekday vs weekend note"}'
        "\n\nReturn top 3 crowded and top 3 quiet days."
    )

    try:
        url = (
            "https://generativelanguage.googleapis.com/v1beta"
            f"/models/gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"
        )
        payload = json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.2, "maxOutputTokens": 700
            }
        }).encode()
        req = urllib.request.Request(
            url, data=payload,
            headers={"Content-Type":"application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = json.loads(resp.read().decode())
        ai_text = (raw["candidates"][0]["content"]
                      ["parts"][0]["text"].strip())
        if "```" in ai_text:
            ai_text = ai_text.split("```")[1]
            if ai_text.startswith("json"):
                ai_text = ai_text[4:]
        ai_data = json.loads(ai_text.strip())

    except Exception as e:
        sd = sorted(daily, key=lambda x: x["visitors"] or 0,
                    reverse=True)
        ai_data = {
            "crowded": [
                {"date":str(d["visit_date"]),"visitors":d["visitors"],
                 "label":"Busy","reason":"High visitor volume"}
                for d in sd[:3]
            ],
            "quiet": [
                {"date":str(d["visit_date"]),"visitors":d["visitors"],
                 "label":"Quiet","reason":"Low visitor volume"}
                for d in sd[-3:]
            ],
            "tip": "Set GEMINI_API_KEY env var for AI analysis.",
            "weekly_pattern": str(e)[:80]
        }

    for r in daily:
        r["visit_date"] = str(r["visit_date"])
    ai_data["raw"] = daily
    return jsonify(ai_data)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
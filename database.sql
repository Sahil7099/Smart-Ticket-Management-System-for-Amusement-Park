-- ═══════════════════════════════════════════════════════
-- FunWorld Amusement Park Database (FIXED VERSION)
-- ✅ Safe update compliant
-- ✅ utf8mb4 emoji support
-- ═══════════════════════════════════════════════════════

CREATE DATABASE IF NOT EXISTS amusementpark
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE amusementpark;

-- ── Tickets ──────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS tickets (
    id           VARCHAR(50)  PRIMARY KEY,
    name         VARCHAR(100) NOT NULL,
    email        VARCHAR(100) NOT NULL,
    phone        VARCHAR(20),
    ticket_type  VARCHAR(100),
    quantity     INT,
    visit_date   DATE,
    status       VARCHAR(20)  DEFAULT 'active',
    total_price  FLOAT,
    booked_at    DATETIME,
    qr_code      LONGTEXT,
    checked_in   BOOLEAN      DEFAULT 0,
    checkin_time DATETIME
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- ── Rides ─────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS rides (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    name         VARCHAR(100),
    category     VARCHAR(50),
    status       VARCHAR(20) DEFAULT 'open',
    wait_time    INT,
    capacity     INT,
    min_height   INT,
    thrill_level VARCHAR(20),
    description  TEXT
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- ── Ticket Types ──────────────────────────────────────────
CREATE TABLE IF NOT EXISTS ticket_types (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100),
    price       FLOAT,
    description TEXT,
    color       VARCHAR(20),
    icon        VARCHAR(20)
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- ── Seed: Ticket Types ────────────────────────────────────
INSERT INTO ticket_types (name, price, description, color, icon)
SELECT * FROM (
    SELECT 'Child (3-12 yrs)',   599,  'Child rides',      '#4ecdc4', '🧒'   UNION ALL
    SELECT 'Adult (13-59 yrs)',  999,  'All rides',        '#ff6b35', '🎢'   UNION ALL
    SELECT 'Senior (60+ yrs)',   699,  'Priority access',  '#a8dadc', '👴'   UNION ALL
    SELECT 'Family Pack (2+2)',  2999, 'Family package',   '#e63946', '👨‍👩‍👧‍👦'  UNION ALL
    SELECT 'VIP Pass',           3999, 'Premium access',   '#ffd700', '⭐'
) AS tmp
WHERE NOT EXISTS (SELECT 1 FROM ticket_types LIMIT 1);

-- ── Seed: Rides ───────────────────────────────────────────
INSERT INTO rides (name,category,status,wait_time,capacity,min_height,thrill_level,description)
SELECT * FROM (
    SELECT 'Thunder Coaster','Roller Coaster','open',15,24,120,'Extreme',
           'High-speed steel coaster with loops and drops' UNION ALL
    SELECT 'Splash Zone','Water Ride','open',20,8,100,'Moderate',
           'Refreshing water ride through tropical rapids' UNION ALL
    SELECT 'Sky Wheel','Family','open',5,6,0,'Low',
           'Giant Ferris wheel with panoramic park views' UNION ALL
    SELECT 'Haunted Manor','Dark Ride','open',25,12,0,'Moderate',
           'Spooky indoor ride through a haunted mansion' UNION ALL
    SELECT 'Rocket Launch','Thrill','open',30,16,130,'Extreme',
           'Vertical launch to 60mph in under 2 seconds' UNION ALL
    SELECT 'Kiddie Carousel','Kids','open',5,20,0,'Low',
           'Classic carousel perfect for young children' UNION ALL
    SELECT 'Pirate Ship','Thrill','maintenance',0,40,110,'High',
           'Giant swinging ship ride — temporarily closed' UNION ALL
    SELECT 'Mini Train','Family','open',10,30,0,'Low',
           'Scenic train ride around the park perimeter'
) AS tmp
WHERE NOT EXISTS (SELECT 1 FROM rides LIMIT 1);

-- ── Ensure UTF8MB4 ────────────────────────────────────────
ALTER TABLE ticket_types
CONVERT TO CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

-- ── SAFE UPDATES (using PRIMARY KEY id) ───────────────────
UPDATE ticket_types SET icon='🧒' WHERE id=1;
UPDATE ticket_types SET icon='🎢' WHERE id=2;
UPDATE ticket_types SET icon='👴' WHERE id=3;
UPDATE ticket_types SET icon='👨‍👩‍👧‍👦' WHERE id=4;
UPDATE ticket_types SET icon='⭐' WHERE id=5;

-- ── Verify ────────────────────────────────────────────────
SELECT * FROM ticket_types;
SELECT * FROM rides;
SELECT * FROM tickets;
import sqlite3
import random
from datetime import date, timedelta
import os

# ─── Config ────────────────────────────────────────────────────────────────
db_name = 'robot_data.db'
if os.path.exists(db_name):
    os.remove(db_name)

# Column layout (matches COLUMN_NAMES in main.py)
# col 0 = Primer coat robot
# col 1 = Top coat #1 Base
# col 2 = Top coat #1 Clear
# col 3 = Top coat #2 Base
# col 4 = Top coat #2 Clear
# col 5 = Top coat #2 GPL-IX
# col 6 = Robot air blow
# col 7 = Message Alarm log  ← placeholder, no robots
ROBOT_GROUPS = [
    # (col_index, [robot_names])
    (0, ['P1-1',  'P2-1']),   # Primer coat robot
    (1, ['BA1-1', 'BA2-1']),  # Top coat #1 Base
    (2, ['CA1-1', 'CA2-1']),  # Top coat #1 Clear
    (3, ['TBR1',  'TBR2']),   # Top coat #2 Base
    (4, ['TCR1',  'TCR2']),   # Top coat #2 Clear
    (5, ['CBR1',  'CBR2']),   # Top coat #2 GPL-IX
    (6, ['ABR1',  'ABR2']),   # Robot air blow
]

# ปรับจำนวนข้อมูลต่อจอยต์เป็น 500 เพื่อให้มีข้อมูลหนาแน่นพอสำหรับช่วงเวลา 20+ ปี
NUM_DATA_POINTS = 500   
LIMIT_VALUE    = 22.0
WARNING_VALUE  = 18.0

# ─── Create tables ──────────────────────────────────────────────────────────
conn = sqlite3.connect(db_name)
c = conn.cursor()

c.execute('''
    CREATE TABLE IF NOT EXISTS robots (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        name       TEXT    UNIQUE NOT NULL,
        col_index  INTEGER DEFAULT 0,
        row_index  INTEGER DEFAULT 0
    )
''')

c.execute('''
    CREATE TABLE IF NOT EXISTS measurements_v2 (
        robot_id    INTEGER,
        tab_index   INTEGER,
        record_date TEXT,
        value       REAL,
        description TEXT DEFAULT '',
        UNIQUE(robot_id, tab_index, record_date)
    )
''')

c.execute('''
    CREATE TABLE IF NOT EXISTS limits_v2 (
        robot_id      INTEGER,
        tab_index     INTEGER,
        limit_value   REAL,
        warning_value REAL,
        UNIQUE(robot_id, tab_index)
    )
''')

# ─── Insert robots & data ───────────────────────────────────────────────────
descriptions = [
    "", "", "",   # mostly empty
    "Routine checked", "Greased joint", "Replace parts tomorrow",
    "High noise", "Vibration noted",
]

for col_idx, robot_names in ROBOT_GROUPS:
    for row_idx, robot_name in enumerate(robot_names):
        c.execute(
            'INSERT INTO robots (name, col_index, row_index) VALUES (?, ?, ?)',
            (robot_name, col_idx, row_idx)
        )
        r_id = c.lastrowid

        # กำหนดช่วงเวลาตั้งแต่ 1 มกราคม 2000 ถึง ปัจจุบัน
        start_date = date(2000, 1, 1)
        end_date   = date.today()
        total_days = (end_date - start_date).days

        measurements = []
        limits       = []

        for tab in range(6):
            limits.append((r_id, tab, LIMIT_VALUE, WARNING_VALUE))

            # สุ่มจำนวนวันที่จะบวกเพิ่มจาก start_date ตามจำนวน NUM_DATA_POINTS 
            # และเรียงลำดับจากเก่าไปใหม่ (sort) เพื่อให้เวลาแสดงผลในกราฟถูกต้อง
            random_day_offsets = random.sample(range(total_days + 1), NUM_DATA_POINTS)
            random_day_offsets.sort()

            for day_offset in random_day_offsets:
                current_date = start_date + timedelta(days=day_offset)
                val  = round(max(5.0, min(25.0, random.gauss(14, 3))), 2)
                desc = random.choice(descriptions) if random.random() < 0.15 else ""
                measurements.append((r_id, tab, current_date.strftime('%Y-%m-%d'), val, desc))

        c.executemany(
            'INSERT OR IGNORE INTO measurements_v2 '
            '(robot_id, tab_index, record_date, value, description) VALUES (?, ?, ?, ?, ?)',
            measurements
        )
        c.executemany(
            'INSERT OR IGNORE INTO limits_v2 '
            '(robot_id, tab_index, limit_value, warning_value) VALUES (?, ?, ?, ?)',
            limits
        )

conn.commit()
conn.close()

total_robots = sum(len(names) for _, names in ROBOT_GROUPS)
print(f"Created '{db_name}' with {total_robots} robots × {NUM_DATA_POINTS} data points × 6 joints")
print(f"Date range: 2000-01-01 to {date.today().strftime('%Y-%m-%d')}")
print("Column mapping:")
col_labels = [
    "Primer coat robot", "Top coat #1 Base", "Top coat #1 Clear",
    "Top coat #2 Base",  "Top coat #2 Clear","Top coat #2 GPL-IX",
    "Robot air blow",
]
for col_idx, robot_names in ROBOT_GROUPS:
    print(f"  col {col_idx} ({col_labels[col_idx]}): {', '.join(robot_names)}")
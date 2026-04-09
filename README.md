# Sucking Voltage Monitoring System

A desktop application for monitoring and tracking **robot joint sucking voltage** on a painting line. Built with Python + Tkinter + Matplotlib.

---

## 📋 Features

### 🗂️ Kanban Main Menu
- Robots are organized into a **4-column × 2-row Kanban board** matching the painting line layout:
  - Primer coat robot
  - Top coat #1 Base / Clear
  - Top coat #2 Base / Clear / GPL-IX
  - Robot air blow
- **Drag and drop** robot cards to reorder or move them across columns
- Robot card color changes automatically based on latest voltage status:
  - 🔴 Red — Alarm threshold exceeded
  - 🟡 Yellow — Warning threshold exceeded
  - ⬜ White — Normal

### 📈 Graph View (per Robot)
- 6 tabs — one per joint (**JT.1 – JT.6**)
- Line graph with:
  - Value labels shown **above each data point**
  - **Red Alarm line** and **Yellow Warning dashed line**
  - Green highlight for normal values, red/yellow for threshold breaches
- Navigate between data points using:
  - **◀ Previous / Next ▶** buttons
  - **Keyboard arrow keys** ← →
- Click any data point to **edit its value or description**
- Mouse cursor changes to **hand pointer** when hovering over clickable points

### 📝 Data Entry Form (Right Panel)
- Select measurement date using a **calendar picker**
- Enter voltage value (Y-axis) and optional description
- Press **Enter** or **Save** button to record
- Press **Enter** in Alarm/Warning field to apply threshold instantly
- **Del** button removes the selected date's data point (password required)

### 🔔 Alarm & Warning Thresholds
- Set **Alarm value (Red)** and **Warning value (Yellow)** per joint per robot
- Thresholds persist across sessions
- Tab buttons and robot Kanban cards visually update based on latest data vs. thresholds

### 🚨 Message Alarm Log
- The last column on the Kanban board shows a **real-time alarm/warning list**
- 🔴 Red entries = Alarm (latest value ≥ alarm threshold)
- 🟡 Yellow entries = Warning (latest value ≥ warning threshold)
- Shows robot name, joint number, and threshold value

### 📊 Overview (All Joints)
- One-page view of all 6 joint graphs side by side
- Navigate with Previous / Next or keyboard arrows
- Filter data by:
  - **Latest 12** data points (default)
  - **By Date** — jump to a specific date
  - **By Month** — filter by month/year
  - **By Year** — filter by year

### 💾 Backup & Recovery
- **Backup DB** — exports the database file (`.db`) to any location
- **Recovery** — imports a previously backed-up database file to restore all data

### 📤 Export CSV
- Export any joint's measurement data to a **CSV file**
- Columns: `Date`, `Value`, `Description`, `Alarm`, `Warning`
- Compatible with Microsoft Excel

### 🔒 Password Protection
- **Del (data point)**, **Clear Graph**, and **Del Robot** actions require a password
- Two passwords are accepted (configurable in `auth.py`)
- Wrong password blocks the action and prompts retry

### 🗑️ Clear Graph
- Wipe all measurement data for a specific joint (password required)
- Confirmation dialog before permanent deletion

---

## 🗃️ Project Structure

```
TOYOTA-Sucking voltage/
├── main.py           # App entry point, Kanban UI, Backup/Recovery
├── tracking_ui.py    # Graph dashboard, data entry, overview
├── database.py       # SQLite database layer
├── auth.py           # Password configuration & dialog
├── generate_test_db.py  # Script to generate test data
├── requirements.txt  # Python dependencies
├── logo.ico          # App icon
└── SuckingVoltage Monitor.spec  # PyInstaller build spec
```

---

## 🚀 Getting Started

### 1. Install dependencies

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Run the application

```bash
python main.py
```

---

## 🔑 Password Configuration

Passwords for delete/clear actions are defined in **`auth.py`** at lines **4–5**:

```python
DELETE_PASSWORD_1 = "your_password_1"
DELETE_PASSWORD_2 = "your_password_2"
```

Both passwords are accepted interchangeably. Change them directly in the file before deploying.

---

## 🗄️ Database

- Data is stored in an **SQLite** database automatically created at:
  ```
  %LOCALAPPDATA%\Sucking Voltage Monitoring\robot_data.db
  ```
- Tables:
  - `robots` — robot names and Kanban column/row positions
  - `measurements_v2` — voltage readings per robot, joint, and date
  - `limits_v2` — alarm and warning thresholds per robot and joint

---

## 📦 Build Executable (PyInstaller)

```bash
pyinstaller "SuckingVoltage Monitor.spec"
```

The compiled `.exe` will be in the `dist/` folder.

---

## 🛠️ Dependencies

| Package | Purpose |
|---|---|
| `matplotlib` | Graph rendering |
| `tkcalendar` | Calendar date picker widget |
| `Pillow` | App icon loading |

Built with Python's built-in `tkinter` and `sqlite3`.

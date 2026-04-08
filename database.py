import os
import sqlite3

class Database:
    def __init__(self):
        local_appdata = os.getenv('LOCALAPPDATA') or os.path.join(os.path.expanduser('~'), 'AppData', 'Local')
        self.db_dir = os.path.join(local_appdata, 'Sucking Voltage Monitoring')
        if not os.path.exists(self.db_dir):
            os.makedirs(self.db_dir)
        self.db_path = os.path.join(self.db_dir, 'robot_data.db')

        # Auto-migrate old database from Roaming AppData if it exists and new one doesn't
        old_appdata = os.getenv('APPDATA')
        if old_appdata:
            old_db = os.path.join(old_appdata, 'Sucking Voltage Monitoring', 'robot_data.db')
            if os.path.exists(old_db) and not os.path.exists(self.db_path):
                import shutil
                shutil.copy2(old_db, self.db_path)

        self.setup()

    def setup(self):
        with sqlite3.connect(self.db_path) as conn:
            c = conn.cursor()
            c.execute('''CREATE TABLE IF NOT EXISTS robots (
                            id INTEGER PRIMARY KEY AUTOINCREMENT, 
                            name TEXT UNIQUE
                         )''')
            c.execute('''CREATE TABLE IF NOT EXISTS measurements_v2 (
                            robot_id INTEGER, 
                            tab_index INTEGER, 
                            record_date TEXT, 
                            value REAL, 
                            UNIQUE(robot_id, tab_index, record_date)
                         )''')
                         
            # Support description
            try:
                c.execute("ALTER TABLE measurements_v2 ADD COLUMN description TEXT DEFAULT ''")
            except sqlite3.OperationalError:
                pass

            # Support column index for kanban layout
            try:
                c.execute("ALTER TABLE robots ADD COLUMN col_index INTEGER DEFAULT 0")
            except sqlite3.OperationalError:
                pass
                
            # Support row index for kanban layout
            try:
                c.execute("ALTER TABLE robots ADD COLUMN row_index INTEGER DEFAULT 0")
            except sqlite3.OperationalError:
                pass
                
            c.execute('''CREATE TABLE IF NOT EXISTS limits_v2 (
                            robot_id INTEGER, 
                            tab_index INTEGER, 
                            limit_value REAL, 
                            UNIQUE(robot_id, tab_index)
                         )''')
                         
            try:
                c.execute("ALTER TABLE limits_v2 ADD COLUMN warning_value REAL")
            except sqlite3.OperationalError:
                pass
            
            c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='measurements'")
            if c.fetchone():
                c.execute("SELECT COUNT(*) FROM measurements")
                count = c.fetchone()[0]
                if count > 0:
                    c.execute("INSERT OR IGNORE INTO robots (name) VALUES ('Default Robot')")
                    c.execute("SELECT id FROM robots WHERE name='Default Robot'")
                    default_id = c.fetchone()[0]
                    c.execute("INSERT OR IGNORE INTO measurements_v2 (robot_id, tab_index, record_date, value) SELECT ?, tab_index, record_date, value FROM measurements", (default_id,))
                    c.execute("INSERT OR IGNORE INTO limits_v2 (robot_id, tab_index, limit_value) SELECT ?, tab_index, limit_value FROM limits", (default_id,))
                    c.execute("DROP TABLE measurements")
                    c.execute("DROP TABLE limits")
            conn.commit()

    def get_robots(self):
        with sqlite3.connect(self.db_path) as conn:
            c = conn.cursor()
            c.execute('SELECT id, name, COALESCE(col_index, 0), COALESCE(row_index, 0) FROM robots ORDER BY col_index ASC, row_index ASC, id ASC')
            return c.fetchall()

    def add_robot(self, name, col_index=0):
        with sqlite3.connect(self.db_path) as conn:
            c = conn.cursor()
            try:
                # Find next row_index (append to bottom of that column)
                c.execute('SELECT COALESCE(MAX(row_index), -1) + 1 FROM robots WHERE col_index = ?', (col_index,))
                next_row = c.fetchone()[0]
                c.execute('INSERT INTO robots (name, col_index, row_index) VALUES (?, ?, ?)', (name, col_index, next_row))
                conn.commit()
                return c.lastrowid
            except sqlite3.IntegrityError:
                return None

    def update_robot_column(self, robot_id, col_index):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('UPDATE robots SET col_index = ? WHERE id = ?', (col_index, robot_id))
            conn.commit()

    def update_robot_order(self, updates):
        # updates is a list of tuples (col_index, row_index, robot_id)
        with sqlite3.connect(self.db_path) as conn:
            conn.executemany('UPDATE robots SET col_index = ?, row_index = ? WHERE id = ?', updates)
            conn.commit()

    def update_robot_name(self, robot_id, new_name):
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('UPDATE robots SET name = ? WHERE id = ?', (new_name, robot_id))
                conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def check_robot_status(self, robot_id):
        with sqlite3.connect(self.db_path) as conn:
            c = conn.cursor()
            c.execute('''
                SELECT m.value, l.limit_value, l.warning_value
                FROM measurements_v2 m
                JOIN limits_v2 l ON m.robot_id = l.robot_id AND m.tab_index = l.tab_index
                WHERE m.robot_id = ?
                  AND m.record_date = (
                      SELECT MAX(record_date)
                      FROM measurements_v2 m2
                      WHERE m2.robot_id = m.robot_id AND m2.tab_index = m.tab_index
                  )
            ''', (robot_id,))
            
            status = 'normal'
            for value, limit_value, warning_value in c.fetchall():
                if limit_value is not None and value >= limit_value:
                    return 'error'
                if warning_value is not None and value >= warning_value:
                    status = 'warning'
            return status

    def delete_robot(self, robot_id):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('DELETE FROM robots WHERE id=?', (robot_id,))
            conn.execute('DELETE FROM measurements_v2 WHERE robot_id=?', (robot_id,))
            conn.execute('DELETE FROM limits_v2 WHERE robot_id=?', (robot_id,))
            conn.commit()

    def get_limits(self, robot_id):
        with sqlite3.connect(self.db_path) as conn:
            c = conn.cursor()
            try:
                c.execute('SELECT tab_index, limit_value, warning_value FROM limits_v2 WHERE robot_id=?', (robot_id,))
                return c.fetchall()
            except sqlite3.OperationalError:
                c.execute('SELECT tab_index, limit_value, NULL FROM limits_v2 WHERE robot_id=?', (robot_id,))
                return c.fetchall()

    def set_limit(self, robot_id, tab_index, value, warning_value=None):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('INSERT OR REPLACE INTO limits_v2 (robot_id, tab_index, limit_value, warning_value) VALUES (?, ?, ?, ?)', (robot_id, tab_index, value, warning_value))

    def get_measurements(self, robot_id, tab_index):
        with sqlite3.connect(self.db_path) as conn:
            c = conn.cursor()
            c.execute('SELECT record_date, value, description FROM measurements_v2 WHERE robot_id=? AND tab_index=? ORDER BY record_date ASC', (robot_id, tab_index))
            return [(row[0], row[1], row[2] if row[2] is not None else "") for row in c.fetchall()]

    def add_measurement(self, robot_id, tab_index, record_date, value, description=""):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('INSERT OR REPLACE INTO measurements_v2 (robot_id, tab_index, record_date, value, description) VALUES (?, ?, ?, ?, ?)', (robot_id, tab_index, record_date, value, description))

    def update_measurement(self, robot_id, tab_index, record_date, value, description=""):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('UPDATE measurements_v2 SET value=?, description=? WHERE robot_id=? AND tab_index=? AND record_date=?', (value, description, robot_id, tab_index, record_date))

    def delete_measurement(self, robot_id, tab_index, record_date):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('DELETE FROM measurements_v2 WHERE robot_id=? AND tab_index=? AND record_date=?', (robot_id, tab_index, record_date))

    def clear_graph(self, robot_id, tab_index):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('DELETE FROM measurements_v2 WHERE robot_id=? AND tab_index=?', (robot_id, tab_index))
            conn.execute('DELETE FROM limits_v2 WHERE robot_id=? AND tab_index=?', (robot_id, tab_index))

    def get_alarm_messages(self):
        """Return list of (robot_name, tab_index, latest_value, limit_value, warning_value, status)
        for all joints where the latest value triggers a warning or alarm."""
        with sqlite3.connect(self.db_path) as conn:
            c = conn.cursor()
            c.execute('''
                SELECT r.name, m.tab_index, m.value, l.limit_value, l.warning_value
                FROM measurements_v2 m
                JOIN robots r ON r.id = m.robot_id
                JOIN limits_v2 l ON l.robot_id = m.robot_id AND l.tab_index = m.tab_index
                WHERE m.record_date = (
                    SELECT MAX(m2.record_date)
                    FROM measurements_v2 m2
                    WHERE m2.robot_id = m.robot_id AND m2.tab_index = m.tab_index
                )
                ORDER BY r.col_index ASC, r.row_index ASC, r.id ASC, m.tab_index ASC
            ''')
            results = []
            for robot_name, tab_index, value, limit_value, warning_value in c.fetchall():
                if limit_value is not None and value >= limit_value:
                    results.append((robot_name, tab_index, value, limit_value, warning_value, 'error'))
                elif warning_value is not None and value >= warning_value:
                    results.append((robot_name, tab_index, value, limit_value, warning_value, 'warning'))
            return results


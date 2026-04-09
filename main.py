import tkinter as tk
from tkinter import ttk
import sqlite3
import os
import sys
import ctypes

from database import Database
from tracking_ui import DashboardApp

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


# Row 1: cols 0-3, Row 2: cols 4-7
COLUMN_NAMES     = [
    "Primer coat robot",   # row1 col0
    "Top coat #1 Base",    # row1 col1
    "Top coat #1 Clear",   # row1 col2
    "Top coat #2 Base",    # row1 col3
    "Top coat #2 Clear",   # row2 col0
    "Top coat #2 GPL-IX",  # row2 col1
    "Robot air blow",      # row2 col2
    "Message Alarm log",   # row2 col3  (placeholder)
]
COLUMN_BG        = ['#f8f9fa'] * 8
COLUMN_HDR_BG    = ['#e9ecef'] * 8
COLUMN_HDR_HIGH  = ['#dee2e6'] * 8
HDR_FG           = '#495057'
NUM_COLS         = 4   # columns per row
NUM_ROWS         = 2   # number of rows

from auth import ask_password


class MainApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Sucking Voltage Monitoring")

        # Set AppUserModelID so Windows taskbar shows the correct icon
        # Must be called BEFORE the window is shown (already done in __main__)

        self.icon_file = resource_path('logo.ico')
        if os.path.exists(self.icon_file):
            try:
                from PIL import Image, ImageTk
                img = Image.open(self.icon_file)
                photo = ImageTk.PhotoImage(img)
                self.root.iconphoto(True, photo)
                self._icon_ref = photo  # keep reference to prevent garbage collection
            except Exception:
                try:
                    self.root.iconbitmap(default=self.icon_file)
                except Exception:
                    pass

        try:
            self.root.state('zoomed')
        except:
            try: self.root.attributes('-zoomed', True)
            except: pass

        style = ttk.Style()
        style.theme_use('clam')
        style.configure('TLabel', font=('Tahoma', 16))
        style.configure('TButton', font=('Tahoma', 16), padding=8)
        style.configure('TNotebook.Tab', font=('Tahoma', 18, 'bold'), padding=[25, 10])

        self.db = Database()

        self.container = ttk.Frame(self.root)
        self.container.pack(expand=True, fill=tk.BOTH)

        # Drag state and internal storage
        self._drag_pending  = None
        self._drag_card     = None
        self._drag_started  = False
        self._drag_ghost    = None
        self._drag_start_pos = (0, 0)
        self._source_col    = None
        self._curr_drop_col = None
        self._curr_drop_idx = None
        self._placeholder   = None
        self._active_canvas = None

        self._col_frames    = []
        self._col_inner_frames = []
        self._col_headers   = []
        self._cards         = [[] for _ in range(8)]  # 8 columns (4 cols × 2 rows)

        self.current_screen = None
        self.show_main_menu()

    # ── Helpers ──────────────────────────────────────────────────────────────

    def center_window(self, win):
        win.update_idletasks()
        try:
            w, h = win.winfo_reqwidth(), win.winfo_reqheight()
            x = self.root.winfo_x() + (self.root.winfo_width()  // 2) - (w // 2)
            y = self.root.winfo_y() + (self.root.winfo_height() // 2) - (h // 2)
            win.geometry(f"+{x}+{y}")
        except:
            pass
        win.deiconify()

    def show_error_dialog(self, title, message, bold_part=None, parent=None):
        owner = parent if parent else self.root
        dlg = tk.Toplevel(owner)
        dlg.withdraw()

        dlg.title(title)
        bg = dlg.cget('bg')

        mf = tk.Frame(dlg, bg=bg)
        mf.pack(expand=True, fill=tk.BOTH, padx=30, pady=30)

        tf = tk.Frame(mf, bg=bg)
        tf.pack(pady=(0, 12))
        tk.Label(tf, text="⚠", font=('Tahoma', 28), fg='#cc3300', bg=bg).pack(side=tk.LEFT, padx=(0, 8))
        tk.Label(tf, text=title, font=('Tahoma', 18, 'bold'), fg='#cc3300', bg=bg).pack(side=tk.LEFT)

        ttk.Separator(mf, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=(0, 14))

        if bold_part and bold_part in message:
            parts = message.split(bold_part, 1)
            mrow = tk.Frame(mf, bg=bg)
            mrow.pack(pady=(0, 20))
            tk.Label(mrow, text=parts[0], font=('Tahoma', 15), bg=bg).pack(side=tk.LEFT)
            tk.Label(mrow, text=bold_part, font=('Tahoma', 15, 'bold'), fg='#cc3300', bg=bg).pack(side=tk.LEFT)
            if parts[1]:
                tk.Label(mrow, text=parts[1], font=('Tahoma', 15), bg=bg).pack(side=tk.LEFT)
        else:
            tk.Label(mf, text=message, font=('Tahoma', 15), bg=bg, justify=tk.CENTER).pack(pady=(0, 20))

        btn = tk.Button(mf, text="OK", font=('Tahoma', 14, 'bold'),
                        bg='#cc3300', fg='white', width=10, relief=tk.FLAT, cursor='hand2',
                        command=dlg.destroy)
        btn.pack()
        btn.bind('<Return>', lambda e: dlg.destroy())
        self.center_window(dlg)
        dlg.transient(owner)
        dlg.grab_set()
        btn.focus_set()

    def show_info_dialog(self, title, message, parent=None):
        owner = parent if parent else self.root
        dlg = tk.Toplevel(owner)
        dlg.withdraw()
        dlg.title(title)
        bg = dlg.cget('bg')

        mf = tk.Frame(dlg, bg=bg)
        mf.pack(expand=True, fill=tk.BOTH, padx=30, pady=30)

        tf = tk.Frame(mf, bg=bg)
        tf.pack(pady=(0, 12))
        tk.Label(tf, text="ℹ️", font=('Tahoma', 28), fg='#1e88e5', bg=bg).pack(side=tk.LEFT, padx=(0, 8))
        tk.Label(tf, text=title, font=('Tahoma', 18, 'bold'), fg='#333333', bg=bg).pack(side=tk.LEFT)

        ttk.Separator(mf, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=(0, 14))
        tk.Label(mf, text=message, font=('Tahoma', 15), bg=bg, justify=tk.CENTER).pack(pady=(0, 20))

        btn = tk.Button(mf, text="OK", font=('Tahoma', 14, 'bold'), bg='#1e88e5', fg='white', width=10, relief=tk.FLAT, cursor='hand2', command=dlg.destroy)
        btn.pack()
        btn.bind('<Return>', lambda e: dlg.destroy())
        
        self.center_window(dlg)
        dlg.transient(owner)
        dlg.grab_set()
        btn.focus_set()
        dlg.wait_window()

    def show_confirm_dialog(self, title, message, parent=None):
        owner = parent if parent else self.root
        dlg = tk.Toplevel(owner)
        dlg.withdraw()
        dlg.title(title)
        bg = dlg.cget('bg')
        
        self._confirm_result = False

        mf = tk.Frame(dlg, bg=bg)
        mf.pack(expand=True, fill=tk.BOTH, padx=30, pady=30)

        tf = tk.Frame(mf, bg=bg)
        tf.pack(pady=(0, 12))
        tk.Label(tf, text="⚠", font=('Tahoma', 28), fg='#f57c00', bg=bg).pack(side=tk.LEFT, padx=(0, 8))
        tk.Label(tf, text=title, font=('Tahoma', 18, 'bold'), fg='#cc3300', bg=bg).pack(side=tk.LEFT)

        ttk.Separator(mf, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=(0, 14))
        tk.Label(mf, text=message, font=('Tahoma', 15), bg=bg, justify=tk.CENTER).pack(pady=(0, 20))

        bf = tk.Frame(mf, bg=bg)
        bf.pack()
        
        def on_yes():
            self._confirm_result = True
            dlg.destroy()
        def on_no():
            self._confirm_result = False
            dlg.destroy()
            
        btn_yes = tk.Button(bf, text="Yes", font=('Tahoma', 14, 'bold'), bg='#cc3300', fg='white', width=8, relief=tk.FLAT, cursor='hand2', command=on_yes)
        btn_yes.pack(side=tk.LEFT, padx=5)
        
        btn_no = tk.Button(bf, text="No", font=('Tahoma', 14, 'bold'), bg='#e0e0e0', fg='#333333', width=8, relief=tk.FLAT, cursor='hand2', command=on_no)
        btn_no.pack(side=tk.LEFT, padx=5)
        
        btn_no.bind('<Return>', lambda e: on_no())
        
        self.center_window(dlg)
        dlg.transient(owner)
        dlg.grab_set()
        btn_no.focus_set()
        dlg.wait_window()
        return self._confirm_result

    def backup_db(self):
        import shutil
        from datetime import date
        from tkinter import filedialog, messagebox
        
        default_name = f"robot_data_backup_{date.today().strftime('%Y-%m-%d')}.db"
        file_path = filedialog.asksaveasfilename(
            parent=self.root,
            defaultextension=".db",
            initialfile=default_name,
            title="Backup Database",
            filetypes=(("Database files", "*.db"), ("All files", "*.*"))
        )
        if file_path:
            try:
                shutil.copy2(self.db.db_path, file_path)
                self.show_info_dialog("Backup Success", f"Database backed up successfully to:\n{file_path}", parent=self.root)
            except Exception as e:
                self.show_error_dialog("Backup Error", f"Cannot backup database:\n{e}", parent=self.root)

    def recovery_db(self):
        import shutil
        from tkinter import filedialog, messagebox
        
        file_path = filedialog.askopenfilename(
            parent=self.root,
            title="Recovery Database",
            filetypes=(("Database files", "*.db"), ("All files", "*.*"))
        )
        if file_path:
            confirm = self.show_confirm_dialog(
                "Confirm Recovery", 
                "WARNING: This will overwrite ALL existing robot data with the imported file.\nAre you sure?", 
                parent=self.root
            )
            if confirm:
                try:
                    shutil.copy2(file_path, self.db.db_path)
                    self.show_main_menu()
                    self.show_info_dialog("Recovery Success", "Database restored successfully!", parent=self.root)
                except Exception as e:
                    self.show_error_dialog("Recovery Error", f"Cannot restore database:\n{e}", parent=self.root)

    # ── Main Menu (4-Column Kanban) ───────────────────────────────────────────

    def show_main_menu(self):
        if self.current_screen:
            self.current_screen.destroy()

        self._col_frames     = []
        self._col_inner_frames = []
        self._col_headers    = []
        self._cards          = [[] for _ in range(8)]

        self.current_screen = tk.Frame(self.container, bg='#ffffff')
        self.current_screen.pack(expand=True, fill=tk.BOTH)

        # ── Header bar ──
        header = tk.Frame(self.current_screen, bg='#ffffff', pady=10)
        header.pack(fill=tk.X)
        tk.Label(header, text="Sucking Voltage Monitoring",
                 font=('Tahoma', 22, 'bold'), fg='#333333', bg='#ffffff'
                 ).pack(side=tk.LEFT, padx=20)
        tk.Button(header, text="＋ Add New Robot",
                  font=('Tahoma', 13, 'bold'), bg='#1e88e5', fg='white',
                  relief=tk.FLAT, cursor='hand2', padx=12, pady=4,
                  command=self.add_robot
                  ).pack(side=tk.RIGHT, padx=20)
                  
        tk.Button(header, text="💾 Backup DB",
                  font=('Tahoma', 12, 'bold'), bg='#43a047', fg='white',
                  relief=tk.FLAT, cursor='hand2', padx=10, pady=4,
                  command=self.backup_db
                  ).pack(side=tk.RIGHT, padx=(0, 10))
                  
        tk.Button(header, text="📂 Recovery",
                  font=('Tahoma', 12, 'bold'), bg='#e53935', fg='white',
                  relief=tk.FLAT, cursor='hand2', padx=10, pady=4,
                  command=self.recovery_db
                  ).pack(side=tk.RIGHT, padx=(0, 10))

        # ── Drag hint label ──
        hint = tk.Frame(self.current_screen, bg='#ffffff')
        hint.pack(fill=tk.X)
        tk.Label(hint, text="Drag the '☰' symbol on the card to move it up, down, or across columns.",
                 font=('Tahoma', 11), fg='#757575', bg='#ffffff'
                 ).pack(side=tk.LEFT, padx=20, pady=2)

        # ── 4 Columns × 2 Rows grid ──
        cols_area = tk.Frame(self.current_screen, bg='#ffffff')
        cols_area.pack(expand=True, fill=tk.BOTH, padx=10, pady=(0, 10))
        for c in range(NUM_COLS):
            cols_area.columnconfigure(c, weight=1, uniform='col')
        for r in range(NUM_ROWS):
            cols_area.rowconfigure(r, weight=1)

        for i in range(len(COLUMN_NAMES)):
            grid_row = i // NUM_COLS
            grid_col = i % NUM_COLS
            hdr_bg   = COLUMN_HDR_BG[i]
            col_bg   = COLUMN_BG[i]

            outer = tk.Frame(cols_area, bg='#e0e0e0', bd=1, relief=tk.SOLID)
            outer.grid(row=grid_row, column=grid_col, sticky='nsew', padx=5, pady=3)
            outer.rowconfigure(1, weight=1)
            outer.columnconfigure(0, weight=1)

            hdr_lbl = tk.Label(outer, text=COLUMN_NAMES[i],
                               font=('Tahoma', 15, 'bold'),
                               bg=hdr_bg, fg=HDR_FG, pady=10)
            hdr_lbl.grid(row=0, column=0, columnspan=2, sticky='ew')
            self._col_headers.append(hdr_lbl)

            # Last column (Message Alarm log) – scrollable alarm list
            if i == len(COLUMN_NAMES) - 1:
                self._col_frames.append(outer)
                self._col_inner_frames.append(None)
                self._build_alarm_log_panel(outer)
                continue

            inner_wrap = tk.Frame(outer, bg=col_bg)
            inner_wrap.grid(row=1, column=0, sticky='nsew')
            inner_wrap.rowconfigure(0, weight=1)
            inner_wrap.columnconfigure(0, weight=1)

            cvs = tk.Canvas(inner_wrap, bg=col_bg, highlightthickness=0)
            sb  = ttk.Scrollbar(inner_wrap, orient='vertical', command=cvs.yview)
            inner_frame = tk.Frame(cvs, bg=col_bg)

            cwin = cvs.create_window((0, 0), window=inner_frame, anchor='nw')
            cvs.configure(yscrollcommand=sb.set)

            # Update width when canvas resizes (keep separate from scrollbar logic)
            cvs.bind('<Configure>', lambda e, c=cvs, w=cwin: c.itemconfig(w, width=e.width))

            # Update scrollregion + auto-hide scrollbar when frame content changes
            def _update_sb(e=None, c=cvs, s=sb):
                c.configure(scrollregion=c.bbox('all') or (0, 0, 0, 0))
                c.update_idletasks()
                bb = c.bbox('all')
                if bb and bb[3] > c.winfo_height():
                    s.grid(row=0, column=1, sticky='ns')   # overflow → show scrollbar
                else:
                    s.grid_remove()                         # fits → hide scrollbar
                    c.yview_moveto(0)                       # pin view to top

            inner_frame.bind('<Configure>', _update_sb)

            # Track which canvas the mouse is over for wheel routing
            outer.bind('<Enter>', lambda e, c=cvs: setattr(self, '_active_canvas', c))

            cvs.grid(row=0, column=0, sticky='nsew')
            # sb starts hidden; _update_sb shows it only on overflow

            self._col_frames.append(outer)
            self._col_inner_frames.append(inner_frame)
            
        self.root.bind_all('<MouseWheel>', self._on_mousewheel)

        # Populate robots (ordered by col_index, row_index)
        for r_id, r_name, col_idx, row_idx in self.db.get_robots():
            safe_col = min(max(int(col_idx), 0), len(COLUMN_NAMES) - 2)  # exclude alarm log col
            self._create_robot_card(r_id, r_name, safe_col)

    # ── Alarm Log Panel ───────────────────────────────────────────────────────

    def _build_alarm_log_panel(self, outer_frame):
        """Build a scrollable alarm/warning message list inside the Message Alarm log column."""
        col_bg = '#f8f9fa'

        inner_wrap = tk.Frame(outer_frame, bg=col_bg)
        inner_wrap.grid(row=1, column=0, sticky='nsew')
        inner_wrap.rowconfigure(0, weight=1)
        inner_wrap.columnconfigure(0, weight=1)

        cvs = tk.Canvas(inner_wrap, bg=col_bg, highlightthickness=0)
        sb  = ttk.Scrollbar(inner_wrap, orient='vertical', command=cvs.yview)
        msg_frame = tk.Frame(cvs, bg=col_bg)
        cwin = cvs.create_window((0, 0), window=msg_frame, anchor='nw')
        cvs.configure(yscrollcommand=sb.set)

        cvs.bind('<Configure>', lambda e, c=cvs, w=cwin: c.itemconfig(w, width=e.width))

        def _update_sb(e=None, c=cvs, s=sb):
            c.configure(scrollregion=c.bbox('all') or (0, 0, 0, 0))
            c.update_idletasks()
            bb = c.bbox('all')
            if bb and bb[3] > c.winfo_height():
                s.grid(row=0, column=1, sticky='ns')
            else:
                s.grid_remove()
                c.yview_moveto(0)

        msg_frame.bind('<Configure>', _update_sb)
        outer_frame.bind('<Enter>', lambda e, c=cvs: setattr(self, '_active_canvas', c))
        cvs.grid(row=0, column=0, sticky='nsew')

        # Fetch alarm data
        alarms = self.db.get_alarm_messages()

        if not alarms:
            tk.Label(msg_frame, text="No alarm / warning",
                     font=('Tahoma', 12, 'italic'), fg='#adb5bd', bg=col_bg,
                     wraplength=200, justify=tk.CENTER
                     ).pack(pady=20, padx=10)
        else:
            for robot_name, tab_index, value, limit_val, warn_val, status in alarms:
                joint_name = f"JT#{tab_index + 1}"
                if status == 'error':
                    threshold = limit_val
                    msg = f" {robot_name} {joint_name} Sucking Voltage Alarm >= {threshold}"
                    fg     = '#b71c1c'
                    row_bg = '#ffcdd2'
                else:
                    threshold = warn_val
                    msg = f" {robot_name} {joint_name} Sucking Voltage Warning >= {threshold}"
                    fg     = '#e65100'
                    row_bg = '#fff9c4'

                row = tk.Frame(msg_frame, bg=row_bg,
                               highlightbackground=fg, highlightthickness=1)
                row.pack(fill=tk.X, padx=6, pady=3)


                tk.Label(row, text=msg, font=('Tahoma', 9, 'bold'),
                         fg=fg, bg=row_bg, justify=tk.LEFT, anchor='w'
                         ).pack(side=tk.LEFT, padx=6, pady=5, fill=tk.X, expand=True)

    def _create_robot_card(self, robot_id, robot_name, col_idx):
        if self._col_inner_frames[col_idx] is None:
            return  # placeholder column (e.g. Message Alarm log)
        parent   = self._col_inner_frames[col_idx]
        status   = self.db.check_robot_status(robot_id)
        
        if status == 'error':
            card_bg = '#fff4f4'
            card_bd = '#ffcdd2'
            name_fg = '#d32f2f'
        elif status == 'warning':
            card_bg = '#fff9c4'
            card_bd = '#fff176'
            name_fg = '#f57f17'
        else:
            card_bg = '#ffffff'
            card_bd = '#ced4da'
            name_fg = '#212529'

        card = tk.Frame(parent, bg=card_bg, highlightbackground=card_bd, highlightthickness=1)
        card.pack(fill=tk.X, padx=5, pady=5)

        # Header area of card
        top_bar = tk.Frame(card, bg=card_bg)
        top_bar.pack(fill=tk.X, padx=5, pady=2)

        # Drag handle (small icon instead of full bar)
        drag_btn = tk.Label(top_bar, text="☰", font=('Tahoma', 15), bg=card_bg, fg='#adb5bd', cursor='fleur')
        drag_btn.pack(side=tk.LEFT, padx=4)

        # Robot name
        name_lbl = tk.Label(top_bar, text=robot_name, font=('Tahoma', 14, 'bold'), bg=card_bg, fg=name_fg)
        name_lbl.pack(side=tk.LEFT, padx=5)

        # Content/Action area
        act_bar = tk.Frame(card, bg=card_bg)
        act_bar.pack(fill=tk.X, padx=5, pady=(0, 6))

        tk.Button(act_bar, text="View Graph", font=('Tahoma', 11, 'bold'),
                  bg='#e3f2fd', fg='#1565c0', relief=tk.FLAT, cursor='hand2',
                  command=lambda rid=robot_id, rn=robot_name: self.open_tracking_ui(rid, rn)
                  ).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 2))

        tk.Button(act_bar, text="Edit", font=('Tahoma', 10),
                  bg='#f8f9fa', fg='#495057', relief=tk.FLAT, bd=1, cursor='hand2',
                  command=lambda rid=robot_id, rn=robot_name: self.edit_robot(rid, rn)
                  ).pack(side=tk.LEFT, fill=tk.X, padx=2)

        tk.Button(act_bar, text="Del", font=('Tahoma', 10),
                  bg='#ffebee', fg='#c62828', relief=tk.FLAT, bd=1, cursor='hand2',
                  command=lambda rid=robot_id, rn=robot_name: self.confirm_delete_robot(rid, rn)
                  ).pack(side=tk.LEFT, fill=tk.X, padx=(2, 0))

        # Store card data
        card_obj = {'id': robot_id, 'name': robot_name, 'widget': card}
        self._cards[col_idx].append(card_obj)

        drag_btn.bind('<ButtonPress-1>', lambda e, c=card_obj, col=col_idx: self._press_card(e, c, col))

    def _on_mousewheel(self, event):
        c = getattr(self, '_active_canvas', None)
        if c:
            try:
                bb = c.bbox('all')
                # Only scroll when content actually overflows the canvas
                if bb and bb[3] > c.winfo_height():
                    c.yview_scroll(int(-1 * (event.delta / 120)), 'units')
            except:
                pass

    # ── Drag & Drop with Reordering ───────────────────────────────────────────

    def _press_card(self, event, card_obj, col_idx):
        self._drag_start_pos = (event.x_root, event.y_root)
        self._drag_card      = card_obj
        self._source_col     = col_idx
        self._drag_started   = False
        self._drag_ghost     = None
        self._curr_drop_col  = None
        self._curr_drop_idx  = None
        self._placeholder    = None
        self.root.bind('<B1-Motion>',      self._on_drag_motion)
        self.root.bind('<ButtonRelease-1>', self._on_drag_release)

    def _on_drag_motion(self, event):
        if not self._drag_card:
            return
        sx, sy = self._drag_start_pos
        if not self._drag_started:
            if abs(event.x_root - sx) < 6 and abs(event.y_root - sy) < 6:
                return
            self._drag_started = True
            
            # Create Ghost
            ghost = tk.Toplevel(self.root)
            ghost.overrideredirect(True)
            ghost.attributes('-alpha', 0.85)
            ghost.attributes('-topmost', True)
            tk.Label(ghost, text=f" ☰  {self._drag_card['name']} ",
                     font=('Tahoma', 13, 'bold'),
                     bg='#ffffff', fg='#333333',
                     highlightbackground='#1e88e5', highlightthickness=2,
                     padx=10, pady=8).pack()
            self._drag_ghost = ghost
            
            # Hide Original and Create Placeholder
            self._drag_card['widget'].pack_forget()
            self._placeholder = tk.Frame(self.root, bg='#bbdefb', bd=2, relief=tk.FLAT, height=60)
            self._curr_drop_col = self._source_col
            self._curr_drop_idx = self._cards[self._source_col].index(self._drag_card)
            self._render_col(self._source_col)

        if self._drag_ghost:
            self._drag_ghost.geometry(f"+{event.x_root - 30}+{event.y_root - 15}")
        
        target_col = self._get_col_at(event.x_root, event.y_root)
        if target_col is not None:
            insert_idx = self._get_insert_idx(target_col, event.y_root)
            if target_col != self._curr_drop_col or insert_idx != self._curr_drop_idx:
                old_col = self._curr_drop_col
                self._curr_drop_col = target_col
                self._curr_drop_idx = insert_idx
                if old_col is not None and old_col != target_col:
                    self._render_col(old_col)
                self._render_col(target_col)

    def _get_insert_idx(self, target_col, y_root):
        idx = 0
        for i, card_obj in enumerate(self._cards[target_col]):
            if card_obj == self._drag_card:
                continue
            sw = card_obj['widget']
            try:
                sy = sw.winfo_rooty()
                sh = sw.winfo_height()
                if y_root < sy + (sh / 2):
                    return idx
                idx += 1
            except:
                pass
        return idx

    def _render_col(self, col_idx):
        if getattr(self, '_drag_ghost', None) and self._placeholder:
            self._placeholder.pack_forget()
            
        for c in self._cards[col_idx]:
            c['widget'].pack_forget()
            
        parent_frame = self._col_inner_frames[col_idx]
        visual_idx = 0
        is_drop_col = (col_idx == self._curr_drop_col)
        
        for c in self._cards[col_idx]:
            if c == getattr(self, '_drag_card', None):
                continue
            if is_drop_col and visual_idx == self._curr_drop_idx and self._placeholder:
                self._placeholder.pack(in_=parent_frame, fill=tk.X, padx=5, pady=5)
            c['widget'].pack(in_=parent_frame, fill=tk.X, padx=5, pady=5)
            visual_idx += 1
            
        if is_drop_col and visual_idx == self._curr_drop_idx and self._placeholder:
            self._placeholder.pack(in_=parent_frame, fill=tk.X, padx=5, pady=5)

    def _on_drag_release(self, event):
        self.root.unbind('<B1-Motion>')
        self.root.unbind('<ButtonRelease-1>')

        if getattr(self, '_drag_ghost', None):
            self._drag_ghost.destroy()
            self._drag_ghost = None

        if getattr(self, '_placeholder', None):
            self._placeholder.pack_forget()
            self._placeholder.destroy()
            self._placeholder = None

        if self._drag_started and self._drag_card:
            target_col = self._curr_drop_col if self._curr_drop_col is not None else self._source_col
            insert_idx = self._curr_drop_idx if self._curr_drop_idx is not None else len(self._cards[self._source_col]) - 1

            # Remove from source list
            drag_card = self._drag_card
            self._cards[self._source_col].remove(drag_card)

            # Destroy old widget (it belongs to old parent, cannot be re-parented in tkinter)
            drag_card['widget'].destroy()
            drag_card['widget'] = None

            # Insert placeholder dict into target list at correct position
            self._cards[target_col].insert(insert_idx, drag_card)

            # Rebuild all cards in affected columns (destroy + recreate)
            cols_to_rebuild = {target_col, self._source_col}
            for col in cols_to_rebuild:
                # Collect card info before destroying
                cards_info = [(c['id'], c['name']) for c in self._cards[col]]
                # Clear dicts
                for c in self._cards[col]:
                    if c['widget'] is not None:
                        c['widget'].destroy()
                        c['widget'] = None
                self._cards[col] = []
                # Recreate fresh cards
                for r_id, r_name in cards_info:
                    self._create_robot_card(r_id, r_name, col)

            # Update DB
            updates = []
            for c_idx in range(len(COLUMN_NAMES)):
                for r_idx, c in enumerate(self._cards[c_idx]):
                    updates.append((c_idx, r_idx, c['id']))
            self.db.update_robot_order(updates)

        else:
            # Drag was cancelled or not started – just re-show original card
            if self._drag_card:
                card = self._drag_card
                parent_frame = self._col_inner_frames[self._source_col]
                card['widget'].pack(in_=parent_frame, fill=tk.X, padx=5, pady=5)
                self._render_col(self._source_col)

        self._drag_card     = None
        self._source_col    = None
        self._drag_started  = False
        self._curr_drop_col = None
        self._curr_drop_idx = None

    def _rebind_dnd_for_column(self, col_idx):
        """Rebind drag handles for all cards in a column. col_idx is current position."""
        for c in self._cards[col_idx]:
            try:
                top_bar  = c['widget'].winfo_children()[0]
                drag_btn = top_bar.winfo_children()[0]
                drag_btn.bind('<ButtonPress-1>', lambda e, co=c, cidx=col_idx: self._press_card(e, co, cidx))
            except Exception:
                pass

    def _get_col_at(self, x_root, y_root):
        for i, frame in enumerate(self._col_frames):
            # Skip placeholder columns (e.g. Message Alarm log) – they have no inner frame
            if self._col_inner_frames[i] is None:
                continue
            try:
                fx = frame.winfo_rootx()
                fy = frame.winfo_rooty()
                fw = frame.winfo_width()
                fh = frame.winfo_height()
                if fx <= x_root <= fx + fw and fy <= y_root <= fy + fh:
                    return i
            except:
                pass
        return None

    def _highlight_col(self, x_root, y_root):
        target = self._get_col_at(x_root, y_root)
        for i, hdr in enumerate(self._col_headers):
            hdr.config(bg=COLUMN_HDR_HIGH[i] if i == target else COLUMN_HDR_BG[i])

    def _clear_col_highlight(self):
        for i, hdr in enumerate(self._col_headers):
            hdr.config(bg=COLUMN_HDR_BG[i])

    # ── Add Robot ─────────────────────────────────────────────────────────────

    def add_robot(self):
        top = tk.Toplevel(self.root)
        top.withdraw()
        top.title("Add Robot")

        mf = tk.Frame(top, bg='#ffffff', padx=30, pady=20)
        mf.pack(expand=True, fill=tk.BOTH)

        tk.Label(mf, text="Robot name:", font=('Tahoma', 16, 'bold'), bg='#ffffff', fg='#333333').pack(anchor=tk.W, pady=(0, 5))
        name_entry = tk.Entry(mf, font=('Tahoma', 18), justify='center', bg='#f8f9fa', relief=tk.SOLID, bd=1)
        name_entry.pack(fill=tk.X, pady=(0, 15), ipady=4)
        name_entry.focus_set()

        tk.Label(mf, text="Column:", font=('Tahoma', 16, 'bold'), bg='#ffffff', fg='#333333').pack(anchor=tk.W, pady=(0, 5))
        col_var = tk.IntVar(value=0)
        # Exclude the last column (Message Alarm log) from robot assignment
        assignable_cols = COLUMN_NAMES[:-1]
        for i, cname in enumerate(assignable_cols):
            tk.Radiobutton(mf, text=cname, variable=col_var, value=i,
                           font=('Tahoma', 13), bg='#ffffff', fg='#495057', activebackground='#ffffff', selectcolor='#ffffff'
                           ).pack(anchor=tk.W, padx=5)

        bf = tk.Frame(mf, bg='#ffffff')
        bf.pack(fill=tk.X, pady=(20, 0))

        def confirm_add():
            name = name_entry.get().strip()
            if not name:
                self.show_error_dialog("Error", "Robot name cannot be empty.", parent=top)
                return
            result = self.db.add_robot(name, col_var.get())
            if result is None:
                self.show_error_dialog("Duplicate Name",
                    f"'{name}' already exists. Please choose a different name.",
                    bold_part=f"'{name}'", parent=top)
                return
            top.destroy()
            self.show_main_menu()

        tk.Button(bf, text="Save", font=('Tahoma', 13, 'bold'), bg='#1e88e5', fg='white', relief=tk.FLAT, cursor='hand2', command=confirm_add).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 5))
        tk.Button(bf, text="Cancel", font=('Tahoma', 13, 'bold'), bg='#e0e0e0', fg='#333333', relief=tk.FLAT, cursor='hand2', command=top.destroy).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(5, 0))
        name_entry.bind('<Return>', lambda e: confirm_add())

        self.center_window(top)
        top.transient(self.container.winfo_toplevel())
        top.grab_set()

    # ── Edit Robot ────────────────────────────────────────────────────────────

    def edit_robot(self, robot_id, current_name):
        top = tk.Toplevel(self.container)
        top.withdraw()
        top.title("Edit Robot")

        mf = tk.Frame(top, bg='#ffffff', padx=30, pady=20)
        mf.pack(expand=True, fill=tk.BOTH)

        tk.Label(mf, text="Edit robot name:", font=('Tahoma', 16, 'bold'), bg='#ffffff', fg='#333333').pack(anchor=tk.W, pady=(0, 5))
        name_entry = tk.Entry(mf, font=('Tahoma', 18), justify='center', bg='#f8f9fa', relief=tk.SOLID, bd=1)
        name_entry.pack(fill=tk.X, pady=(0, 15), ipady=4)
        name_entry.insert(0, current_name)
        name_entry.focus_set()
        name_entry.select_range(0, tk.END)

        bf = tk.Frame(mf, bg='#ffffff')
        bf.pack(fill=tk.X, pady=(20, 0))

        def confirm_edit():
            name = name_entry.get().strip()
            if not name:
                self.show_error_dialog("Error", "Robot name cannot be empty.", parent=top)
                return
            success = self.db.update_robot_name(robot_id, name)
            if not success:
                self.show_error_dialog("Duplicate Name",
                    f"'{name}' already exists. Please choose a different name.",
                    bold_part=f"'{name}'", parent=top)
                return
            top.destroy()
            self.show_main_menu()

        tk.Button(bf, text="Save", font=('Tahoma', 13, 'bold'), bg='#1e88e5', fg='white', relief=tk.FLAT, cursor='hand2', command=confirm_edit).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 5))
        tk.Button(bf, text="Cancel", font=('Tahoma', 13, 'bold'), bg='#e0e0e0', fg='#333333', relief=tk.FLAT, cursor='hand2', command=top.destroy).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(5, 0))
        name_entry.bind('<Return>', lambda e: confirm_edit())

        self.center_window(top)
        top.transient(self.container.winfo_toplevel())
        top.grab_set()

    # ── Delete Robot ──────────────────────────────────────────────────────────

    def confirm_delete_robot(self, robot_id, robot_name):
        # ── ตรวจสอบรหัสผ่านก่อน ──
        if not ask_password(self.root, center_fn=self.center_window):
            return

        dlg = tk.Toplevel(self.root)
        dlg.withdraw()
        dlg.title("Confirm Delete Robot")
        bg = dlg.cget('bg')

        mf = tk.Frame(dlg, bg=bg)
        mf.pack(expand=True, fill=tk.BOTH, padx=30, pady=30)

        row = tk.Frame(mf, bg=bg)
        row.pack(pady=(0, 20))
        tk.Label(row, text="Are you sure you want to delete robot ", font=('Tahoma', 16), bg=bg).pack(side=tk.LEFT)
        tk.Label(row, text=f"'{robot_name}'", font=('Tahoma', 16, 'bold'), fg='red', bg=bg).pack(side=tk.LEFT)
        tk.Label(row, text="?", font=('Tahoma', 16), bg=bg).pack(side=tk.LEFT)

        tk.Label(mf, text="WARNING: All measurement data will be lost permanently!",
                 font=('Tahoma', 12, 'bold'), fg='red', bg=bg).pack(pady=(0, 20))

        bf = tk.Frame(mf, bg=bg)
        bf.pack()

        def on_yes():
            self.db.delete_robot(robot_id)
            dlg.destroy()
            self.show_main_menu()

        tk.Button(bf, text="Yes, Delete", bg='red', fg='white',
                  font=('Tahoma', 14, 'bold'), width=12, relief=tk.FLAT, cursor='hand2', command=on_yes).pack(side=tk.LEFT, padx=10)
        tk.Button(bf, text="Cancel", font=('Tahoma', 14, 'bold'), bg='#e0e0e0', fg='#333333',
                  width=12, relief=tk.FLAT, cursor='hand2', command=dlg.destroy).pack(side=tk.LEFT, padx=10)

        self.center_window(dlg)
        dlg.transient(self.root)
        dlg.grab_set()

    # ── Open Tracking ─────────────────────────────────────────────────────────

    def open_tracking_ui(self, robot_id, robot_name):
        if self.current_screen:
            self.current_screen.destroy()
        self.current_screen = DashboardApp(
            self.container, robot_id, robot_name, self.db, self.show_main_menu)
        self.current_screen.pack(expand=True, fill=tk.BOTH)


if __name__ == "__main__":
    # Must be called before tk.Tk() so Windows taskbar picks up the icon
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            'mycompany.robotdashboard.monitor.v1')
    except Exception:
        pass
    root = tk.Tk()
    app = MainApp(root)
    root.mainloop()

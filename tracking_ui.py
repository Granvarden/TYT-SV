import tkinter as tk
from tkinter import ttk, filedialog
import csv
import os
import sys
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.dates as mdates
from matplotlib.lines import Line2D
from datetime import datetime, date, timedelta
from tkcalendar import Calendar
from auth import ask_password

# Set matplotlib font for Thai language support
plt.rcParams['font.family'] = 'Tahoma'

def resource_path(relative_path):
    """Get absolute path to resource, works for dev and PyInstaller .exe"""
    try:
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

class DashboardApp(ttk.Frame):
    def __init__(self, parent, robot_id, robot_name, db, on_back_callback, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        self.parent = parent
        self.robot_id = robot_id
        self.robot_name = robot_name
        self.db = db
        self.on_back_callback = on_back_callback
        
        self.icon_file = resource_path("logo.ico")
        self.current_date_var = tk.StringVar(value=date.today().strftime('%d/%m/%Y'))
        
        self.tab_data = {i: {'x': [], 'y': [], 'desc': [], 'limit': None, 'warning': None} for i in range(6)}
        self.view_start_idx = {i: None for i in range(6)}
        self.load_data()
        self.current_tab_index = 0
        self.setup_ui()

    def load_data(self):
        limits = self.db.get_limits(self.robot_id)
        for row in limits:
            tab_index = row[0]
            self.tab_data[tab_index]['limit'] = row[1]
            self.tab_data[tab_index]['warning'] = row[2] if len(row) > 2 else None
            
        for i in range(6):
            measurements = self.db.get_measurements(self.robot_id, i)
            for record_date_str, value, desc in measurements:
                self.tab_data[i]['x'].append(datetime.strptime(record_date_str, '%Y-%m-%d').date())
                self.tab_data[i]['y'].append(value)
                self.tab_data[i]['desc'].append(desc)

    def setup_ui(self):
        self.main_wrapper = tk.Frame(self, bg='#ffffff')
        self.main_wrapper.pack(expand=True, fill=tk.BOTH)

        self.header_frame = tk.Frame(self.main_wrapper, bg='#ffffff', pady=10)
        self.header_frame.pack(side=tk.TOP, fill=tk.X)

        self.back_btn = tk.Button(self.header_frame, text="⬅ Back", 
                                  font=('Tahoma', 13, 'bold'), bg='#e0e0e0', fg='#333333',
                                  relief=tk.FLAT, cursor='hand2', padx=12, pady=4,
                                  command=self._on_back)
        self.back_btn.pack(side=tk.LEFT, padx=20)

        self.header_label = tk.Label(self.header_frame, text=f"{self.robot_name}", font=('Tahoma', 22, 'bold'), fg='#333333', bg='#ffffff')
        self.header_label.pack(side=tk.LEFT, padx=10)

        self.content_frame = tk.Frame(self.main_wrapper, bg='#ffffff')
        self.content_frame.pack(expand=True, fill=tk.BOTH, padx=10, pady=(0, 10))

        # ---------------- RIGHT PANEL ----------------
        self.form_frame = tk.Frame(self.content_frame, bg='#ffffff', highlightbackground='#ced4da', highlightthickness=1)
        self.form_frame.pack(side=tk.RIGHT, fill=tk.Y, pady=5, padx=5)

        graph_area = tk.Frame(self.content_frame, bg='#ffffff', highlightbackground='#ced4da', highlightthickness=1)
        graph_area.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=(0, 5), pady=5)
        
        tab_bar = tk.Frame(graph_area, bg='#f8f9fa')
        tab_bar.pack(side=tk.TOP, fill=tk.X)
        
        filter_bar = self._create_filter_bar(graph_area, is_overview=False)
        filter_bar.pack(side=tk.TOP, fill=tk.X)
        
        self.tab_content_area = tk.Frame(graph_area, bg='#ffffff')
        self.tab_content_area.pack(side=tk.TOP, expand=True, fill=tk.BOTH)

        # Form Content tighter layout
        tk.Label(self.form_frame, text="-- Record --", font=('Tahoma', 16, 'bold'), bg='#ffffff', fg='#333333').pack(anchor=tk.N, pady=(10, 5))
        
        self.cal_btn = tk.Button(self.form_frame, text="📅 Calendar", font=('Tahoma', 12, 'bold'), bg='#e0e0e0', fg='#333333', relief=tk.FLAT, cursor='hand2', command=self.open_calendar)
        self.cal_btn.pack(fill=tk.X, padx=10, pady=(0, 5))
        
        self.x_input = tk.Entry(self.form_frame, textvariable=self.current_date_var, state="readonly", justify='center', font=('Tahoma', 14), bg='#f8f9fa', relief=tk.SOLID, bd=1)
        self.x_input.pack(fill=tk.X, padx=10, pady=(0, 10), ipady=4)
        
        tk.Label(self.form_frame, text="Measurement (Y):", font=('Tahoma', 12), bg='#ffffff', fg='#495057').pack(anchor=tk.W, padx=10)
        self.y_input = tk.Entry(self.form_frame, font=('Tahoma', 14), justify='center', relief=tk.SOLID, bd=1)
        self.y_input.pack(fill=tk.X, padx=10, pady=(0, 10), ipady=4)
        
        tk.Label(self.form_frame, text="Description:", font=('Tahoma', 12), bg='#ffffff', fg='#495057').pack(anchor=tk.W, padx=10)
        desc_frame = tk.Frame(self.form_frame, bg='#ffffff')
        desc_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        
        self.desc_input = tk.Text(desc_frame, font=('Tahoma', 12), height=3, width=20, relief=tk.SOLID, bd=1)
        desc_scroll = ttk.Scrollbar(desc_frame, command=self.desc_input.yview)
        self.desc_input.configure(yscrollcommand=desc_scroll.set)
        self.desc_input.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        desc_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        btn_frame1 = tk.Frame(self.form_frame, bg='#ffffff')
        btn_frame1.pack(fill=tk.X, padx=10, pady=(0, 5))
        self.add_btn = tk.Button(btn_frame1, text="Save", font=('Tahoma', 12, 'bold'), bg='#1e88e5', fg='white', relief=tk.FLAT, cursor='hand2', command=self.add_point)
        self.add_btn.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 3))
        self.del_btn = tk.Button(btn_frame1, text="Del", font=('Tahoma', 12, 'bold'), bg='#ffebee', fg='#c62828', relief=tk.FLAT, cursor='hand2', command=self.delete_point)
        self.del_btn.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(3, 0))
        
        tk.Frame(self.form_frame, height=1, bg='#e0e0e0').pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(self.form_frame, text="-- Thresholds --", font=('Tahoma', 16, 'bold'), bg='#ffffff', fg='#333333').pack(anchor=tk.N, pady=(0, 5))
        
        tk.Label(self.form_frame, text="Alarm value (Red):", font=('Tahoma', 12), bg='#ffffff', fg='#495057').pack(anchor=tk.W, padx=10)
        lim_frame = tk.Frame(self.form_frame, bg='#ffffff')
        lim_frame.pack(fill=tk.X, padx=10, pady=(0, 5))
        self.limit_input = tk.Entry(lim_frame, font=('Tahoma', 14), justify='center', relief=tk.SOLID, bd=1)
        self.limit_input.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=4)
        self.limit_btn = tk.Button(lim_frame, text="Set", font=('Tahoma', 11, 'bold'), bg='#e0e0e0', fg='#333333', relief=tk.FLAT, cursor='hand2', command=self.set_limit_value)
        self.limit_btn.pack(side=tk.RIGHT, padx=(5, 0), ipady=1)

        tk.Label(self.form_frame, text="Warning value (Yellow):", font=('Tahoma', 12), bg='#ffffff', fg='#495057').pack(anchor=tk.W, padx=10)
        warn_frame = tk.Frame(self.form_frame, bg='#ffffff')
        warn_frame.pack(fill=tk.X, padx=10, pady=(0, 5))
        self.warning_input = tk.Entry(warn_frame, font=('Tahoma', 14), justify='center', relief=tk.SOLID, bd=1)
        self.warning_input.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=4)
        self.warn_btn = tk.Button(warn_frame, text="Set", font=('Tahoma', 11, 'bold'), bg='#e0e0e0', fg='#333333', relief=tk.FLAT, cursor='hand2', command=self.set_warning_value)
        self.warn_btn.pack(side=tk.RIGHT, padx=(5, 0), ipady=1)

        tk.Frame(self.form_frame, height=1, bg='#e0e0e0').pack(fill=tk.X, padx=10, pady=10)

        tk.Label(self.form_frame, text="-- Actions --", font=('Tahoma', 16, 'bold'), bg='#ffffff', fg='#333333').pack(anchor=tk.N, pady=(0, 5))
        
        self.overview_btn = tk.Button(self.form_frame, text="📈 Overview All", font=('Tahoma', 12, 'bold'), bg='#e3f2fd', fg='#1565c0', relief=tk.FLAT, cursor='hand2', command=self.open_overview)
        self.overview_btn.pack(fill=tk.X, padx=10, pady=(0, 5))
        
        action_btn_frame = tk.Frame(self.form_frame, bg='#ffffff')
        action_btn_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        self.export_btn = tk.Button(action_btn_frame, text="Export CSV", font=('Tahoma', 11, 'bold'), bg='#e0e0e0', fg='#333333', relief=tk.FLAT, cursor='hand2', command=self.export_csv)
        self.export_btn.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 3))

        self.clear_btn = tk.Button(action_btn_frame, text="Clear Graph", font=('Tahoma', 11), bg='#ffebee', fg='#c62828', relief=tk.FLAT, cursor='hand2', command=self.clear_graph)
        self.clear_btn.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(3, 0))

        self.figures_list = []
        self.axes_list = []
        self.canvas_list = []
        
        self.tab_buttons = []
        self.tab_frames = []
        
        for i in range(6):
            btn = tk.Button(tab_bar, text=f"JT.{i+1}", width=6, height=1,
                            relief=tk.FLAT, bd=2, pady=5, cursor='hand2',
                            command=lambda idx=i: self.select_tab(idx))
            btn.pack(side=tk.LEFT, padx=(0, 2), pady=(2, 0))
            self.tab_buttons.append(btn)
            
            tab_frame = tk.Frame(self.tab_content_area)
            self.tab_frames.append(tab_frame)
            
            fig = Figure(figsize=(8, 5), dpi=100)
            fig.subplots_adjust(bottom=0.15, right=0.96, left=0.08)
            ax = fig.add_subplot(111)
            canvas = FigureCanvasTkAgg(fig, master=tab_frame)
            canvas_widget = canvas.get_tk_widget()
            canvas_widget.pack(expand=True, fill=tk.BOTH)
            canvas.mpl_connect('pick_event', self.on_pick)
            canvas.mpl_connect('motion_notify_event', self.on_hover)
            
            self.figures_list.append(fig)
            self.axes_list.append(ax)
            self.canvas_list.append(canvas)
            
            nav_frame = tk.Frame(tab_frame, bg='#ffffff')
            nav_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=5, padx=10)
            
            btn_prev = tk.Button(nav_frame, text="◀ Previous", font=('Tahoma', 11), bg='#e0e0e0', fg='#333333', relief=tk.FLAT, cursor='hand2', 
                                 repeatdelay=300, repeatinterval=100, command=lambda idx=i: self.scroll_graph(idx, -1))
            btn_prev.pack(side=tk.LEFT, padx=10)
            
            btn_next = tk.Button(nav_frame, text="Next ▶", font=('Tahoma', 11), bg='#e0e0e0', fg='#333333', relief=tk.FLAT, cursor='hand2', 
                                 repeatdelay=300, repeatinterval=100, command=lambda idx=i: self.scroll_graph(idx, 1))
            btn_next.pack(side=tk.RIGHT, padx=10)
            
            self.update_graph(i)
            
        self.select_tab(0)
        # Clear form on entry so no stale data is shown
        self.y_input.delete(0, tk.END)
        self.desc_input.delete('1.0', tk.END)
        self.limit_input.delete(0, tk.END)
        self.warning_input.delete(0, tk.END)
        
        self.y_input.bind('<Return>', lambda e: self.add_point())
        self.limit_input.bind('<Return>', lambda e: self.set_limit_value())
        self.warning_input.bind('<Return>', lambda e: self.set_warning_value())
        
        toplevel = self.winfo_toplevel()
        self._left_bind_id  = toplevel.bind('<Left>',  self._on_left_arrow,  add='+')
        self._right_bind_id = toplevel.bind('<Right>', self._on_right_arrow, add='+')
        
        # After the window is fully laid out, force a redraw so the graph fills the correct area
        self.after(1, self._initial_redraw)

    def _on_back(self):
        """Clean up keyboard bindings before navigating back."""
        try:
            toplevel = self.winfo_toplevel()
            if hasattr(self, '_left_bind_id'):
                toplevel.unbind('<Left>', self._left_bind_id)
            if hasattr(self, '_right_bind_id'):
                toplevel.unbind('<Right>', self._right_bind_id)
        except Exception:
            pass
        self.on_back_callback()

    def _on_left_arrow(self, event):
        try:
            if not self.winfo_exists() or not self.winfo_viewable():
                return
        except tk.TclError:
            return
            
        if event.widget.winfo_class() in ('Entry', 'Text', 'TCombobox'):
            return
            
        if hasattr(self, 'overview_frame') and self.overview_frame.winfo_exists() and self.overview_frame.winfo_viewable():
            self.scroll_overview(-1)
        else:
            self.scroll_graph(self.current_tab_index, -1)

    def _on_right_arrow(self, event):
        try:
            if not self.winfo_exists() or not self.winfo_viewable():
                return
        except tk.TclError:
            return
            
        if event.widget.winfo_class() in ('Entry', 'Text', 'TCombobox'):
            return
            
        if hasattr(self, 'overview_frame') and self.overview_frame.winfo_exists() and self.overview_frame.winfo_viewable():
            self.scroll_overview(1)
        else:
            self.scroll_graph(self.current_tab_index, 1)

    def scroll_graph(self, tab_index, direction):
        x_data = self.tab_data[tab_index]['x']
        total_points = len(x_data)
        if total_points <= 12:
            return
            
        current_start = self.view_start_idx[tab_index]
        if current_start is None:
            current_start = max(0, total_points - 12)
            
        if direction == -1: # Previous (Older data implies shifting left -> start_idx decreases)
            self.view_start_idx[tab_index] = max(0, current_start - 1)
        else: # Next (Newer data implies shifting right -> start_idx increases)
            self.view_start_idx[tab_index] = min(max(0, total_points - 12), current_start + 1)
            
        self.update_graph(tab_index)

    def _initial_redraw(self):
        """Force layout then redraw the active tab at correct dimensions."""
        self.update_idletasks()
        idx = self.current_tab_index
        self.canvas_list[idx].draw()

    def select_tab(self, index):
        self.current_tab_index = index
        for i, frame in enumerate(self.tab_frames):
            if i == index:
                frame.pack(expand=True, fill=tk.BOTH)
            else:
                frame.pack_forget()
        self.update_tab_styles()
        self.check_existing_data()
        
    def update_tab_styles(self):
        for i, btn in enumerate(self.tab_buttons):
            limit_val = self.tab_data[i]['limit']
            warn_val = self.tab_data[i]['warning']
            y_data = self.tab_data[i]['y']
            
            status = 'normal'
            if y_data:
                latest_y = y_data[-1]
                if limit_val is not None and latest_y >= limit_val:
                    status = 'error'
                elif warn_val is not None and latest_y >= warn_val:
                    status = 'warning'
                    
            if status == 'error':
                bg_color = '#ffcdd2'
                fg_color = '#c62828'
            elif status == 'warning':
                bg_color = '#fff9c4'
                fg_color = '#f57f17'
            else:
                bg_color = '#e9ecef'
                fg_color = '#495057'
                
            if i == self.current_tab_index:
                if status == 'normal':
                    bg_color = '#ffffff'
                    fg_color = '#1e88e5'
                elif status == 'error':
                    bg_color = '#d32f2f'
                    fg_color = '#ffffff'
                elif status == 'warning':
                    bg_color = '#fbc02d'
                    fg_color = '#000000'
                btn.config(relief=tk.FLAT, bg=bg_color, fg=fg_color, font=('Tahoma', 16, 'bold'))
            else:
                btn.config(relief=tk.FLAT, bg=bg_color, fg=fg_color, font=('Tahoma', 16))

    def open_overview(self):
        self.content_frame.pack_forget()
        self.header_label.config(text=f"Overview: {self.robot_name}")
        self.back_btn.config(command=self.close_overview)
        
        self.overview_frame = tk.Frame(self.main_wrapper, bg='#ffffff')
        self.overview_frame.pack(expand=True, fill=tk.BOTH, padx=10, pady=10)
        
        filter_bar = self._create_filter_bar(self.overview_frame, is_overview=True)
        filter_bar.pack(side=tk.TOP, fill=tk.X, pady=(0, 5))
        
        self.overview_start_idx = {i: None for i in range(6)}
        
        self.overview_fig = Figure(figsize=(6, 3.5), dpi=100)
        self.overview_fig.subplots_adjust(hspace=0.5, wspace=0.35, left=0.08, right=0.95, top=0.92, bottom=0.18)
        self.overview_fig.patch.set_facecolor('#ffffff')
        
        self.overview_axs = [self.overview_fig.add_subplot(2, 3, i+1) for i in range(6)]
        
        self.overview_canvas = FigureCanvasTkAgg(self.overview_fig, master=self.overview_frame)
        canvas_widget = self.overview_canvas.get_tk_widget()
        canvas_widget.pack(expand=True, fill=tk.BOTH, padx=10, pady=5)
        
        nav_frame = tk.Frame(self.overview_frame, bg='#ffffff')
        nav_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=5, padx=20)
        btn_prev = tk.Button(nav_frame, text="◀ Previous", font=('Tahoma', 11), bg='#e0e0e0', fg='#333333', relief=tk.FLAT, cursor='hand2', 
                             repeatdelay=300, repeatinterval=100, command=lambda: self.scroll_overview(-1))
        btn_prev.pack(side=tk.LEFT, padx=10)
        btn_next = tk.Button(nav_frame, text="Next ▶", font=('Tahoma', 11), bg='#e0e0e0', fg='#333333', relief=tk.FLAT, cursor='hand2', 
                             repeatdelay=300, repeatinterval=100, command=lambda: self.scroll_overview(1))
        btn_next.pack(side=tk.RIGHT, padx=10)
        
        self.update_overview_graphs()

    def scroll_overview(self, direction):
        for i in range(6):
            x_data = self.tab_data[i]['x']
            total = len(x_data)
            if total > 12:
                curr = self.overview_start_idx[i]
                if curr is None:
                    curr = max(0, total - 12)
                if direction == -1:
                    self.overview_start_idx[i] = max(0, curr - 1)
                else:
                    self.overview_start_idx[i] = min(max(0, total - 12), curr + 1)
        self.update_overview_graphs()

    def update_overview_graphs(self):
        for i in range(6):
            ax = self.overview_axs[i]
            ax.clear()
            
            x_data_all, y_data_all = self.tab_data[i]['x'], self.tab_data[i]['y']
            limit_val = self.tab_data[i]['limit']
            warn_val = self.tab_data[i]['warning']
            
            status = 'normal'
            if y_data_all:
                latest_y = y_data_all[-1]
                if limit_val is not None and latest_y >= limit_val:
                    status = 'error'
                elif warn_val is not None and latest_y >= warn_val:
                    status = 'warning'
                    
            ax.set_facecolor('white')
            ax.set_ylim(5, 25)
            ax.set_yticks([5, 10, 15, 20, 25])

            total_points = len(x_data_all)
            if total_points > 12:
                start_idx = self.overview_start_idx[i]
                if start_idx is None:
                    start_idx = max(0, total_points - 12)
                else:
                    start_idx = max(0, min(start_idx, total_points - 12))
                    self.overview_start_idx[i] = start_idx
                end_idx = start_idx + 12
                x_data = x_data_all[start_idx:end_idx]
                y_data = y_data_all[start_idx:end_idx]
            else:
                x_data = x_data_all
                y_data = y_data_all
                
            latest_x = x_data_all[-1] if x_data_all else None

            if not x_data:
                from datetime import date, timedelta
                ax.set_xlim(date.today() - timedelta(days=1), date.today() + timedelta(days=1))
            else:
                x_indices = list(range(len(x_data)))
                ax.plot(x_indices, y_data, color='blue', linewidth=1, zorder=1)
                
                colors = []
                for y_val in y_data:
                    is_limit = limit_val is not None and y_val >= limit_val
                    is_warn = warn_val is not None and y_val >= warn_val and not is_limit
                    if is_limit:
                        colors.append('red')
                    elif is_warn:
                        colors.append('yellow')
                    else:
                        colors.append('blue')
                
                ax.scatter(x_indices, y_data, c=colors, s=20, edgecolors='black', linewidths=0.5, zorder=2)
                
                for idx, x_val in enumerate(x_data):
                    if x_val == latest_x:
                        y_val = y_data[idx]
                        ax.annotate("[Latest]", (idx, y_val), xytext=(0, 10), textcoords="offset points", ha='center', fontsize=8, fontweight='bold', color='purple')
                
                ax.set_xticks(x_indices)
                ax.set_xticklabels([d.strftime('%d/%m/%Y') for d in x_data])
                ax.tick_params(axis='x', labelsize=8)
                for label in ax.get_xticklabels():
                    label.set_rotation(45)
                    label.set_horizontalalignment('right')
                ax.tick_params(axis='y', labelsize=8)
            
            if limit_val is not None:
                ax.axhline(y=limit_val, color='red', linestyle='-', linewidth=1)
            if warn_val is not None:
                ax.axhline(y=warn_val, color='orange', linestyle='--', linewidth=1, alpha=0.9)
                
            title_color = 'black'
            if status == 'error':
                title_color = 'red'
            elif status == 'warning':
                title_color = 'orange'
            ax.set_title(f"JT.{i+1}", fontsize=14, color=title_color, fontfamily='Tahoma')
            ax.grid(True, linestyle=':', alpha=0.6)
            
        self.overview_canvas.draw()
        
    def close_overview(self):
        self.overview_frame.destroy()
        self.header_label.config(text=f"{self.robot_name}")
        self.back_btn.config(command=self.on_back_callback)
        self.content_frame.pack(expand=True, fill=tk.BOTH)

    def center_window(self, win):
        win.update_idletasks()
        try:
            toplevel = self.winfo_toplevel()
            width, height = win.winfo_reqwidth(), win.winfo_reqheight()
            x = toplevel.winfo_x() + (toplevel.winfo_width() // 2) - (width // 2)
            y = toplevel.winfo_y() + (toplevel.winfo_height() // 2) - (height // 2)
            win.geometry(f"+{x}+{y}")
        except:
            pass
        win.deiconify()

    def show_info_dialog(self, title, message, parent=None):
        owner = parent if parent else self.winfo_toplevel()
        dlg = tk.Toplevel(owner)
        dlg.withdraw()
        dlg.title(title)
        bg = '#ffffff'
        dlg.config(bg=bg)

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

    def show_error_dialog(self, title, message, parent=None):
        owner = parent if parent else self.winfo_toplevel()
        dlg = tk.Toplevel(owner)
        dlg.withdraw()
        dlg.title(title)
        bg = '#ffffff'
        dlg.config(bg=bg)

        mf = tk.Frame(dlg, bg=bg)
        mf.pack(expand=True, fill=tk.BOTH, padx=30, pady=30)

        tf = tk.Frame(mf, bg=bg)
        tf.pack(pady=(0, 12))
        tk.Label(tf, text="⚠", font=('Tahoma', 28), fg='#cc3300', bg=bg).pack(side=tk.LEFT, padx=(0, 8))
        tk.Label(tf, text=title, font=('Tahoma', 18, 'bold'), fg='#cc3300', bg=bg).pack(side=tk.LEFT)

        ttk.Separator(mf, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=(0, 14))
        tk.Label(mf, text=message, font=('Tahoma', 15), bg=bg, justify=tk.CENTER).pack(pady=(0, 20))

        btn = tk.Button(mf, text="OK", font=('Tahoma', 14, 'bold'), bg='#cc3300', fg='white', width=10, relief=tk.FLAT, cursor='hand2', command=dlg.destroy)
        btn.pack()
        btn.bind('<Return>', lambda e: dlg.destroy())
        
        self.center_window(dlg)
        dlg.transient(owner)
        dlg.grab_set()
        btn.focus_set()
        dlg.wait_window()

    def open_calendar(self):
        top = tk.Toplevel(self)
        top.withdraw() 
        top.title("Select Date")
        top.config(bg='#ffffff')
        
        mf = tk.Frame(top, bg='#ffffff')
        mf.pack(expand=True, fill=tk.BOTH, padx=20, pady=(20, 10))
        
        cal = Calendar(mf, font="Tahoma 16", selectmode='day', 
                       date_pattern='dd/mm/yyyy', firstweekday='sunday', 
                       showweeknumbers=False,
                       background='#ffffff', foreground='#333333',
                       headersbackground='#e0e0e0', headersforeground='#333333',
                       selectbackground='#1e88e5', selectforeground='#ffffff')
        cal.pack()
        
        def confirm_date():
            self.current_date_var.set(cal.get_date())
            self.check_existing_data()
            top.destroy()
            
        btn_frame = tk.Frame(top, bg='#ffffff')
        btn_frame.pack(fill=tk.X, padx=20, pady=(0, 20))
        
        tk.Button(btn_frame, text="Confirm", font=('Tahoma', 13, 'bold'), bg='#1e88e5', fg='white', relief=tk.FLAT, cursor='hand2', command=confirm_date).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 5))
        tk.Button(btn_frame, text="Cancel", font=('Tahoma', 13, 'bold'), bg='#e0e0e0', fg='#333333', relief=tk.FLAT, cursor='hand2', command=top.destroy).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(5, 0))
        
        self.center_window(top)
        top.transient(self.winfo_toplevel())
        top.grab_set() 
        top.focus_set()

    def check_existing_data(self, event=None):
        try:
            x_val = datetime.strptime(self.current_date_var.get(), '%d/%m/%Y').date()
            tab_x, tab_y = self.tab_data[self.current_tab_index]['x'], self.tab_data[self.current_tab_index]['y']
            tab_desc = self.tab_data[self.current_tab_index]['desc']
            self.y_input.delete(0, tk.END)
            self.desc_input.delete('1.0', tk.END)
            if x_val in tab_x: 
                idx = tab_x.index(x_val)
                self.y_input.insert(0, str(tab_y[idx]))
                self.desc_input.insert('1.0', str(tab_desc[idx]))
                
            self.limit_input.delete(0, tk.END)
            self.warning_input.delete(0, tk.END)
            if self.tab_data[self.current_tab_index]['limit'] is not None: 
                self.limit_input.insert(0, str(self.tab_data[self.current_tab_index]['limit']))
            if self.tab_data[self.current_tab_index]['warning'] is not None: 
                self.warning_input.insert(0, str(self.tab_data[self.current_tab_index]['warning']))
        except: pass

    def add_point(self):
        try:
            x_val = datetime.strptime(self.current_date_var.get(), '%d/%m/%Y').date()
            y_val = float(self.y_input.get().strip())
        except: return
        
        desc_val = self.desc_input.get('1.0', tk.END).strip()
        current_tab = self.current_tab_index
        
        if x_val in self.tab_data[current_tab]['x']:
            idx = self.tab_data[current_tab]['x'].index(x_val)
            self.db.update_measurement(self.robot_id, current_tab, x_val.strftime('%Y-%m-%d'), y_val, desc_val)
            self.tab_data[current_tab]['y'][idx] = y_val
            self.tab_data[current_tab]['desc'][idx] = desc_val
        else:
            self.db.add_measurement(self.robot_id, current_tab, x_val.strftime('%Y-%m-%d'), y_val, desc_val)
            self.tab_data[current_tab]['x'].append(x_val)
            self.tab_data[current_tab]['y'].append(y_val)
            self.tab_data[current_tab]['desc'].append(desc_val)
            
            sorted_data = sorted(zip(self.tab_data[current_tab]['x'], self.tab_data[current_tab]['y'], self.tab_data[current_tab]['desc']))
            self.tab_data[current_tab]['x'] = [i[0] for i in sorted_data]
            self.tab_data[current_tab]['y'] = [i[1] for i in sorted_data]
            self.tab_data[current_tab]['desc'] = [i[2] for i in sorted_data]
            
        self.view_start_idx[current_tab] = None
        self.update_graph(current_tab)
        self.y_input.delete(0, tk.END)
        self.desc_input.delete('1.0', tk.END)
        self.update_tab_styles()

    def delete_point(self):
        # ── ตรวจสอบรหัสผ่านก่อน ──
        if not ask_password(self.winfo_toplevel(), center_fn=self.center_window):
            return
        try: x_val = datetime.strptime(self.current_date_var.get(), '%d/%m/%Y').date()
        except: return
        current_tab = self.current_tab_index
        if x_val in self.tab_data[current_tab]['x']:
            self.db.delete_measurement(self.robot_id, current_tab, x_val.strftime('%Y-%m-%d'))
            
            idx = self.tab_data[current_tab]['x'].index(x_val)
            self.tab_data[current_tab]['x'].pop(idx)
            self.tab_data[current_tab]['y'].pop(idx)
            self.tab_data[current_tab]['desc'].pop(idx)
            self.view_start_idx[current_tab] = None
            self.update_graph(current_tab)
            self.y_input.delete(0, tk.END)
            self.desc_input.delete('1.0', tk.END)
            self.update_tab_styles()

    def set_limit_value(self):
        try:
            val = self.limit_input.get().strip()
            val = float(val) if val else None
            warn_val = self.tab_data[self.current_tab_index]['warning']
            current_tab = self.current_tab_index
            
            self.db.set_limit(self.robot_id, current_tab, val, warn_val)
            self.tab_data[current_tab]['limit'] = val
            self.update_graph(current_tab)
            self.update_tab_styles()
        except: pass

    def set_warning_value(self):
        try:
            warn_val = self.warning_input.get().strip()
            warn_val = float(warn_val) if warn_val else None
            val = self.tab_data[self.current_tab_index]['limit']
            current_tab = self.current_tab_index
            
            self.db.set_limit(self.robot_id, current_tab, val, warn_val)
            self.tab_data[current_tab]['warning'] = warn_val
            self.update_graph(current_tab)
            self.update_tab_styles()
        except: pass

    def clear_graph(self):
        # ── ตรวจสอบรหัสผ่านก่อน ──
        if not ask_password(self.winfo_toplevel(), center_fn=self.center_window):
            return
        current_tab = self.current_tab_index
        dlg = tk.Toplevel(self)
        dlg.withdraw()
        dlg.title("Confirm Clear Graph")
        bg_color = dlg.cget('bg')
        main_frame = tk.Frame(dlg, bg=bg_color)
        main_frame.pack(expand=True, fill=tk.BOTH, padx=30, pady=30)
        
        txt_frame = tk.Frame(main_frame, bg=bg_color)
        txt_frame.pack(pady=(0, 20))
        tk.Label(txt_frame, text="Are you sure you want to clear all data on ", font=('Tahoma', 16), bg=bg_color).pack(side=tk.LEFT)
        tk.Label(txt_frame, text=f"JT.{current_tab + 1}", font=('Tahoma', 16, 'bold'), fg='red', bg=bg_color).pack(side=tk.LEFT)
        tk.Label(txt_frame, text="?", font=('Tahoma', 16), bg=bg_color).pack(side=tk.LEFT)
        
        tk.Label(main_frame, text="WARNING: All measurement data for this joint will be lost permanently!",
                 font=('Tahoma', 12, 'bold'), fg='red', bg=bg_color).pack(pady=(0, 20))

        def on_yes():
            self.db.clear_graph(self.robot_id, current_tab)
            
            self.tab_data[current_tab] = {'x': [], 'y': [], 'desc': [], 'limit': None, 'warning': None}
            self.update_graph(current_tab)
            self.update_tab_styles()
            dlg.destroy()
        
        btn_frame = tk.Frame(main_frame, bg=bg_color)
        btn_frame.pack()
        
        tk.Button(btn_frame, text="Yes, Clear", bg='red', fg='white',
                  font=('Tahoma', 14, 'bold'), width=12, relief=tk.FLAT, cursor='hand2', command=on_yes).pack(side=tk.LEFT, padx=10)
        tk.Button(btn_frame, text="Cancel", font=('Tahoma', 14, 'bold'), bg='#e0e0e0', fg='#333333',
                  width=12, relief=tk.FLAT, cursor='hand2', command=dlg.destroy).pack(side=tk.LEFT, padx=10)
        
        self.center_window(dlg)
        dlg.transient(self.winfo_toplevel())
        dlg.grab_set()

    def export_csv(self):
        current_tab = self.current_tab_index
        x_data = self.tab_data[current_tab]['x']
        y_data = self.tab_data[current_tab]['y']
        desc_data = self.tab_data[current_tab]['desc']
        limit_val = self.tab_data[current_tab]['limit']
        warn_val = self.tab_data[current_tab]['warning']
        
        if not x_data: return
        
        safe_robot_name = "".join(c for c in self.robot_name if c.isalnum() or c in (' ', '_')).replace(' ', '_')
        today_str = datetime.now().strftime('%Y%m%d')
        default_name = f"Export_{safe_robot_name}_JT.{current_tab + 1}_{today_str}.csv"
        
        file_path = filedialog.asksaveasfilename(
            initialfile=default_name,
            defaultextension=".csv", 
            filetypes=[("CSV", "*.csv")]
        )
        
        if file_path:
            with open(file_path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow(["Date", "Value", "Description", "Alarm", "Warning"])
                for i in range(len(x_data)):
                    writer.writerow([x_data[i].strftime('%d/%m/%Y'), y_data[i], desc_data[i], limit_val if i == 0 else "", warn_val if i == 0 else ""])

    def on_hover(self, event):
        if event.inaxes:
            ax = event.inaxes
            for artist in ax.get_children():
                if hasattr(artist, 'contains') and artist.get_picker():
                    contains, _ = artist.contains(event)
                    if contains:
                        event.canvas.get_tk_widget().config(cursor="hand2")
                        return
        if event.canvas:
            event.canvas.get_tk_widget().config(cursor="")

    def on_pick(self, event):
        import time
        current_time = time.time()
        # Debounce multiple pick events (from overlaps or zombie lines) that occur simultaneously
        if hasattr(self, '_last_pick_time') and current_time - self._last_pick_time < 0.5:
            return
        self._last_pick_time = current_time
        
        current_tab = self.current_tab_index
        ax = self.axes_list[current_tab]
        
        # Guard against zombie artists (lines that were cleared but hit-tested by matplotlib)
        if event.artist not in ax.get_children():
            return
            
        total_points = len(self.tab_data[current_tab]['x'])
        render_offset = 0
        if total_points > 12:
            render_offset = self.view_start_idx[current_tab]
            if render_offset is None:
                render_offset = max(0, total_points - 12)
            else:
                render_offset = max(0, min(render_offset, total_points - 12))
                
        # Find the absolute closest point in case multiple indices are returned or overlapping
        min_dist = float('inf')
        best_ind = render_offset + event.ind[0]
        
        for local_i in event.ind:
            global_i = render_offset + local_i
            x_data_val = local_i
            y_data_val = self.tab_data[current_tab]['y'][global_i]
            x_disp, y_disp = ax.transData.transform((x_data_val, y_data_val))
            dist = (x_disp - event.mouseevent.x)**2 + (y_disp - event.mouseevent.y)**2
            if dist < min_dist:
                min_dist = dist
                best_ind = global_i
                
        ind = best_ind
        
        x_date = self.tab_data[current_tab]['x'][ind]
        y_old = self.tab_data[current_tab]['y'][ind]
        desc_old = self.tab_data[current_tab]['desc'][ind]

        top = tk.Toplevel(self)
        top.withdraw() 
        top.title("Edit Data")

        main_frame = tk.Frame(top, bg='#ffffff', padx=30, pady=20)
        main_frame.pack(expand=True, fill=tk.BOTH)

        tk.Label(main_frame, text=f"Edit for Date: {x_date.strftime('%d/%m/%Y')}", 
                  font=('Tahoma', 16, 'bold'), bg='#ffffff', fg='#333333').pack(pady=(0, 15))

        tk.Label(main_frame, text="Enter new value:", font=('Tahoma', 12), bg='#ffffff', fg='#495057').pack(anchor=tk.W)
        edit_entry = tk.Entry(main_frame, font=('Tahoma', 18), justify='center', bg='#f8f9fa', relief=tk.SOLID, bd=1)
        edit_entry.pack(fill=tk.X, pady=(5, 10), ipady=4)
        edit_entry.insert(0, str(y_old))
        
        tk.Label(main_frame, text="Description:", font=('Tahoma', 12), bg='#ffffff', fg='#495057').pack(anchor=tk.W)
        
        desc_frame = tk.Frame(main_frame, bg='#ffffff')
        desc_frame.pack(fill=tk.BOTH, expand=True, pady=(5, 15))
        
        desc_entry = tk.Text(desc_frame, font=('Tahoma', 14), height=4, width=40, relief=tk.SOLID, bd=1)
        desc_scroll = ttk.Scrollbar(desc_frame, command=desc_entry.yview)
        desc_entry.configure(yscrollcommand=desc_scroll.set)
        
        desc_entry.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        desc_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        desc_entry.insert('1.0', str(desc_old))
        
        edit_entry.focus_set()
        edit_entry.select_range(0, tk.END)

        btn_frame = tk.Frame(main_frame, bg='#ffffff')
        btn_frame.pack(fill=tk.X)

        def confirm_edit():
            try:
                new_y = float(edit_entry.get().strip())
                new_desc = desc_entry.get('1.0', tk.END).strip()
                
                self.db.update_measurement(self.robot_id, current_tab, x_date.strftime('%Y-%m-%d'), new_y, new_desc)
                
                self.tab_data[current_tab]['y'][ind] = new_y
                self.tab_data[current_tab]['desc'][ind] = new_desc
                self.update_graph(current_tab)
                self.update_tab_styles()
                top.destroy()
            except ValueError:
                self.show_error_dialog("Error", "Invalid input. Please enter a number for value.", parent=top)

        def close_dialog():
            # clear the debounce timer nicely so user can click immediately again if they want
            self._last_pick_time = 0
            top.destroy()
            
        tk.Button(btn_frame, text="Save Data", font=('Tahoma', 13, 'bold'), bg='#1e88e5', fg='white', relief=tk.FLAT, cursor='hand2', command=confirm_edit).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 5))
        tk.Button(btn_frame, text="Cancel", font=('Tahoma', 13, 'bold'), bg='#e0e0e0', fg='#333333', relief=tk.FLAT, cursor='hand2', command=close_dialog).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(5, 0))

        edit_entry.bind('<Return>', lambda e: confirm_edit())
        # Removed Return bind on desc_entry to allow multi-line text input (Enter makes a new line)

        self.center_window(top)
        top.protocol("WM_DELETE_WINDOW", close_dialog)
        top.transient(self.winfo_toplevel())
        top.grab_set() 

    def update_graph(self, tab_index):
        ax = self.axes_list[tab_index]
        ax.clear()

        x_data_all, y_data_all = self.tab_data[tab_index]['x'], self.tab_data[tab_index]['y']
        desc_data_all = self.tab_data[tab_index]['desc']
        limit_val = self.tab_data[tab_index]['limit']
        warn_val = self.tab_data[tab_index]['warning']
        
        ax.set_ylim(5, 25)
        ax.set_yticks([5, 10, 15, 20, 25])
        ax.set_ylabel("Voltage (V)", fontsize=14)
        ax.set_facecolor('white')
        
        total_points = len(x_data_all)
        if total_points > 12:
            start_idx = self.view_start_idx[tab_index]
            if start_idx is None:
                start_idx = max(0, total_points - 12)
            else:
                start_idx = max(0, min(start_idx, total_points - 12))
                self.view_start_idx[tab_index] = start_idx
                
            end_idx = start_idx + 12
            x_data = x_data_all[start_idx:end_idx]
            y_data = y_data_all[start_idx:end_idx]
            desc_data = desc_data_all[start_idx:end_idx]
        else:
            x_data = x_data_all
            y_data = y_data_all
            desc_data = desc_data_all

        if not x_data:
            from datetime import date, timedelta
            ax.set_xlim(date.today() - timedelta(days=1), date.today() + timedelta(days=1))
        else:
            x_indices = list(range(len(x_data)))
            ax.plot(x_indices, y_data, marker='o', color='blue', linewidth=2, picker=5)
            ax.set_xticks(x_indices)
            ax.set_xticklabels([d.strftime('%d/%m/%Y') for d in x_data])
            
            latest_x = x_data_all[-1] if x_data_all else None
            
            for i, txt in enumerate(y_data):
                label = f"{txt:g}"
                if desc_data[i]:
                    label += " *"
                
                if x_data[i] == latest_x:
                    label += " [Latest]"
                
                y_val = y_data[i]
                is_limit = limit_val is not None and y_val >= limit_val
                is_warn = warn_val is not None and y_val >= warn_val and not is_limit
                
                val_offset_y = 15
                va_align = 'bottom'
                
                if is_limit:
                    ax.annotate(label, (i, y_val), xytext=(0, val_offset_y), textcoords="offset points", ha='center', va=va_align, fontsize=11, fontweight='bold', color='white', backgroundcolor='red')
                elif is_warn:
                    ax.annotate(label, (i, y_val), xytext=(0, val_offset_y), textcoords="offset points", ha='center', va=va_align, fontsize=11, fontweight='bold', color='black', backgroundcolor='yellow')
                else:
                    ax.annotate(label, (i, y_val), xytext=(0, val_offset_y), textcoords="offset points", ha='center', va=va_align, fontsize=11, fontweight='bold', color='black', backgroundcolor='#e8f5e9')
        
        if warn_val is not None:
             ax.axhline(y=warn_val, color='orange', linestyle='--', linewidth=2, alpha=0.9)

        if limit_val is not None: 
            ax.axhline(y=limit_val, color='red', linestyle='-', linewidth=2)
            
        ax.set_title(f"{self.robot_name} - JT.{tab_index+1}", fontsize=14, loc='left', pad=8)
        
        custom_lines = [Line2D([0], [0], color='blue', marker='o', label="Measurement data")]
        if limit_val is not None:
             custom_lines.append(Line2D([0], [0], color='red', linestyle='-', label=f"Alarm = {limit_val}" if limit_val else "Alarm"))
        if warn_val is not None:
             custom_lines.append(Line2D([0], [0], color='orange', linestyle='--', label=f"Warning = {warn_val}" if warn_val else "Warning"))
             
        ax.legend(handles=custom_lines, fontsize=10, loc='best')
        
        ax.grid(True, linestyle='--', alpha=0.7)
        if x_data:
            for label in ax.get_xticklabels():
                label.set_rotation(45)
                label.set_horizontalalignment('right')
        
        self.canvas_list[tab_index].draw()

    def _create_filter_bar(self, parent_frame, is_overview):
        bar = tk.Frame(parent_frame, bg='#ffffff')
        
        tk.Label(bar, text="Filter View:", font=('Tahoma', 11, 'bold'), bg='#ffffff', fg='#495057').pack(side=tk.LEFT, padx=(10, 5), pady=8)

        mode_var = tk.StringVar(value="Latest 12")
        mode_cb = ttk.Combobox(bar, textvariable=mode_var, values=["Latest 12", "By Date", "By Month", "By Year"], state="readonly", width=10, font=('Tahoma', 11))
        mode_cb.pack(side=tk.LEFT, padx=(0, 10))

        inputs_frame = tk.Frame(bar, bg='#ffffff')
        inputs_frame.pack(side=tk.LEFT)

        date_frame = tk.Frame(inputs_frame, bg='#ffffff')
        date_var = tk.StringVar(value=date.today().strftime('%d/%m/%Y'))
        date_entry = tk.Entry(date_frame, textvariable=date_var, width=12, font=('Tahoma', 11), state='readonly')
        date_entry.pack(side=tk.LEFT)
        def open_date_picker():
             self._open_mini_calendar(date_var)
        tk.Button(date_frame, text="📅", font=('Tahoma', 10), command=open_date_picker, relief=tk.FLAT, bg='#f8f9fa', cursor='hand2').pack(side=tk.LEFT, padx=2)

        month_frame = tk.Frame(inputs_frame, bg='#ffffff')
        month_var = tk.StringVar(value=str(date.today().month))
        year_var = tk.StringVar(value=str(date.today().year))
        ttk.Combobox(month_frame, textvariable=month_var, values=[str(m) for m in range(1, 13)], state="readonly", width=3, font=('Tahoma', 11)).pack(side=tk.LEFT)
        tk.Label(month_frame, text="/", bg='#ffffff', font=('Tahoma', 11)).pack(side=tk.LEFT)
        ttk.Combobox(month_frame, textvariable=year_var, values=[str(y) for y in range(2000, 2100)], state="readonly", width=5, font=('Tahoma', 11)).pack(side=tk.LEFT)

        year_frame = tk.Frame(inputs_frame, bg='#ffffff')
        year_only_var = tk.StringVar(value=str(date.today().year))
        ttk.Combobox(year_frame, textvariable=year_only_var, values=[str(y) for y in range(2000, 2100)], state="readonly", width=5, font=('Tahoma', 11)).pack(side=tk.LEFT)

        action_frame = tk.Frame(bar, bg='#ffffff')
        action_frame.pack(side=tk.LEFT, padx=10)
        jump_btn = tk.Button(action_frame, text="Apply", font=('Tahoma', 10, 'bold'), bg='#1e88e5', fg='white', relief=tk.FLAT, cursor='hand2', padx=5)
        jump_btn.pack(side=tk.LEFT)

        def on_mode_change(*args):
            date_frame.pack_forget()
            month_frame.pack_forget()
            year_frame.pack_forget()
            jump_btn.pack_forget()
            
            m = mode_var.get()
            if m == "By Date":
                date_frame.pack(side=tk.LEFT, padx=5)
                jump_btn.pack(side=tk.LEFT)
            elif m == "By Month":
                month_frame.pack(side=tk.LEFT, padx=5)
                jump_btn.pack(side=tk.LEFT)
            elif m == "By Year":
                year_frame.pack(side=tk.LEFT, padx=5)
                jump_btn.pack(side=tk.LEFT)
            else:
                self._execute_jump("Latest 12", None, is_overview)
                
        mode_var.trace('w', on_mode_change)
        
        tk.Button(bar, text="Reset to Latest", font=('Tahoma', 10), bg='#e0e0e0', relief=tk.FLAT, cursor='hand2', 
                  command=lambda: self._execute_jump("Latest 12", None, is_overview)).pack(side=tk.RIGHT, padx=10, pady=8)

        tk.Frame(bar, bg='#e9ecef', height=1).pack(side=tk.BOTTOM, fill=tk.X)

        def do_jump():
            m = mode_var.get()
            data = None
            if m == "By Date":
                data = date_var.get()
            elif m == "By Month":
                data = (int(month_var.get()), int(year_var.get()))
            elif m == "By Year":
                data = int(year_only_var.get())
            self._execute_jump(m, data, is_overview)

        jump_btn.config(command=do_jump)
        on_mode_change()
        
        return bar

    def _open_mini_calendar(self, var):
        top = tk.Toplevel(self)
        top.withdraw() 
        top.title("Select Date")
        top.config(bg='#ffffff')
        
        mf = tk.Frame(top, bg='#ffffff')
        mf.pack(expand=True, fill=tk.BOTH, padx=20, pady=(20, 10))
        
        cal = Calendar(mf, font="Tahoma 16", selectmode='day', 
                       date_pattern='dd/mm/yyyy', firstweekday='sunday', 
                       showweeknumbers=False,
                       background='#ffffff', foreground='#333333',
                       headersbackground='#e0e0e0', headersforeground='#333333',
                       selectbackground='#1e88e5', selectforeground='#ffffff')
        cal.pack()
        
        def confirm():
            var.set(cal.get_date())
            top.destroy()
            
        btn_frame = tk.Frame(top, bg='#ffffff')
        btn_frame.pack(fill=tk.X, padx=20, pady=(0, 20))
        
        tk.Button(btn_frame, text="Confirm", font=('Tahoma', 13, 'bold'), bg='#1e88e5', fg='white', relief=tk.FLAT, cursor='hand2', command=confirm).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 5))
        tk.Button(btn_frame, text="Cancel", font=('Tahoma', 13, 'bold'), bg='#e0e0e0', fg='#333333', relief=tk.FLAT, cursor='hand2', command=top.destroy).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(5, 0))
        
        self.center_window(top)
        top.transient(self.winfo_toplevel())
        top.grab_set() 
        top.focus_set()

    def _execute_jump(self, mode, data, is_overview):
        if is_overview:
            if not hasattr(self, 'overview_axs'): return
            tabs_to_update = range(6)
            overview_dict = self.overview_start_idx
        else:
            if not hasattr(self, 'axes_list'): return
            tabs_to_update = [self.current_tab_index]
            overview_dict = self.view_start_idx
            
        success_any = False
        
        for i in tabs_to_update:
            x_data = self.tab_data[i]['x']
            if not x_data:
                overview_dict[i] = None
                continue
                
            if mode == "Latest 12":
                overview_dict[i] = None
                success_any = True
                
            elif mode == "By Date":
                target_date = datetime.strptime(data, '%d/%m/%Y').date()
                if target_date in x_data:
                    overview_dict[i] = x_data.index(target_date)
                    success_any = True
                else:
                    if is_overview:
                        closest_idx = min(range(len(x_data)), key=lambda idx: abs((x_data[idx] - target_date).days))
                        overview_dict[i] = closest_idx
                        success_any = True
                    
            elif mode == "By Month":
                m, y = data
                valid_indices = [idx for idx, d in enumerate(x_data) if d.month == m and d.year == y]
                if valid_indices:
                    overview_dict[i] = valid_indices[0]
                    success_any = True
                else:
                    if is_overview:
                        target_date = date(y, m, 1)
                        closest_idx = min(range(len(x_data)), key=lambda idx: abs((x_data[idx] - target_date).days))
                        overview_dict[i] = closest_idx
                        success_any = True
                
            elif mode == "By Year":
                y = data
                valid_indices = [idx for idx, d in enumerate(x_data) if d.year == y]
                if valid_indices:
                    overview_dict[i] = valid_indices[0]
                    success_any = True
                else:
                    if is_overview:
                        target_date = date(y, 1, 1)
                        closest_idx = min(range(len(x_data)), key=lambda idx: abs((x_data[idx] - target_date).days))
                        overview_dict[i] = closest_idx
                        success_any = True
                
        if not is_overview and not success_any:
            if mode == "By Date":
                self.show_info_dialog("No Data", f"No data is available for {data}. Please choose another date.", parent=self)
            elif mode == "By Month":
                m, y = data
                self.show_info_dialog("No Data", f"No data is available for {m}/{y}. Please select another month.", parent=self)
            elif mode == "By Year":
                self.show_info_dialog("No Data", f"No data is available for {data}. Please select another year.", parent=self)
            return
            
        if is_overview:
            self.update_overview_graphs()
        else:
            self.update_graph(self.current_tab_index)
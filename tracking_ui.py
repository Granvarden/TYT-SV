import tkinter as tk
from tkinter import ttk, filedialog, messagebox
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
        
        self.tab_data = {i: {'x': [], 'y': [], 'desc': [], 'limit': None} for i in range(6)}
        self.load_data()
        self.current_tab_index = 0
        self.setup_ui()

    def load_data(self):
        limits = self.db.get_limits(self.robot_id)
        for tab_index, limit_value in limits:
            self.tab_data[tab_index]['limit'] = limit_value
            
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
                                  command=self.on_back_callback)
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
        
        tk.Label(self.form_frame, text="-- Limit Line --", font=('Tahoma', 16, 'bold'), bg='#ffffff', fg='#333333').pack(anchor=tk.N, pady=(0, 5))
        
        tk.Label(self.form_frame, text="Limit value:", font=('Tahoma', 12), bg='#ffffff', fg='#495057').pack(anchor=tk.W, padx=10)
        self.limit_input = tk.Entry(self.form_frame, font=('Tahoma', 14), justify='center', relief=tk.SOLID, bd=1)
        self.limit_input.pack(fill=tk.X, padx=10, pady=(0, 5), ipady=4)
        
        self.limit_btn = tk.Button(self.form_frame, text="Set Limit", font=('Tahoma', 11, 'bold'), bg='#e0e0e0', fg='#333333', relief=tk.FLAT, cursor='hand2', command=self.set_limit)
        self.limit_btn.pack(fill=tk.X, padx=10, pady=(0, 5))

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
            ax = fig.add_subplot(111)
            canvas = FigureCanvasTkAgg(fig, master=tab_frame)
            canvas_widget = canvas.get_tk_widget()
            canvas_widget.pack(expand=True, fill=tk.BOTH)
            canvas.mpl_connect('pick_event', self.on_pick)
            
            self.figures_list.append(fig)
            self.axes_list.append(ax)
            self.canvas_list.append(canvas)
            
            self.update_graph(i)
            
        self.select_tab(0)
        # Clear form on entry so no stale data is shown
        self.y_input.delete(0, tk.END)
        self.desc_input.delete('1.0', tk.END)
        self.limit_input.delete(0, tk.END)
        # After the window is fully laid out, force a redraw so the graph fills the correct area
        self.after(1, self._initial_redraw)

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
            y_data = self.tab_data[i]['y']
            
            is_over = False
            if limit_val is not None and y_data:
                if any(y >= limit_val for y in y_data):
                    is_over = True
                    
            if is_over:
                bg_color = '#ffcdd2'
                fg_color = '#c62828'
            else:
                bg_color = '#e9ecef'
                fg_color = '#495057'
                
            if i == self.current_tab_index:
                if not is_over:
                    bg_color = '#ffffff'
                    fg_color = '#1e88e5'
                else:
                    bg_color = '#d32f2f'
                    fg_color = '#ffffff'
                btn.config(relief=tk.FLAT, bg=bg_color, fg=fg_color, font=('Tahoma', 16, 'bold'))
            else:
                btn.config(relief=tk.FLAT, bg=bg_color, fg=fg_color, font=('Tahoma', 16))

    def open_overview(self):
        self.content_frame.pack_forget()
        self.header_label.config(text=f"Overview: {self.robot_name}")
        self.back_btn.config(command=self.close_overview)
        
        self.overview_frame = tk.Frame(self.main_wrapper, bg='#ffffff')
        self.overview_frame.pack(expand=True, fill=tk.BOTH, padx=10, pady=10)
        
        fig = Figure(figsize=(6, 3.5), dpi=100)
        fig.subplots_adjust(hspace=0.5, wspace=0.35, left=0.08, right=0.95, top=0.92, bottom=0.12)
        fig.patch.set_facecolor('#ffffff')
        
        axs = [fig.add_subplot(2, 3, i+1) for i in range(6)]
        
        for i in range(6):
            ax = axs[i]
            x_data, y_data, limit_val = self.tab_data[i]['x'], self.tab_data[i]['y'], self.tab_data[i]['limit']
            
            is_over = False
            if limit_val is not None and y_data:
                if any(y >= limit_val for y in y_data):
                    is_over = True
                    
            if is_over:
                ax.set_facecolor('#ffe6e6')
            else:
                ax.set_facecolor('white')

            if not x_data:
                ax.set_xlim(date.today() - timedelta(days=1), date.today() + timedelta(days=1))
            else:
                ax.plot(x_data, y_data, marker='o', color='blue', linewidth=1, markersize=3)
                ax.set_xticks(x_data)
                ax.tick_params(axis='x', rotation=45, labelsize=8)
                ax.tick_params(axis='y', labelsize=8)
            
            if limit_val is not None:
                ax.axhline(y=limit_val, color='red', linestyle='--', linewidth=1)
                
            ax.set_title(f"JT.{i+1}", fontsize=14, color='red' if is_over else 'black', fontfamily='Tahoma')
            ax.grid(True, linestyle=':', alpha=0.6)
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%d/%m'))
            
        canvas = FigureCanvasTkAgg(fig, master=self.overview_frame)
        canvas_widget = canvas.get_tk_widget()
        canvas_widget.pack(expand=True, fill=tk.BOTH, padx=10, pady=10)
        canvas.draw()
        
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
            if self.tab_data[self.current_tab_index]['limit'] is not None: 
                self.limit_input.insert(0, str(self.tab_data[self.current_tab_index]['limit']))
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
            
        self.update_graph(current_tab)
        self.y_input.delete(0, tk.END)
        self.desc_input.delete('1.0', tk.END)
        self.update_tab_styles()

    def delete_point(self):
        try: x_val = datetime.strptime(self.current_date_var.get(), '%d/%m/%Y').date()
        except: return
        current_tab = self.current_tab_index
        if x_val in self.tab_data[current_tab]['x']:
            self.db.delete_measurement(self.robot_id, current_tab, x_val.strftime('%Y-%m-%d'))
            
            idx = self.tab_data[current_tab]['x'].index(x_val)
            self.tab_data[current_tab]['x'].pop(idx)
            self.tab_data[current_tab]['y'].pop(idx)
            self.tab_data[current_tab]['desc'].pop(idx)
            self.update_graph(current_tab)
            self.y_input.delete(0, tk.END)
            self.desc_input.delete('1.0', tk.END)
            self.update_tab_styles()

    def set_limit(self):
        try:
            val = float(self.limit_input.get().strip())
            current_tab = self.current_tab_index
            
            self.db.set_limit(self.robot_id, current_tab, val)
            
            self.tab_data[current_tab]['limit'] = val
            self.update_graph(current_tab)
            self.update_tab_styles()
        except: pass

    def clear_graph(self):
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
            
            self.tab_data[current_tab] = {'x': [], 'y': [], 'desc': [], 'limit': None}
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
                writer.writerow(["Date", "Value", "Description", "Limit"])
                for i in range(len(x_data)):
                    writer.writerow([x_data[i].strftime('%d/%m/%Y'), y_data[i], desc_data[i], limit_val if i == 0 else ""])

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
            
        # Find the absolute closest point in case multiple indices are returned or overlapping
        min_dist = float('inf')
        best_ind = event.ind[0]
        
        for i in event.ind:
            x_data_val = mdates.date2num(self.tab_data[current_tab]['x'][i])
            y_data_val = self.tab_data[current_tab]['y'][i]
            x_disp, y_disp = ax.transData.transform((x_data_val, y_data_val))
            dist = (x_disp - event.mouseevent.x)**2 + (y_disp - event.mouseevent.y)**2
            if dist < min_dist:
                min_dist = dist
                best_ind = i
                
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
                messagebox.showerror("Error", "Invalid input. Please enter a number for value.", parent=top)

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
        x_data, y_data = self.tab_data[tab_index]['x'], self.tab_data[tab_index]['y']
        desc_data = self.tab_data[tab_index]['desc']
        limit_val = self.tab_data[tab_index]['limit']
        
        ax.set_ylabel("Voltage (V)" if tab_index < 4 else "Temperature (°C)", fontsize=14)
        
        is_over = False
        if limit_val is not None and y_data:
            if any(y >= limit_val for y in y_data):
                is_over = True
                
        if is_over:
            ax.set_facecolor('#ffe6e6')
        else:
            ax.set_facecolor('white')

        if not x_data:
            ax.set_xlim(date.today() - timedelta(days=1), date.today() + timedelta(days=1))
        else:
            ax.plot(x_data, y_data, marker='o', color='blue', linewidth=2, picker=5)
            # Remove line pickers on old artists BEFORE clear isn't enough, we rely on the debounce above
            ax.set_xticks(x_data)
            
            for i, txt in enumerate(y_data):
                label = f"{txt:g}"
                if desc_data[i]:
                    label += " *"
                ax.annotate(label, (mdates.date2num(x_data[i]), y_data[i]), xytext=(0, 8), textcoords="offset points", ha='center', fontsize=10, fontweight='bold')
            
            # Prevent points from touching the very top or bottom of the graph boundaries
            ax.margins(y=0.15)
        
        limit_label = f"Limit = {limit_val}" if limit_val else "Limit"
        if limit_val is not None: ax.axhline(y=limit_val, color='red', linestyle='--', linewidth=2)
        
        ax.set_title(f"{self.robot_name} - JT.{tab_index+1}", fontsize=14, loc='left', pad=8)
        custom_lines = [Line2D([0], [0], color='blue', marker='o', label="Measurement data"), 
                        Line2D([0], [0], color='red', linestyle='--', label=limit_label)]
        ax.legend(handles=custom_lines, fontsize=10, loc='best')
        
        ax.grid(True, linestyle='--', alpha=0.7)
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%d/%m/%Y'))
        for label in ax.get_xticklabels(): label.set_rotation(45)
        
        self.canvas_list[tab_index].draw()
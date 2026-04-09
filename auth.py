import tkinter as tk

# ── รหัสผ่าน (แก้ค่าได้ที่บรรทัดนี้) ─────────────────────────────────────────
DELETE_PASSWORD_1 = "9894"   # ← รหัสผ่านระดับ 1  (แก้ได้ที่นี่)
DELETE_PASSWORD_2 = "1738"   # ← รหัสผ่านระดับ 2  (แก้ได้ที่นี่)
# ─────────────────────────────────────────────────────────────────────────────


def ask_password(parent, center_fn=None):
    """Show a password dialog. Returns True if correct password entered."""
    result = {'ok': False}
    dlg = tk.Toplevel(parent)
    dlg.withdraw()
    dlg.title("Enter Password")
    dlg.resizable(False, False)
    bg = '#ffffff'
    dlg.config(bg=bg)

    mf = tk.Frame(dlg, bg=bg)
    mf.pack(expand=True, fill=tk.BOTH, padx=30, pady=25)

    tk.Label(mf, text="🔒", font=('Tahoma', 28), bg=bg).pack()
    tk.Label(mf, text="Please enter password to continue",
             font=('Tahoma', 13), bg=bg, fg='#333333').pack(pady=(4, 12))

    pw_var = tk.StringVar()
    pw_entry = tk.Entry(mf, textvariable=pw_var, show='●', font=('Tahoma', 16),
                        justify='center', relief=tk.SOLID, bd=1)
    pw_entry.pack(fill=tk.X, ipady=5)

    err_lbl = tk.Label(mf, text="", font=('Tahoma', 11), fg='red', bg=bg)
    err_lbl.pack(pady=(4, 0))

    def confirm(*_):
        entered = pw_var.get()
        if entered in (DELETE_PASSWORD_1, DELETE_PASSWORD_2):
            result['ok'] = True
            dlg.destroy()
        else:
            err_lbl.config(text="Incorrect password. Please try again.")
            pw_var.set("")
            pw_entry.focus_set()

    bf = tk.Frame(mf, bg=bg)
    bf.pack(pady=(14, 0))
    tk.Button(bf, text="Confirm", font=('Tahoma', 13, 'bold'), bg='#1e88e5', fg='white',
              width=10, relief=tk.FLAT, cursor='hand2', command=confirm).pack(side=tk.LEFT, padx=5)
    tk.Button(bf, text="Cancel", font=('Tahoma', 13, 'bold'), bg='#e0e0e0', fg='#333333',
              width=10, relief=tk.FLAT, cursor='hand2', command=dlg.destroy).pack(side=tk.LEFT, padx=5)

    pw_entry.bind('<Return>', confirm)

    if center_fn:
        center_fn(dlg)
    else:
        dlg.update_idletasks()
        try:
            pw, ph = dlg.winfo_reqwidth(), dlg.winfo_reqheight()
            sx = parent.winfo_rootx() + (parent.winfo_width()  // 2) - (pw // 2)
            sy = parent.winfo_rooty() + (parent.winfo_height() // 2) - (ph // 2)
            dlg.geometry(f"+{sx}+{sy}")
        except Exception:
            pass
        dlg.deiconify()

    dlg.transient(parent)
    dlg.grab_set()
    pw_entry.focus_set()
    dlg.wait_window()
    return result['ok']

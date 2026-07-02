import customtkinter as ctk
from tkinter import ttk
from datetime import date
from ui.base_page import BasePage


class TransactionsPage(BasePage):
    def setup_ui(self):
        ctk.CTkLabel(
            self, text="Transactions",
            font=ctk.CTkFont(size=26, weight="bold")
        ).grid(row=0, column=0, padx=10, pady=(0, 10), sticky="w")

        self.container = ctk.CTkFrame(self)
        self.container.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        self.container.grid_columnconfigure(1, weight=1)
        self.container.grid_rowconfigure(0, weight=1)

        self._sort_col = "date"
        self._sort_asc = False
        self.active_filters = set()
        self._filter_popup = None
        self._tooltip = None

        self._build_form()
        self._build_table()

    def _build_form(self):
        form = ctk.CTkFrame(self.container, width=260)
        form.grid(row=0, column=0, sticky="nsew", padx=(10, 5), pady=10)
        form.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(form, text="Add Transaction",
                     font=ctk.CTkFont(size=16, weight="bold")
                     ).grid(row=0, column=0, padx=15, pady=(15, 10))

        ctk.CTkLabel(form, text="Type").grid(row=1, column=0, padx=15, sticky="w")
        self.type_var = ctk.StringVar(value="expense")
        ctk.CTkSegmentedButton(
            form, values=["income", "expense"],
            variable=self.type_var, command=self._load_categories
        ).grid(row=2, column=0, padx=15, pady=(0, 10), sticky="ew")

        ctk.CTkLabel(form, text="Title").grid(row=3, column=0, padx=15, sticky="w")
        self.title_entry = ctk.CTkEntry(form, placeholder_text="e.g. Grocery shopping")
        self.title_entry.grid(row=4, column=0, padx=15, pady=(0, 10), sticky="ew")

        ctk.CTkLabel(form, text="Amount (€)").grid(row=5, column=0, padx=15, sticky="w")
        self.amount_entry = ctk.CTkEntry(form, placeholder_text="0.00")
        self.amount_entry.grid(row=6, column=0, padx=15, pady=(0, 10), sticky="ew")

        ctk.CTkLabel(form, text="Category").grid(row=7, column=0, padx=15, sticky="w")
        self.category_var = ctk.StringVar()
        self.category_dropdown = ctk.CTkOptionMenu(form, variable=self.category_var)
        self.category_dropdown.grid(row=8, column=0, padx=15, pady=(0, 10), sticky="ew")

        ctk.CTkLabel(form, text="Date (YYYY-MM-DD)").grid(row=9, column=0, padx=15, sticky="w")
        self.date_entry = ctk.CTkEntry(form, placeholder_text=str(date.today()))
        self.date_entry.insert(0, str(date.today()))
        self.date_entry.grid(row=10, column=0, padx=15, pady=(0, 10), sticky="ew")

        ctk.CTkLabel(form, text="Note (optional)").grid(row=11, column=0, padx=15, sticky="w")
        self.note_entry = ctk.CTkEntry(form, placeholder_text="Optional note")
        self.note_entry.grid(row=12, column=0, padx=15, pady=(0, 10), sticky="ew")

        self.recurring_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            form, text="Recurring Transaction",
            variable=self.recurring_var, command=self._toggle_recurring
        ).grid(row=13, column=0, padx=15, pady=(0, 5), sticky="w")

        self.interval_var = ctk.StringVar(value="monthly")
        self.interval_dropdown = ctk.CTkOptionMenu(
            form, values=["daily", "weekly", "monthly", "yearly"],
            variable=self.interval_var
        )
        self.interval_dropdown.grid(row=14, column=0, padx=15, pady=(0, 10), sticky="ew")
        self.interval_dropdown.configure(state="disabled")

        ctk.CTkButton(
            form, text="Add Transaction",
            fg_color="#26C281", hover_color="#1ea86d",
            command=self._add_transaction
        ).grid(row=15, column=0, padx=15, pady=(10, 5), sticky="ew")

        ctk.CTkButton(
            form, text="Delete Selected",
            fg_color="#E74C3C", hover_color="#c0392b",
            command=self._delete_transaction
        ).grid(row=16, column=0, padx=15, pady=(0, 15), sticky="ew")

    def _build_table(self):
        table_frame = ctk.CTkFrame(self.container)
        table_frame.grid(row=0, column=1, sticky="nsew", padx=(5, 10), pady=10)
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(1, weight=1)

        # ── Search + Filter ────────────────────────────────────────
        top = ctk.CTkFrame(table_frame, fg_color="transparent")
        top.grid(row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=10)
        top.grid_columnconfigure(0, weight=1)

        self.search_entry = ctk.CTkEntry(top, placeholder_text="Search transactions...")
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.search_entry.bind("<KeyRelease>", lambda e: self._load_transactions())

        self.filter_btn = ctk.CTkButton(
            top, text="☰  Filter", width=110,
            fg_color="#5E81F4", hover_color="#4a6bc4",
            command=self._open_filter_menu
        )
        self.filter_btn.grid(row=0, column=1)

        # ── Treeview mit horizontalem Scroll ──────────────────────
        columns = ("id", "date", "title", "category", "type", "amount", "recurring")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=20)

        col_cfg = {
            "id":        ("ID",          45,  True),
            "date":      ("Date",        100, True),
            "title":     ("Title",       320, False),   # breiter, linksbündig
            "category":  ("Category",    120, True),
            "type":      ("Type",        80,  True),
            "amount":    ("Amount (€)",  100, True),
            "recurring": ("Recurring",   80,  True),
        }
        for col, (heading, width, center) in col_cfg.items():
            anchor = "center" if center else "w"
            self.tree.heading(col, text=heading,
                              command=lambda c=col: self._sort_by(c))
            self.tree.column(col, width=width, anchor=anchor, minwidth=40)

        self.tree.tag_configure("income",      foreground="#26C281")
        self.tree.tag_configure("expense",     foreground="#E74C3C")
        self.tree.tag_configure("rec_income",  foreground="#1ABC9C")
        self.tree.tag_configure("rec_expense", foreground="#F39C12")

        # Vertikaler Scrollbar
        vsb = ctk.CTkScrollbar(table_frame, command=self.tree.yview)
        vsb.grid(row=1, column=1, sticky="ns", pady=(0, 10))

        # Horizontaler Scrollbar (für lange Titel)
        hsb = ctk.CTkScrollbar(table_frame, orientation="horizontal",
                                command=self.tree.xview)
        hsb.grid(row=2, column=0, sticky="ew", padx=10)

        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 0))

        # Tooltip
        self.tree.bind("<Motion>", self._on_motion)
        self.tree.bind("<Leave>",  self._hide_tooltip)

    # ── Sortierung ────────────────────────────────────────────────
    def _sort_by(self, col):
        if self._sort_col == col:
            self._sort_asc = not self._sort_asc
        else:
            self._sort_col = col
            self._sort_asc = False   # default: neueste zuerst

        # Pfeil im Header anzeigen
        col_cfg = {
            "id": "ID", "date": "Date", "title": "Title",
            "category": "Category", "type": "Type",
            "amount": "Amount (€)", "recurring": "Recurring"
        }
        arrow = " ▲" if self._sort_asc else " ▼"
        for c, label in col_cfg.items():
            self.tree.heading(c, text=label + (arrow if c == col else ""))

        self._load_transactions()

    # ── Filter-Popup ──────────────────────────────────────────────
    def _open_filter_menu(self):
        if self._filter_popup and self._filter_popup.winfo_exists():
            self._filter_popup.destroy()
            self._filter_popup = None
            return

        popup = ctk.CTkToplevel(self)
        popup.title("Filter Transactions")
        popup.resizable(False, False)
        popup.attributes("-topmost", True)
        self._filter_popup = popup

        # Position unter Filter-Button
        self.update_idletasks()
        x = self.filter_btn.winfo_rootx()
        y = self.filter_btn.winfo_rooty() + self.filter_btn.winfo_height() + 4
        popup.geometry(f"240x295+{x}+{y}")

        ctk.CTkLabel(popup, text="Show transactions:",
                     font=ctk.CTkFont(size=13, weight="bold")
                     ).pack(pady=(14, 8), padx=20, anchor="w")

        OPTIONS = [
            ("income",      "💚  Income only"),
            ("expense",     "🔴  Expenses only"),
            ("rec_income",  "🔁  Recurring income"),
            ("rec_expense", "🔁  Recurring expenses"),
            ("one_time",    "1️⃣   One-time only"),
        ]
        self._filter_vars = {}
        for key, label in OPTIONS:
            var = ctk.BooleanVar(value=(key in self.active_filters))
            self._filter_vars[key] = var
            ctk.CTkCheckBox(popup, text=label, variable=var,
                            font=ctk.CTkFont(size=12)
                            ).pack(anchor="w", padx=22, pady=3)

        btns = ctk.CTkFrame(popup, fg_color="transparent")
        btns.pack(pady=(12, 14))
        ctk.CTkButton(btns, text="Apply", width=100,
                      fg_color="#26C281", hover_color="#1ea86d",
                      command=self._apply_filters
                      ).grid(row=0, column=0, padx=6)
        ctk.CTkButton(btns, text="Reset", width=80,
                      fg_color="#7F8C8D", hover_color="#6c7a7d",
                      command=self._reset_filters
                      ).grid(row=0, column=1, padx=6)

    def _apply_filters(self):
        self.active_filters = {k for k, v in self._filter_vars.items() if v.get()}
        n = len(self.active_filters)
        if n:
            self.filter_btn.configure(text=f"☰  Filter ({n})", fg_color="#F39C12")
        else:
            self.filter_btn.configure(text="☰  Filter", fg_color="#5E81F4")
        if self._filter_popup and self._filter_popup.winfo_exists():
            self._filter_popup.destroy()
        self._load_transactions()

    def _reset_filters(self):
        self.active_filters = set()
        self.filter_btn.configure(text="☰  Filter", fg_color="#5E81F4")
        if self._filter_popup and self._filter_popup.winfo_exists():
            self._filter_popup.destroy()
        self._load_transactions()

    # ── Tooltip ───────────────────────────────────────────────────
    def _on_motion(self, event):
        item = self.tree.identify_row(event.y)
        col  = self.tree.identify_column(event.x)
        if item and col == "#3":
            vals = self.tree.item(item, "values")
            if vals and len(vals) > 2:
                self._show_tooltip(event, str(vals[2]))
                return
        self._hide_tooltip(event)

    def _show_tooltip(self, event, text):
        self._hide_tooltip(None)
        x, y = event.x_root + 16, event.y_root + 10
        tip = ctk.CTkToplevel(self)
        tip.wm_overrideredirect(True)
        tip.wm_geometry(f"+{x}+{y}")
        tip.attributes("-topmost", True)
        ctk.CTkLabel(tip, text=text, fg_color="#333333",
                     corner_radius=6, font=ctk.CTkFont(size=11),
                     padx=8, pady=4).pack()
        self._tooltip = tip

    def _hide_tooltip(self, event):
        if self._tooltip:
            try:
                self._tooltip.destroy()
            except Exception:
                pass
            self._tooltip = None

    # ── Daten ─────────────────────────────────────────────────────
    def _load_transactions(self):
        try:
            search = self.search_entry.get().strip()

            # Sortier-Spalte mappen
            sort_map = {
                "id": "t.id", "date": "t.date", "title": "t.title",
                "category": "c.name", "type": "t.type",
                "amount": "t.amount", "recurring": "t.is_recurring"
            }
            order_col = sort_map.get(self._sort_col, "t.date")
            order_dir = "ASC" if self._sort_asc else "DESC"

            query = f"""
                SELECT t.id, t.date, t.title, c.name as category,
                       t.type, t.amount, t.is_recurring, t.recurring_interval
                FROM transactions t
                LEFT JOIN categories c ON t.category_id = c.id
                WHERE (t.title LIKE ? OR c.name LIKE ?)
            """
            params = [f"%{search}%", f"%{search}%"]

            f = self.active_filters
            if f:
                conds = []
                if "income"      in f: conds.append("(t.type='income'  AND t.is_recurring=0)")
                if "expense"     in f: conds.append("(t.type='expense' AND t.is_recurring=0)")
                if "rec_income"  in f: conds.append("(t.type='income'  AND t.is_recurring=1)")
                if "rec_expense" in f: conds.append("(t.type='expense' AND t.is_recurring=1)")
                if "one_time"    in f: conds.append("t.is_recurring=0")
                if conds:
                    query += " AND (" + " OR ".join(conds) + ")"

            query += f" ORDER BY {order_col} {order_dir}"
            rows = self.db.fetchall(query, params)

            self.tree.delete(*self.tree.get_children())
            for row in rows:
                amt = f"+{row['amount']:.2f}" if row['type'] == 'income' else f"-{row['amount']:.2f}"
                rec = f"🔁 {row['recurring_interval'] or ''}" if row['is_recurring'] else ""

                if   row['is_recurring'] and row['type'] == 'income':  tag = "rec_income"
                elif row['is_recurring'] and row['type'] == 'expense': tag = "rec_expense"
                elif row['type'] == 'income':                          tag = "income"
                else:                                                  tag = "expense"

                self.tree.insert("", "end", tags=(tag,), values=(
                    row['id'], row['date'], row['title'],
                    row['category'] or "–", row['type'], amt, rec
                ))
        except Exception as e:
            self.show_error(str(e))

    def _load_categories(self, *args):
        try:
            rows = self.db.fetchall(
                "SELECT name FROM categories WHERE type=? ORDER BY name",
                (self.type_var.get(),)
            )
            names = [r["name"] for r in rows]
            self.category_dropdown.configure(values=names)
            if names:
                self.category_var.set(names[0])
        except Exception as e:
            self.show_error(str(e))

    def _add_transaction(self):
        try:
            title     = self.title_entry.get().strip()
            amt_str   = self.amount_entry.get().strip()
            date_str  = self.date_entry.get().strip()
            cat_name  = self.category_var.get()
            note      = self.note_entry.get().strip()
            t_type    = self.type_var.get()
            is_rec    = self.recurring_var.get()
            interval  = self.interval_var.get() if is_rec else None

            if not title:   self.show_error("Please enter a title.");  return
            if not amt_str: self.show_error("Please enter an amount."); return

            amount = float(amt_str)
            if amount <= 0:
                self.show_error("Amount must be greater than 0.")
                return

            cat = self.db.fetchone("SELECT id FROM categories WHERE name=?", (cat_name,))
            cat_id = cat["id"] if cat else None

            self.db.execute(
                """INSERT INTO transactions
                   (title,amount,type,category_id,date,note,is_recurring,recurring_interval)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (title, amount, t_type, cat_id, date_str, note, is_rec, interval)
            )
            self.title_entry.delete(0, "end")
            self.amount_entry.delete(0, "end")
            self.note_entry.delete(0, "end")
            self._load_transactions()
        except ValueError:
            self.show_error("Invalid amount.")
        except Exception as e:
            self.show_error(str(e))

    def _delete_transaction(self):
        selected = self.tree.selection()
        if not selected:
            self.show_error("Please select a transaction to delete.")
            return
        try:
            for item in selected:
                t_id = self.tree.item(item)["values"][0]
                self.db.execute("DELETE FROM transactions WHERE id=?", (t_id,))
            self._load_transactions()
        except Exception as e:
            self.show_error(str(e))

    def _toggle_recurring(self):
        self.interval_dropdown.configure(
            state="normal" if self.recurring_var.get() else "disabled"
        )

    def on_show(self):
        self._load_categories()
        self._load_transactions()
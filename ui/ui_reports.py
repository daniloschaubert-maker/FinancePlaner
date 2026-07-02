import customtkinter as ctk
from tkinter import ttk
from datetime import datetime
from ui.base_page import BasePage


class ReportsPage(BasePage):
    def setup_ui(self):
        ctk.CTkLabel(
            self, text="Reports",
            font=ctk.CTkFont(size=26, weight="bold")
        ).grid(row=0, column=0, padx=10, pady=(0, 10), sticky="w")

        self.container = ctk.CTkFrame(self)
        self.container.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        self.container.grid_columnconfigure(0, weight=1)
        self.container.grid_rowconfigure(1, weight=1)

        self._build_controls()
        self._build_content()

    def _build_controls(self):
        top = ctk.CTkFrame(self.container)
        top.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        top.grid_columnconfigure(4, weight=1)

        ctk.CTkLabel(top, text="Report:").grid(row=0, column=0, padx=(15,5), pady=12)

        self.report_var = ctk.StringVar(value="monthly")
        ctk.CTkOptionMenu(
            top,
            values=["monthly", "yearly", "by_category", "recurring"],
            variable=self.report_var,
            width=160,
            command=lambda _: self._load_report()
        ).grid(row=0, column=1, padx=(0,15), pady=12)

        ctk.CTkLabel(top, text="Year:").grid(row=0, column=2, padx=(0,5))
        years = [str(y) for y in range(datetime.now().year - 3, datetime.now().year + 2)]
        self.year_var = ctk.StringVar(value=str(datetime.now().year))
        ctk.CTkOptionMenu(
            top, values=years, variable=self.year_var, width=90,
            command=lambda _: self._load_report()
        ).grid(row=0, column=3, padx=(0,10))

        ctk.CTkButton(
            top, text="🔄  Refresh", width=100,
            fg_color="#5E81F4", hover_color="#4a6bc4",
            command=self._load_report
        ).grid(row=0, column=5, padx=15)

    def _build_content(self):
        self.content = ctk.CTkFrame(self.container)
        self.content.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0,10))
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

    def _clear_content(self):
        for w in self.content.winfo_children():
            w.destroy()

    # ── Report Router ─────────────────────────────────────────────
    def _load_report(self):
        r = self.report_var.get()
        if   r == "monthly":     self._report_monthly()
        elif r == "yearly":      self._report_yearly()
        elif r == "by_category": self._report_by_category()
        elif r == "recurring":   self._report_recurring()

    # ── Monthly Overview ──────────────────────────────────────────
    def _report_monthly(self):
        self._clear_content()
        year = int(self.year_var.get())

        ctk.CTkLabel(self.content,
                     text=f"Monthly Overview {year}",
                     font=ctk.CTkFont(size=15, weight="bold")
                     ).grid(row=0, column=0, padx=15, pady=(12,8), sticky="w")

        cols = ("month","income","expenses","balance","transactions")
        tree = ttk.Treeview(self.content, columns=cols, show="headings", height=13)
        headers = {
            "month":        ("Month",        120),
            "income":       ("Income (€)",   120),
            "expenses":     ("Expenses (€)", 120),
            "balance":      ("Balance (€)",  120),
            "transactions": ("# Transactions", 120),
        }
        for col,(label,width) in headers.items():
            tree.heading(col, text=label)
            tree.column(col, width=width, anchor="center")

        tree.tag_configure("positive", foreground="#26C281")
        tree.tag_configure("negative", foreground="#E74C3C")

        MONTHS = ["January","February","March","April","May","June",
                  "July","August","September","October","November","December"]

        total_in = total_ex = total_tx = 0.0
        for m in range(1, 13):
            row_in = self.db.fetchone(
                """SELECT COALESCE(SUM(amount),0) as t FROM transactions
                   WHERE type='income' AND strftime('%m',date)=? AND strftime('%Y',date)=?""",
                (f"{m:02d}", str(year))
            )
            row_ex = self.db.fetchone(
                """SELECT COALESCE(SUM(amount),0) as t FROM transactions
                   WHERE type='expense' AND strftime('%m',date)=? AND strftime('%Y',date)=?""",
                (f"{m:02d}", str(year))
            )
            row_tx = self.db.fetchone(
                """SELECT COUNT(*) as c FROM transactions
                   WHERE strftime('%m',date)=? AND strftime('%Y',date)=?""",
                (f"{m:02d}", str(year))
            )
            inc = row_in["t"] or 0.0
            exp = row_ex["t"] or 0.0
            bal = inc - exp
            txc = row_tx["c"] or 0
            total_in += inc; total_ex += exp; total_tx += txc
            tag = "positive" if bal >= 0 else "negative"
            tree.insert("", "end", tags=(tag,), values=(
                MONTHS[m-1],
                f"{inc:,.2f}", f"{exp:,.2f}",
                f"{bal:+,.2f}", txc
            ))

        # Totals row
        total_bal = total_in - total_ex
        tag = "positive" if total_bal >= 0 else "negative"
        tree.insert("", "end", tags=(tag,), values=(
            "─── TOTAL ───",
            f"{total_in:,.2f}", f"{total_ex:,.2f}",
            f"{total_bal:+,.2f}", int(total_tx)
        ))

        tree.grid(row=1, column=0, sticky="nsew", padx=15, pady=(0,15))
        vsb = ctk.CTkScrollbar(self.content, command=tree.yview)
        vsb.grid(row=1, column=1, sticky="ns", pady=(0,15))
        tree.configure(yscrollcommand=vsb.set)
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(1, weight=1)

    # ── Yearly Comparison ─────────────────────────────────────────
    def _report_yearly(self):
        self._clear_content()
        ctk.CTkLabel(self.content, text="Yearly Comparison",
                     font=ctk.CTkFont(size=15, weight="bold")
                     ).grid(row=0, column=0, padx=15, pady=(12,8), sticky="w")

        cols = ("year","income","expenses","balance","transactions")
        tree = ttk.Treeview(self.content, columns=cols, show="headings", height=10)
        for col, (label, width) in {
            "year":         ("Year",         80),
            "income":       ("Income (€)",  140),
            "expenses":     ("Expenses (€)",140),
            "balance":      ("Balance (€)", 140),
            "transactions": ("# Tx",         80),
        }.items():
            tree.heading(col, text=label)
            tree.column(col, width=width, anchor="center")

        tree.tag_configure("positive", foreground="#26C281")
        tree.tag_configure("negative", foreground="#E74C3C")

        rows = self.db.fetchall(
            """SELECT strftime('%Y',date) as y,
                      ROUND(SUM(CASE WHEN type='income'  THEN amount ELSE 0 END),2) as inc,
                      ROUND(SUM(CASE WHEN type='expense' THEN amount ELSE 0 END),2) as exp,
                      COUNT(*) as cnt
               FROM transactions GROUP BY y ORDER BY y DESC"""
        )
        for r in rows:
            bal = (r["inc"] or 0) - (r["exp"] or 0)
            tag = "positive" if bal >= 0 else "negative"
            tree.insert("", "end", tags=(tag,), values=(
                r["y"],
                f"{r['inc'] or 0:,.2f}",
                f"{r['exp'] or 0:,.2f}",
                f"{bal:+,.2f}",
                r["cnt"]
            ))

        tree.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=15, pady=(0,15))
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(1, weight=1)

    # ── By Category ───────────────────────────────────────────────
    def _report_by_category(self):
        self._clear_content()
        year = int(self.year_var.get())
        ctk.CTkLabel(self.content, text=f"Spending by Category — {year}",
                     font=ctk.CTkFont(size=15, weight="bold")
                     ).grid(row=0, column=0, padx=15, pady=(12,8), sticky="w")

        cols = ("category","type","total","count","avg")
        tree = ttk.Treeview(self.content, columns=cols, show="headings", height=18)
        for col, (label, width) in {
            "category": ("Category",   160),
            "type":     ("Type",        80),
            "total":    ("Total (€)",  120),
            "count":    ("# Tx",        60),
            "avg":      ("Avg (€)",    100),
        }.items():
            tree.heading(col, text=label)
            tree.column(col, width=width, anchor="center")

        tree.tag_configure("income",  foreground="#26C281")
        tree.tag_configure("expense", foreground="#E74C3C")

        rows = self.db.fetchall(
            """SELECT COALESCE(c.name,'Unknown') as category,
                      t.type,
                      ROUND(SUM(t.amount),2) as total,
                      COUNT(*) as cnt,
                      ROUND(AVG(t.amount),2) as avg
               FROM transactions t
               LEFT JOIN categories c ON t.category_id = c.id
               WHERE strftime('%Y',t.date)=?
               GROUP BY c.name, t.type
               ORDER BY t.type, total DESC""",
            (str(year),)
        )
        for r in rows:
            tree.insert("", "end", tags=(r["type"],), values=(
                r["category"], r["type"],
                f"{r['total']:,.2f}", r["cnt"],
                f"{r['avg']:,.2f}"
            ))

        tree.grid(row=1, column=0, sticky="nsew", padx=15, pady=(0,15))
        vsb = ctk.CTkScrollbar(self.content, command=tree.yview)
        vsb.grid(row=1, column=1, sticky="ns", pady=(0,15))
        tree.configure(yscrollcommand=vsb.set)
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(1, weight=1)

    # ── Recurring ─────────────────────────────────────────────────
    def _report_recurring(self):
        self._clear_content()
        ctk.CTkLabel(self.content, text="Recurring Transactions",
                     font=ctk.CTkFont(size=15, weight="bold")
                     ).grid(row=0, column=0, padx=15, pady=(12,8), sticky="w")

        cols = ("title","category","type","amount","interval","monthly_impact")
        tree = ttk.Treeview(self.content, columns=cols, show="headings", height=18)
        for col, (label, width) in {
            "title":          ("Title",           200),
            "category":       ("Category",        130),
            "type":           ("Type",             80),
            "amount":         ("Amount (€)",      100),
            "interval":       ("Interval",         90),
            "monthly_impact": ("Monthly (€)",     100),
        }.items():
            tree.heading(col, text=label)
            tree.column(col, width=width, anchor="center")

        tree.tag_configure("income",  foreground="#26C281")
        tree.tag_configure("expense", foreground="#E74C3C")

        rows = self.db.fetchall(
            """SELECT t.title, COALESCE(c.name,'–') as category,
                      t.type, t.amount, t.recurring_interval
               FROM transactions t
               LEFT JOIN categories c ON t.category_id = c.id
               WHERE t.is_recurring = 1
               ORDER BY t.type, t.amount DESC"""
        )

        # Monatlicher Impact berechnen
        FACTOR = {"daily": 30, "weekly": 4.33, "monthly": 1, "yearly": 1/12}
        total_monthly_in = 0.0
        total_monthly_ex = 0.0

        for r in rows:
            factor  = FACTOR.get(r["recurring_interval"] or "monthly", 1)
            monthly = r["amount"] * factor
            if r["type"] == "income":
                total_monthly_in += monthly
            else:
                total_monthly_ex += monthly
            tree.insert("", "end", tags=(r["type"],), values=(
                r["title"][:40], r["category"], r["type"],
                f"{r['amount']:,.2f}",
                r["recurring_interval"] or "–",
                f"{monthly:,.2f}"
            ))

        tree.grid(row=1, column=0, sticky="nsew", padx=15, pady=(0,5))
        vsb = ctk.CTkScrollbar(self.content, command=tree.yview)
        vsb.grid(row=1, column=1, sticky="ns", pady=(0,5))
        tree.configure(yscrollcommand=vsb.set)

        # Summary
        sf = ctk.CTkFrame(self.content, fg_color="transparent")
        sf.grid(row=2, column=0, columnspan=2, sticky="ew", padx=15, pady=(4,12))
        net = total_monthly_in - total_monthly_ex
        color = "#26C281" if net >= 0 else "#E74C3C"
        ctk.CTkLabel(sf,
                     text=f"Estimated monthly income: €{total_monthly_in:,.2f}   |   "
                          f"Estimated monthly expenses: €{total_monthly_ex:,.2f}   |   "
                          f"Net: €{net:+,.2f}",
                     font=ctk.CTkFont(size=12), text_color=color
                     ).grid(row=0, column=0, sticky="w")

        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(1, weight=1)

    def on_show(self):
        self._load_report()
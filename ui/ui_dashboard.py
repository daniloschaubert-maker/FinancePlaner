import customtkinter as ctk
from datetime import datetime
from ui.base_page import BasePage


class DashboardPage(BasePage):
    def setup_ui(self):
        self.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            self, text="Dashboard",
            font=ctk.CTkFont(size=26, weight="bold")
        ).grid(row=0, column=0, padx=10, pady=(0, 10), sticky="w")

        scroll = ctk.CTkScrollableFrame(self)
        scroll.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        scroll.grid_columnconfigure(0, weight=1)
        scroll.grid_columnconfigure(1, weight=1)
        self.scroll = scroll

    def on_show(self):
        # Alle Widgets neu aufbauen
        for w in self.scroll.winfo_children():
            w.destroy()
        self._build_dashboard()

    def _build_dashboard(self):
        now   = datetime.now()
        month = now.month
        year  = now.year

        # ── Zeile 1: Konto-Karten ─────────────────────────────────
        row1 = ctk.CTkFrame(self.scroll, fg_color="transparent")
        row1.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        row1.grid_columnconfigure((0,1,2,3), weight=1)

        # Cash-Konto (Trade Republic)
        cash_balance, cash_interest = self._get_cash()
        self._card(row1, 0, "💰  TR Cash", f"€{cash_balance:,.2f}",
                   f"Interest total: €{cash_interest:,.2f}", "#5E81F4")

        # Monatliche Einnahmen
        income = self._get_monthly_total("income", month, year)
        self._card(row1, 1, "📈  Income this month", f"€{income:,.2f}",
                   f"{now.strftime('%B %Y')}", "#26C281")

        # Monatliche Ausgaben
        expense = self._get_monthly_total("expense", month, year)
        self._card(row1, 2, "📉  Expenses this month", f"€{expense:,.2f}",
                   f"{now.strftime('%B %Y')}", "#E74C3C")

        # Saldo diesen Monat
        balance = income - expense
        color   = "#26C281" if balance >= 0 else "#E74C3C"
        self._card(row1, 3, "⚖️  Balance this month",
                   f"{'+'if balance>=0 else ''}€{balance:,.2f}",
                   "Income minus expenses", color)

        # ── Zeile 2: Portfolio + Letzte Buchungen ──────────────────
        # Portfolio
        pf = ctk.CTkFrame(self.scroll)
        pf.grid(row=1, column=0, sticky="nsew", padx=(0,5), pady=(0,10))
        pf.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(pf, text="📈  Stock Portfolio",
                     font=ctk.CTkFont(size=14, weight="bold")
                     ).grid(row=0, column=0, padx=15, pady=(12,8), sticky="w")

        stocks = self._get_stocks()
        if stocks:
            total_inv = sum(s["quantity"] * s["buy_price"] for s in stocks)
            total_val = 0.0
            for s in stocks:
                cp = s["current_price"]
                if cp:
                    total_val += s["quantity"] * cp
                else:
                    total_val += s["quantity"] * s["buy_price"]

            total_pl  = total_val - total_inv
            pl_color  = "#26C281" if total_pl >= 0 else "#E74C3C"

            ctk.CTkLabel(pf, text=f"Invested:      €{total_inv:,.2f}",
                         font=ctk.CTkFont(family="Courier", size=12)
                         ).grid(row=1, column=0, padx=15, pady=2, sticky="w")
            ctk.CTkLabel(pf, text=f"Current value: €{total_val:,.2f}",
                         font=ctk.CTkFont(family="Courier", size=12)
                         ).grid(row=2, column=0, padx=15, pady=2, sticky="w")
            ctk.CTkLabel(pf, text=f"P&L:           €{total_pl:+,.2f}",
                         font=ctk.CTkFont(family="Courier", size=12),
                         text_color=pl_color
                         ).grid(row=3, column=0, padx=15, pady=(2,10), sticky="w")

            # Einzelne Positionen
            ctk.CTkLabel(pf, text="Positions:",
                         font=ctk.CTkFont(size=12, weight="bold")
                         ).grid(row=4, column=0, padx=15, pady=(4,4), sticky="w")

            for i, s in enumerate(stocks):
                cp = s["current_price"]
                if cp:
                    inv = s["quantity"] * s["buy_price"]
                    val = s["quantity"] * cp
                    pl  = val - inv
                    pct = (pl / inv * 100) if inv > 0 else 0
                    line = f"  {s['ticker']:12} {s['name'][:20]:20}  €{cp:.2f}  {pl:+.2f} ({pct:+.1f}%)"
                    color = "#26C281" if pl >= 0 else "#E74C3C"
                else:
                    line  = f"  {s['ticker']:12} {s['name'][:20]:20}  no price"
                    color = "#AAAAAA"
                ctk.CTkLabel(pf, text=line,
                             font=ctk.CTkFont(family="Courier", size=11),
                             text_color=color
                             ).grid(row=5+i, column=0, padx=15, pady=1, sticky="w")
        else:
            ctk.CTkLabel(pf, text="No stocks yet. Import a Trade Republic PDF.",
                         text_color="gray"
                         ).grid(row=1, column=0, padx=15, pady=15)

        # Letzte Buchungen
        rf = ctk.CTkFrame(self.scroll)
        rf.grid(row=1, column=1, sticky="nsew", padx=(5,0), pady=(0,10))
        rf.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(rf, text="🕐  Recent Transactions",
                     font=ctk.CTkFont(size=14, weight="bold")
                     ).grid(row=0, column=0, padx=15, pady=(12,8), sticky="w")

        recent = self._get_recent_transactions(15)
        for i, tx in enumerate(recent):
            sign  = "+" if tx["type"] == "income" else "-"
            color = "#26C281" if tx["type"] == "income" else "#E74C3C"
            title = tx["title"][:35]
            line  = f"  {tx['date']}  {sign}€{tx['amount']:8.2f}  {title}"
            ctk.CTkLabel(rf, text=line,
                         font=ctk.CTkFont(family="Courier", size=11),
                         text_color=color, anchor="w"
                         ).grid(row=i+1, column=0, padx=10, pady=1, sticky="w")

        if not recent:
            ctk.CTkLabel(rf, text="No transactions yet.",
                         text_color="gray"
                         ).grid(row=1, column=0, padx=15, pady=15)

        # ── Zeile 3: Top Ausgaben-Kategorien ──────────────────────
        cf = ctk.CTkFrame(self.scroll)
        cf.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0,10))
        cf.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(cf, text=f"📊  Top Expense Categories — {now.strftime('%B %Y')}",
                     font=ctk.CTkFont(size=14, weight="bold")
                     ).grid(row=0, column=0, columnspan=4, padx=15, pady=(12,8), sticky="w")

        cats = self._get_top_categories(month, year)
        if cats:
            max_total = max(c["total"] for c in cats) if cats else 1
            for i, c in enumerate(cats[:6]):
                pct = (c["total"] / max_total) * 100
                frame = ctk.CTkFrame(cf, fg_color="transparent")
                frame.grid(row=i+1, column=0, padx=15, pady=3, sticky="ew")
                frame.grid_columnconfigure(1, weight=1)

                ctk.CTkLabel(frame, text=f"{c['category']:18}",
                             font=ctk.CTkFont(family="Courier", size=12),
                             width=150, anchor="w"
                             ).grid(row=0, column=0, sticky="w")

                bar = ctk.CTkProgressBar(frame, height=14, corner_radius=4)
                bar.set(pct / 100)
                bar.configure(progress_color="#E74C3C")
                bar.grid(row=0, column=1, sticky="ew", padx=(8, 8))

                ctk.CTkLabel(frame, text=f"€{c['total']:,.2f}",
                             font=ctk.CTkFont(size=12), width=90, anchor="e"
                             ).grid(row=0, column=2, sticky="e")
            ctk.CTkLabel(cf, text="").grid(row=8, column=0, pady=4)
        else:
            ctk.CTkLabel(cf, text="No expense data for this month.",
                         text_color="gray"
                         ).grid(row=1, column=0, padx=15, pady=10)

    # ── DB-Abfragen ───────────────────────────────────────────────
    def _card(self, parent, col, title, value, sub, color):
        f = ctk.CTkFrame(parent)
        f.grid(row=0, column=col, padx=5, pady=5, sticky="ew")
        f.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(f, text=title,
                     font=ctk.CTkFont(size=11), text_color="gray"
                     ).grid(row=0, column=0, padx=12, pady=(10,2), sticky="w")
        ctk.CTkLabel(f, text=value,
                     font=ctk.CTkFont(size=20, weight="bold"),
                     text_color=color
                     ).grid(row=1, column=0, padx=12, pady=0, sticky="w")
        ctk.CTkLabel(f, text=sub,
                     font=ctk.CTkFont(size=10), text_color="gray"
                     ).grid(row=2, column=0, padx=12, pady=(2,10), sticky="w")

    def _get_cash(self):
        try:
            row = self.db.fetchone("SELECT balance, interest FROM cash_account LIMIT 1")
            if row:
                return row["balance"] or 0.0, row["interest"] or 0.0
        except Exception:
            pass
        return 0.0, 0.0

    def _get_monthly_total(self, tx_type, month, year):
        try:
            row = self.db.fetchone(
                """SELECT COALESCE(SUM(amount),0) as total FROM transactions
                   WHERE type=? AND strftime('%m',date)=? AND strftime('%Y',date)=?""",
                (tx_type, f"{month:02d}", str(year))
            )
            return row["total"] if row else 0.0
        except Exception:
            return 0.0

    def _get_stocks(self):
        try:
            return self.db.fetchall("SELECT * FROM stocks ORDER BY name")
        except Exception:
            return []

    def _get_recent_transactions(self, limit=15):
        try:
            return self.db.fetchall(
                """SELECT date, title, amount, type FROM transactions
                   ORDER BY date DESC, id DESC LIMIT ?""",
                (limit,)
            )
        except Exception:
            return []

    def _get_top_categories(self, month, year):
        try:
            return self.db.fetchall(
                """SELECT COALESCE(c.name,'Unknown') as category,
                          ROUND(SUM(t.amount),2) as total
                   FROM transactions t
                   LEFT JOIN categories c ON t.category_id = c.id
                   WHERE t.type='expense'
                     AND strftime('%m',t.date)=?
                     AND strftime('%Y',t.date)=?
                   GROUP BY c.name
                   ORDER BY total DESC LIMIT 6""",
                (f"{month:02d}", str(year))
            )
        except Exception:
            return []
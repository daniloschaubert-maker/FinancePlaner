import customtkinter as ctk
from tkinter import ttk
import threading
import math
from ui.base_page import BasePage


class StocksPage(BasePage):
    def setup_ui(self):
        ctk.CTkLabel(
            self, text="Stock Portfolio",
            font=ctk.CTkFont(size=26, weight="bold")
        ).grid(row=0, column=0, padx=10, pady=(0, 10), sticky="w")

        self.container = ctk.CTkFrame(self)
        self.container.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        self.container.grid_columnconfigure(1, weight=1)
        self.container.grid_rowconfigure(0, weight=1)

        self._sort_col = "name"
        self._sort_asc = True

        self._build_form()
        self._build_table()

    def _build_form(self):
        form = ctk.CTkFrame(self.container, width=280)
        form.grid(row=0, column=0, sticky="nsew", padx=(10, 5), pady=10)
        form.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(form, text="Add Stock",
                     font=ctk.CTkFont(size=16, weight="bold")
                     ).grid(row=0, column=0, padx=15, pady=(15, 10))

        fields = [
            ("Ticker Symbol",           "e.g. TTWO, LCUW.DE", "ticker_entry"),
            ("Company Name",            "e.g. Apple Inc.",    "name_entry"),
            ("Quantity (Shares)",       "0",                  "quantity_entry"),
            ("Buy Price per Share (€)", "0.00",               "buy_price_entry"),
            ("Buy Date (YYYY-MM-DD)",   "optional",           "buy_date_entry"),
        ]
        for i, (label, ph, attr) in enumerate(fields):
            ctk.CTkLabel(form, text=label).grid(row=i*2+1, column=0, padx=15, sticky="w")
            e = ctk.CTkEntry(form, placeholder_text=ph)
            e.grid(row=i*2+2, column=0, padx=15, pady=(0, 10), sticky="ew")
            setattr(self, attr, e)

        ctk.CTkButton(form, text="Add Stock",
                      fg_color="#26C281", hover_color="#1ea86d",
                      command=self._add_stock
                      ).grid(row=11, column=0, padx=15, pady=(5, 5), sticky="ew")

        self.refresh_btn = ctk.CTkButton(
            form, text="🔄  Refresh Prices",
            fg_color="#5E81F4", hover_color="#4a6bc4",
            command=self._refresh_async
        )
        self.refresh_btn.grid(row=12, column=0, padx=15, pady=(0, 5), sticky="ew")

        ctk.CTkButton(form, text="Delete Selected",
                      fg_color="#E74C3C", hover_color="#c0392b",
                      command=self._delete_stock
                      ).grid(row=13, column=0, padx=15, pady=(0, 5), sticky="ew")

        self.status_lbl = ctk.CTkLabel(
            form, text="", font=ctk.CTkFont(size=11),
            text_color="gray", wraplength=235
        )
        self.status_lbl.grid(row=14, column=0, padx=15, pady=(2, 8))

        sf = ctk.CTkFrame(form)
        sf.grid(row=15, column=0, padx=15, pady=(0, 15), sticky="ew")
        sf.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(sf, text="Portfolio Summary",
                     font=ctk.CTkFont(size=13, weight="bold")
                     ).grid(row=0, column=0, pady=(10, 5))
        self.lbl_invested = ctk.CTkLabel(sf, text="Invested: –")
        self.lbl_invested.grid(row=1, column=0, pady=2)
        self.lbl_value = ctk.CTkLabel(sf, text="Current Value: –")
        self.lbl_value.grid(row=2, column=0, pady=2)
        self.lbl_pl = ctk.CTkLabel(sf, text="P&L: –")
        self.lbl_pl.grid(row=3, column=0, pady=(2, 10))

    def _build_table(self):
        right = ctk.CTkFrame(self.container)
        right.grid(row=0, column=1, sticky="nsew", padx=(5, 10), pady=10)
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(0, weight=1)

        cols = ("id","ticker","name","quantity","buy_price",
                "current_price","value","pl","pl_percent")
        self.tree = ttk.Treeview(right, columns=cols, show="headings", height=25)

        col_cfg = {
            "id":            ("ID",          40,  True,  True),
            "ticker":        ("Ticker",       90,  True,  False),
            "name":          ("Name",        200,  False, False),
            "quantity":      ("Shares",       85,  True,  True),
            "buy_price":     ("Buy (€)",      90,  True,  True),
            "current_price": ("Current (€)", 100,  True,  True),
            "value":         ("Value (€)",   100,  True,  True),
            "pl":            ("P&L (€)",      95,  True,  True),
            "pl_percent":    ("P&L %",        80,  True,  True),
        }
        self._col_numeric = {c: cfg[3] for c, cfg in col_cfg.items()}

        for col, (label, width, center, _) in col_cfg.items():
            self.tree.heading(col, text=label,
                              command=lambda c=col: self._sort_by(c))
            self.tree.column(col, width=width,
                             anchor="center" if center else "w", minwidth=30)

        self.tree.tag_configure("gain",    foreground="#26C281")
        self.tree.tag_configure("loss",    foreground="#E74C3C")
        self.tree.tag_configure("neutral", foreground="#AAAAAA")

        vsb = ctk.CTkScrollbar(right, command=self.tree.yview)
        vsb.grid(row=0, column=1, sticky="ns", pady=10)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)

        self._update_heading_arrows()

    # ── Sortierung ────────────────────────────────────────────────
    def _update_heading_arrows(self):
        labels = {
            "id":"ID","ticker":"Ticker","name":"Name","quantity":"Shares",
            "buy_price":"Buy (€)","current_price":"Current (€)",
            "value":"Value (€)","pl":"P&L (€)","pl_percent":"P&L %"
        }
        arrow = " ▲" if self._sort_asc else " ▼"
        for c, lbl in labels.items():
            self.tree.heading(c, text=lbl + (arrow if c == self._sort_col else ""))

    def _sort_by(self, col):
        if self._sort_col == col:
            self._sort_asc = not self._sort_asc
        else:
            self._sort_col = col
            # Zahlen: höchste zuerst; Text: A→Z
            self._sort_asc = not self._col_numeric.get(col, True)
        self._update_heading_arrows()
        self._load_stocks()

    # ── Daten laden (nur im Hauptthread) ─────────────────────────
    def _load_stocks(self):
        try:
            rows = self.db.fetchall("SELECT * FROM stocks")
            self.tree.delete(*self.tree.get_children())

            total_invested = 0.0
            total_value    = 0.0
            data = []

            for row in rows:
                qty       = row["quantity"]
                buy_price = row["buy_price"]
                invested  = qty * buy_price
                total_invested += invested

                try:
                    cp = row["current_price"]
                    if cp is not None and math.isnan(float(cp)):
                        cp = None
                except Exception:
                    cp = None

                if cp and float(cp) > 0:
                    cp = float(cp)
                    value  = qty * cp
                    pl     = value - invested
                    pl_pct = (pl / invested * 100) if invested > 0 else 0.0
                    total_value += value
                    tag = "gain" if pl >= 0 else "loss"
                    display = (
                        row["id"], row["ticker"], row["name"],
                        f"{qty:.4f}", f"{buy_price:.2f}",
                        f"{cp:.2f}", f"{value:.2f}",
                        f"{pl:+.2f}", f"{pl_pct:+.1f}%"
                    )
                    sort_vals = (row["id"], row["ticker"], row["name"],
                                 qty, buy_price, cp, value, pl, pl_pct)
                else:
                    total_value += invested
                    tag = "neutral"
                    display = (
                        row["id"], row["ticker"], row["name"],
                        f"{qty:.4f}", f"{buy_price:.2f}",
                        "–", f"{invested:.2f}", "–", "–"
                    )
                    sort_vals = (row["id"], row["ticker"], row["name"],
                                 qty, buy_price, -1, invested, -999999, -999999)

                data.append((sort_vals, display, tag))

            # Sortieren
            col_idx = {
                "id":0,"ticker":1,"name":2,"quantity":3,"buy_price":4,
                "current_price":5,"value":6,"pl":7,"pl_percent":8
            }
            idx = col_idx.get(self._sort_col, 2)
            is_num = self._col_numeric.get(self._sort_col, False)

            def sort_key(item):
                v = item[0][idx]
                if is_num:
                    safe = v if (v is not None and v != -999999) else 0
                    return (v is None or v == -999999, safe)
                else:
                    return str(v or "").lower()

            data.sort(key=sort_key, reverse=not self._sort_asc)

            for _, display, tag in data:
                self.tree.insert("", "end", tags=(tag,), values=display)

            total_pl = total_value - total_invested
            self.lbl_invested.configure(text=f"Invested: €{total_invested:.2f}")
            self.lbl_value.configure(text=f"Current Value: €{total_value:.2f}")
            self.lbl_pl.configure(
                text=f"P&L: €{total_pl:+.2f}",
                text_color="#26C281" if total_pl >= 0 else "#E74C3C"
            )
        except Exception as e:
            self.show_error(str(e))

    # ── Preise abrufen ────────────────────────────────────────────
    # FIX: DB-Zugriff NUR im Hauptthread via self.after()
    def _refresh_async(self):
        self.refresh_btn.configure(text="⏳  Loading...", state="disabled")
        self.status_lbl.configure(text="Fetching live prices...", text_color="orange")

        # Ticker-Liste im Hauptthread lesen
        try:
            rows = self.db.fetchall("SELECT ticker FROM stocks")
            tickers = [r["ticker"] for r in rows]
        except Exception as e:
            self.status_lbl.configure(text=f"Error: {e}", text_color="#E74C3C")
            self.refresh_btn.configure(text="🔄  Refresh Prices", state="normal")
            return

        if not tickers:
            self.status_lbl.configure(text="No stocks found.", text_color="gray")
            self.refresh_btn.configure(text="🔄  Refresh Prices", state="normal")
            return

        def worker():
            """Nur yfinance-Aufrufe hier — KEIN DB-Zugriff!"""
            try:
                from services.stock_tracker import StockTracker
                results = {}   # ticker → price (float) oder None
                for ticker in tickers:
                    results[ticker] = StockTracker.get_current_price(ticker)

                # Ergebnisse zurück in Hauptthread
                self.after(0, lambda: self._apply_prices(results))

            except Exception as e:
                self.after(0, lambda err=e: self._refresh_error(err))

        threading.Thread(target=worker, daemon=True).start()

    def _apply_prices(self, results: dict):
        """Wird im Hauptthread aufgerufen — DB-Schreibzugriff sicher."""
        updated, failed = [], []
        for ticker, price in results.items():
            if price and price > 0:
                try:
                    self.db.execute(
                        "UPDATE stocks SET current_price=? WHERE ticker=?",
                        (price, ticker)
                    )
                    updated.append(f"{ticker} €{price:.2f}")
                except Exception:
                    failed.append(ticker)
            else:
                failed.append(ticker)

        self._load_stocks()
        self.refresh_btn.configure(text="🔄  Refresh Prices", state="normal")

        if updated:
            msg   = f"✅ Updated: {', '.join(updated)}"
            color = "#26C281"
        else:
            msg   = "⚠️ No prices fetched."
            color = "#F39C12"
        if failed:
            msg  += f"\n⚠️ Not found: {', '.join(failed)}"
            color = "#F39C12"
        self.status_lbl.configure(text=msg, text_color=color)

    def _refresh_error(self, err):
        self.refresh_btn.configure(text="🔄  Refresh Prices", state="normal")
        self.status_lbl.configure(text=f"Error: {err}", text_color="#E74C3C")

    # ── CRUD ──────────────────────────────────────────────────────
    def _add_stock(self):
        try:
            ticker    = self.ticker_entry.get().strip().upper()
            name      = self.name_entry.get().strip()
            qty_str   = self.quantity_entry.get().strip()
            price_str = self.buy_price_entry.get().strip()
            buy_date  = self.buy_date_entry.get().strip() or None

            if not ticker or not name or not qty_str or not price_str:
                self.show_error("Please fill in all required fields.")
                return
            qty = float(qty_str)
            buy_price = float(price_str)
            if qty <= 0 or buy_price <= 0:
                self.show_error("Quantity and price must be greater than 0.")
                return

            self.db.execute(
                "INSERT OR REPLACE INTO stocks (ticker,name,quantity,buy_price,buy_date,source) VALUES (?,?,?,?,?,'manual')",
                (ticker, name, qty, buy_price, buy_date)
            )
            for e in [self.ticker_entry, self.name_entry,
                      self.quantity_entry, self.buy_price_entry, self.buy_date_entry]:
                e.delete(0, "end")
            self._load_stocks()
        except ValueError:
            self.show_error("Invalid number for quantity or price.")
        except Exception as e:
            self.show_error(str(e))

    def _delete_stock(self):
        selected = self.tree.selection()
        if not selected:
            self.show_error("Please select a stock to delete.")
            return
        try:
            for item in selected:
                self.db.execute("DELETE FROM stocks WHERE id=?",
                                (self.tree.item(item)["values"][0],))
            self._load_stocks()
        except Exception as e:
            self.show_error(str(e))

    def on_show(self):
        self._load_stocks()
        self._refresh_async()
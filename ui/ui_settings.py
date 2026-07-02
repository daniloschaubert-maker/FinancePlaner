import customtkinter as ctk
from ui.base_page import BasePage


class SettingsPage(BasePage):
    def setup_ui(self):
        ctk.CTkLabel(
            self, text="Settings",
            font=ctk.CTkFont(size=26, weight="bold")
        ).grid(row=0, column=0, padx=10, pady=(0, 10), sticky="w")

        scroll = ctk.CTkScrollableFrame(self)
        scroll.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        scroll.grid_columnconfigure(0, weight=1)
        self.scroll = scroll

        self._build_settings()

    def _build_settings(self):
        row = 0

        # ── Appearance ────────────────────────────────────────────
        row = self._section(row, "🎨  Appearance")

        ctk.CTkLabel(self.scroll, text="Theme", font=ctk.CTkFont(size=13)
                     ).grid(row=row, column=0, padx=20, pady=(4,2), sticky="w")
        row += 1
        self.theme_var = ctk.StringVar(value=self._load_setting("theme", "dark"))
        ctk.CTkSegmentedButton(
            self.scroll, values=["dark", "light", "system"],
            variable=self.theme_var, command=self._apply_theme
        ).grid(row=row, column=0, padx=20, pady=(0,12), sticky="w")
        row += 1

        # ── Currency ──────────────────────────────────────────────
        row = self._section(row, "💶  Currency")

        ctk.CTkLabel(self.scroll, text="Display Currency", font=ctk.CTkFont(size=13)
                     ).grid(row=row, column=0, padx=20, pady=(4,2), sticky="w")
        row += 1
        self.currency_var = ctk.StringVar(value=self._load_setting("currency", "EUR"))
        ctk.CTkOptionMenu(
            self.scroll, values=["EUR", "USD", "GBP", "CHF"],
            variable=self.currency_var, width=120
        ).grid(row=row, column=0, padx=20, pady=(0,12), sticky="w")
        row += 1

        # ── Email Alerts ──────────────────────────────────────────
        row = self._section(row, "📧  Budget Email Alerts")

        self.email_alerts_var = ctk.BooleanVar(
            value=self._load_setting("email_alerts", "false") == "true"
        )
        ctk.CTkSwitch(
            self.scroll, text="Enable budget alert emails",
            variable=self.email_alerts_var
        ).grid(row=row, column=0, padx=20, pady=(4,8), sticky="w")
        row += 1

        ctk.CTkLabel(self.scroll, text="Alert Email Address", font=ctk.CTkFont(size=13)
                     ).grid(row=row, column=0, padx=20, pady=(4,2), sticky="w")
        row += 1
        self.email_entry = ctk.CTkEntry(
            self.scroll, placeholder_text="your@email.com", width=300
        )
        self.email_entry.insert(0, self._load_setting("alert_email", ""))
        self.email_entry.grid(row=row, column=0, padx=20, pady=(0,4), sticky="w")
        row += 1

        ctk.CTkLabel(
            self.scroll,
            text="Email is sent when budget usage exceeds the alert threshold set per category.",
            font=ctk.CTkFont(size=11), text_color="gray"
        ).grid(row=row, column=0, padx=20, pady=(0,12), sticky="w")
        row += 1

        # ── Database ──────────────────────────────────────────────
        row = self._section(row, "🗄️  Database")

        db_frame = ctk.CTkFrame(self.scroll, fg_color="transparent")
        db_frame.grid(row=row, column=0, padx=20, pady=(4,12), sticky="w")
        row += 1

        ctk.CTkButton(
            db_frame, text="🗑  Clear All Transactions",
            fg_color="#E74C3C", hover_color="#c0392b", width=220,
            command=self._clear_transactions
        ).grid(row=0, column=0, padx=(0,10))

        ctk.CTkButton(
            db_frame, text="🗑  Clear All Stocks",
            fg_color="#E74C3C", hover_color="#c0392b", width=180,
            command=self._clear_stocks
        ).grid(row=0, column=1, padx=(0,10))

        ctk.CTkButton(
            db_frame, text="🗑  Clear Cash Account",
            fg_color="#7F8C8D", hover_color="#6c7a7d", width=180,
            command=self._clear_cash
        ).grid(row=0, column=2)

        # ── About ─────────────────────────────────────────────────
        row = self._section(row, "ℹ️  About")

        for line in [
            "FinancePlanner Pro  v1.0",
            "Budget tracking · Recurring transactions · PDF import",
            "Supports: Sparkasse · Trade Republic",
            "Stock tracking via yfinance",
        ]:
            ctk.CTkLabel(
                self.scroll, text=line,
                font=ctk.CTkFont(size=12), text_color="gray"
            ).grid(row=row, column=0, padx=20, pady=1, sticky="w")
            row += 1

        ctk.CTkLabel(self.scroll, text="").grid(row=row, column=0, pady=4)
        row += 1

        # ── Save Button ───────────────────────────────────────────
        ctk.CTkButton(
            self.scroll, text="💾  Save Settings",
            fg_color="#26C281", hover_color="#1ea86d", width=180,
            command=self._save_settings
        ).grid(row=row, column=0, padx=20, pady=(8,20), sticky="w")
        row += 1

        self.status_lbl = ctk.CTkLabel(
            self.scroll, text="", font=ctk.CTkFont(size=12)
        )
        self.status_lbl.grid(row=row, column=0, padx=20, sticky="w")

    def _section(self, row, title):
        if row > 0:
            ctk.CTkLabel(self.scroll, text="").grid(row=row, column=0, pady=2)
            row += 1
        ctk.CTkLabel(
            self.scroll, text=title,
            font=ctk.CTkFont(size=15, weight="bold")
        ).grid(row=row, column=0, padx=15, pady=(8,4), sticky="w")
        row += 1
        sep = ctk.CTkFrame(self.scroll, height=1, fg_color="gray40")
        sep.grid(row=row, column=0, sticky="ew", padx=15, pady=(0,6))
        row += 1
        return row

    def _load_setting(self, key, default=""):
        try:
            row = self.db.fetchone(
                "SELECT value FROM settings WHERE key=?", (key,)
            )
            return row["value"] if row else default
        except Exception:
            return default

    def _save_setting(self, key, value):
        try:
            existing = self.db.fetchone(
                "SELECT key FROM settings WHERE key=?", (key,)
            )
            if existing:
                self.db.execute(
                    "UPDATE settings SET value=? WHERE key=?", (value, key)
                )
            else:
                self.db.execute(
                    "INSERT INTO settings (key,value) VALUES (?,?)", (key, value)
                )
        except Exception:
            pass

    def _save_settings(self):
        self._save_setting("theme", self.theme_var.get())
        self._save_setting("currency", self.currency_var.get())
        self._save_setting("email_alerts", "true" if self.email_alerts_var.get() else "false")
        self._save_setting("alert_email", self.email_entry.get().strip())
        self._apply_theme(self.theme_var.get())
        self.status_lbl.configure(text="✅  Settings saved.", text_color="#26C281")

    def _apply_theme(self, mode):
        import customtkinter as ctk
        ctk.set_appearance_mode(mode)

    def _confirm_and_run(self, message, action):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Confirm")
        dialog.geometry("380x150")
        dialog.grab_set()
        dialog.attributes("-topmost", True)
        ctk.CTkLabel(dialog, text=message, wraplength=340,
                     font=ctk.CTkFont(size=13)
                     ).pack(pady=(20,10), padx=20)
        bf = ctk.CTkFrame(dialog, fg_color="transparent")
        bf.pack()
        def confirm():
            dialog.destroy()
            action()
        ctk.CTkButton(bf, text="Yes, delete", fg_color="#E74C3C",
                      hover_color="#c0392b", command=confirm
                      ).grid(row=0, column=0, padx=8)
        ctk.CTkButton(bf, text="Cancel", fg_color="#7F8C8D",
                      hover_color="#6c7a7d", command=dialog.destroy
                      ).grid(row=0, column=1, padx=8)

    def _clear_transactions(self):
        self._confirm_and_run(
            "Delete ALL transactions? This cannot be undone.",
            lambda: (self.db.execute("DELETE FROM transactions"),
                     self.status_lbl.configure(text="✅  All transactions deleted.", text_color="#26C281"))
        )

    def _clear_stocks(self):
        self._confirm_and_run(
            "Delete ALL stocks? This cannot be undone.",
            lambda: (self.db.execute("DELETE FROM stocks"),
                     self.status_lbl.configure(text="✅  All stocks deleted.", text_color="#26C281"))
        )

    def _clear_cash(self):
        self._confirm_and_run(
            "Clear the Trade Republic cash account?",
            lambda: (self.db.execute("DELETE FROM cash_account"),
                     self.status_lbl.configure(text="✅  Cash account cleared.", text_color="#26C281"))
        )

    def on_show(self):
        pass
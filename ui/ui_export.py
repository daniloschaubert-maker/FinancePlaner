import customtkinter as ctk
from tkinter import filedialog
from datetime import datetime
from ui.base_page import BasePage


class ExportPage(BasePage):
    def setup_ui(self):
        ctk.CTkLabel(
            self, text="Export",
            font=ctk.CTkFont(size=26, weight="bold")
        ).grid(row=0, column=0, padx=10, pady=(0, 10), sticky="w")

        self.container = ctk.CTkFrame(self)
        self.container.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        self.container.grid_columnconfigure(0, weight=1)
        self.container.grid_rowconfigure(2, weight=1)

        self._build_options()
        self._build_preview()

    def _build_options(self):
        top = ctk.CTkFrame(self.container)
        top.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        top.grid_columnconfigure(0, weight=1)
        top.grid_columnconfigure(1, weight=1)
        top.grid_columnconfigure(2, weight=1)

        # ── What to export ─────────────────────────────────────────
        ctk.CTkLabel(top, text="What to export",
                     font=ctk.CTkFont(size=13, weight="bold")
                     ).grid(row=0, column=0, columnspan=3, padx=15, pady=(12,6), sticky="w")

        self.export_type = ctk.StringVar(value="transactions")
        for i, (val, label) in enumerate([
            ("transactions", "💳  Transactions"),
            ("stocks",       "📈  Stocks"),
            ("summary",      "📊  Summary by Category"),
        ]):
            ctk.CTkRadioButton(top, text=label,
                               variable=self.export_type, value=val
                               ).grid(row=1, column=i, padx=15, pady=(0,12), sticky="w")

        # ── Format ─────────────────────────────────────────────────
        ctk.CTkLabel(top, text="Format",
                     font=ctk.CTkFont(size=13, weight="bold")
                     ).grid(row=2, column=0, columnspan=3, padx=15, pady=(4,6), sticky="w")

        self.export_format = ctk.StringVar(value="csv")
        for i, (val, label) in enumerate([
            ("csv",  "📄  CSV  (Excel-compatible)"),
            ("json", "📋  JSON"),
        ]):
            ctk.CTkRadioButton(top, text=label,
                               variable=self.export_format, value=val
                               ).grid(row=3, column=i, padx=15, pady=(0,12), sticky="w")

        # ── Date filter (only for transactions/summary) ────────────
        df = ctk.CTkFrame(top, fg_color="transparent")
        df.grid(row=4, column=0, columnspan=3, padx=10, pady=(0,10), sticky="ew")
        df.grid_columnconfigure(1, weight=1)
        df.grid_columnconfigure(3, weight=1)

        ctk.CTkLabel(df, text="From date:").grid(row=0, column=0, padx=(5,5))
        self.date_from = ctk.CTkEntry(df, placeholder_text="YYYY-MM-DD (optional)")
        self.date_from.grid(row=0, column=1, sticky="ew", padx=(0,15))

        ctk.CTkLabel(df, text="To date:").grid(row=0, column=2, padx=(0,5))
        self.date_to = ctk.CTkEntry(df, placeholder_text="YYYY-MM-DD (optional)")
        self.date_to.insert(0, datetime.today().strftime("%Y-%m-%d"))
        self.date_to.grid(row=0, column=3, sticky="ew")

        # ── Buttons ────────────────────────────────────────────────
        bf = ctk.CTkFrame(top, fg_color="transparent")
        bf.grid(row=5, column=0, columnspan=3, pady=(4,14))

        ctk.CTkButton(bf, text="👁  Preview", width=120,
                      fg_color="#5E81F4", hover_color="#4a6bc4",
                      command=self._update_preview
                      ).grid(row=0, column=0, padx=8)

        ctk.CTkButton(bf, text="💾  Export to File", width=150,
                      fg_color="#26C281", hover_color="#1ea86d",
                      command=self._do_export
                      ).grid(row=0, column=1, padx=8)

        self.status_lbl = ctk.CTkLabel(top, text="",
                                       font=ctk.CTkFont(size=12), text_color="gray")
        self.status_lbl.grid(row=6, column=0, columnspan=3, pady=(0,8))

    def _build_preview(self):
        ctk.CTkLabel(self.container, text="Preview  (first 50 rows)",
                     font=ctk.CTkFont(size=13, weight="bold")
                     ).grid(row=1, column=0, padx=15, pady=(0, 4), sticky="w")

        self.preview_box = ctk.CTkTextbox(
            self.container,
            font=ctk.CTkFont(family="Courier", size=11),
            wrap="none"
        )
        self.preview_box.grid(row=2, column=0, sticky="nsew", padx=10, pady=(0,10))

    # ── Data fetching ─────────────────────────────────────────────
    def _get_rows(self):
        t      = self.export_type.get()
        date_f = self.date_from.get().strip() or "1900-01-01"
        date_t = self.date_to.get().strip()   or datetime.today().strftime("%Y-%m-%d")

        if t == "transactions":
            return self.db.fetchall(
                """SELECT t.id, t.date, t.title,
                          COALESCE(c.name,'–') as category,
                          t.type, t.amount,
                          CASE WHEN t.is_recurring=1 THEN t.recurring_interval ELSE '' END as recurring,
                          COALESCE(t.note,'') as note
                   FROM transactions t
                   LEFT JOIN categories c ON t.category_id = c.id
                   WHERE t.date BETWEEN ? AND ?
                   ORDER BY t.date DESC""",
                (date_f, date_t)
            )
        elif t == "stocks":
            return self.db.fetchall(
                """SELECT ticker, name, quantity, buy_price,
                          COALESCE(current_price, '') as current_price,
                          COALESCE(buy_date,'') as buy_date, source
                   FROM stocks ORDER BY name"""
            )
        elif t == "summary":
            return self.db.fetchall(
                """SELECT t.type, COALESCE(c.name,'Unknown') as category,
                          ROUND(SUM(t.amount),2) as total_eur,
                          COUNT(*) as num_transactions
                   FROM transactions t
                   LEFT JOIN categories c ON t.category_id = c.id
                   WHERE t.date BETWEEN ? AND ?
                   GROUP BY t.type, c.name
                   ORDER BY t.type, total_eur DESC""",
                (date_f, date_t)
            )
        return []

    # ── Formatting ────────────────────────────────────────────────
    def _to_csv(self, rows) -> str:
        if not rows:
            return "No data found for the selected options."
        keys  = list(rows[0].keys())
        lines = [",".join(keys)]
        for row in rows:
            vals = []
            for k in keys:
                v = str(row[k] if row[k] is not None else "")
                if "," in v or '"' in v or "\n" in v:
                    v = '"' + v.replace('"', '""') + '"'
                vals.append(v)
            lines.append(",".join(vals))
        return "\n".join(lines)

    def _to_json(self, rows) -> str:
        import json
        return json.dumps([dict(r) for r in rows], indent=2, ensure_ascii=False)

    def _formatted(self, rows) -> str:
        return self._to_csv(rows) if self.export_format.get() == "csv" else self._to_json(rows)

    # ── Actions ───────────────────────────────────────────────────
    def _update_preview(self):
        try:
            rows    = self._get_rows()
            content = self._formatted(rows)
            lines   = content.split("\n")
            preview = "\n".join(lines[:50])
            if len(lines) > 50:
                preview += f"\n\n... {len(lines)-50} more rows not shown"
            self.preview_box.delete("1.0", "end")
            self.preview_box.insert("1.0", preview)
            self.status_lbl.configure(
                text=f"{len(rows)} records ready to export.",
                text_color="gray"
            )
        except Exception as e:
            self.status_lbl.configure(text=f"Error: {e}", text_color="#E74C3C")

    def _do_export(self):
        try:
            rows = self._get_rows()
            if not rows:
                self.status_lbl.configure(
                    text="No data to export.", text_color="#F39C12"
                )
                return

            ext      = ".csv" if self.export_format.get() == "csv" else ".json"
            name     = f"{self.export_type.get()}_{datetime.today().strftime('%Y%m%d')}{ext}"
            filetypes = [("CSV files","*.csv")] if ext==".csv" else [("JSON files","*.json")]

            path = filedialog.asksaveasfilename(
                defaultextension=ext,
                initialfile=name,
                filetypes=filetypes,
                title="Save Export File"
            )
            if not path:
                return

            with open(path, "w", encoding="utf-8-sig") as f:   # utf-8-sig = Excel-kompatibel
                f.write(self._formatted(rows))

            self.status_lbl.configure(
                text=f"✅  Exported {len(rows)} records → {path.split('/')[-1]}",
                text_color="#26C281"
            )
        except Exception as e:
            self.status_lbl.configure(text=f"Error: {e}", text_color="#E74C3C")

    def on_show(self):
        self._update_preview()
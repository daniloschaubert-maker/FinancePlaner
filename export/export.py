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
        self.container.grid_rowconfigure(1, weight=1)

        self._build_options()
        self._build_preview()

    def _build_options(self):
        top = ctk.CTkFrame(self.container)
        top.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        top.grid_columnconfigure(0, weight=1)
        top.grid_columnconfigure(1, weight=1)
        top.grid_columnconfigure(2, weight=1)

        # ── Export-Typ ─────────────────────────────────────────────
        ctk.CTkLabel(top, text="Export Type",
                     font=ctk.CTkFont(size=13, weight="bold")
                     ).grid(row=0, column=0, columnspan=3, padx=15, pady=(12,6), sticky="w")

        self.export_type = ctk.StringVar(value="transactions")
        types = [
            ("transactions", "💳  Transactions"),
            ("stocks",       "📈  Stocks"),
            ("summary",      "📊  Summary"),
        ]
        for i, (val, label) in enumerate(types):
            ctk.CTkRadioButton(
                top, text=label, variable=self.export_type, value=val,
                command=self._update_preview
            ).grid(row=1, column=i, padx=15, pady=(0,10), sticky="w")

        # ── Format ─────────────────────────────────────────────────
        ctk.CTkLabel(top, text="Format",
                     font=ctk.CTkFont(size=13, weight="bold")
                     ).grid(row=2, column=0, columnspan=3, padx=15, pady=(6,6), sticky="w")

        self.export_format = ctk.StringVar(value="csv")
        fmts = [
            ("csv",  "📄  CSV"),
            ("json", "📋  JSON"),
        ]
        for i, (val, label) in enumerate(fmts):
            ctk.CTkRadioButton(
                top, text=label, variable=self.export_format, value=val,
                command=self._update_preview
            ).grid(row=3, column=i, padx=15, pady=(0,10), sticky="w")

        # ── Datumsfilter ───────────────────────────────────────────
        date_frame = ctk.CTkFrame(top, fg_color="transparent")
        date_frame.grid(row=4, column=0, columnspan=3, padx=10, pady=(0,10), sticky="ew")
        date_frame.grid_columnconfigure(1, weight=1)
        date_frame.grid_columnconfigure(3, weight=1)

        ctk.CTkLabel(date_frame, text="From:").grid(row=0, column=0, padx=(5,5))
        self.date_from = ctk.CTkEntry(date_frame, placeholder_text="YYYY-MM-DD")
        self.date_from.grid(row=0, column=1, sticky="ew", padx=(0,15))

        ctk.CTkLabel(date_frame, text="To:").grid(row=0, column=2, padx=(0,5))
        self.date_to = ctk.CTkEntry(date_frame, placeholder_text="YYYY-MM-DD")
        self.date_to.insert(0, datetime.today().strftime("%Y-%m-%d"))
        self.date_to.grid(row=0, column=3, sticky="ew")

        # ── Buttons ────────────────────────────────────────────────
        btn_frame = ctk.CTkFrame(top, fg_color="transparent")
        btn_frame.grid(row=5, column=0, columnspan=3, padx=10, pady=(5,12))

        ctk.CTkButton(
            btn_frame, text="👁  Preview", width=120,
            fg_color="#5E81F4", hover_color="#4a6bc4",
            command=self._update_preview
        ).grid(row=0, column=0, padx=8)

        ctk.CTkButton(
            btn_frame, text="💾  Export File", width=140,
            fg_color="#26C281", hover_color="#1ea86d",
            command=self._export
        ).grid(row=0, column=1, padx=8)

        self.status_lbl = ctk.CTkLabel(top, text="", text_color="gray",
                                       font=ctk.CTkFont(size=12))
        self.status_lbl.grid(row=6, column=0, columnspan=3, pady=(0,8))

    def _build_preview(self):
        ctk.CTkLabel(self.container, text="Preview",
                     font=ctk.CTkFont(size=13, weight="bold")
                     ).grid(row=1, column=0, padx=15, pady=(0,4), sticky="w")

        self.preview = ctk.CTkTextbox(self.container, font=ctk.CTkFont(family="Courier", size=11))
        self.preview.grid(row=2, column=0, sticky="nsew", padx=10, pady=(0,10))
        self.container.grid_rowconfigure(2, weight=1)

    # ── Daten holen ───────────────────────────────────────────────
    def _get_data(self):
        exp_type = self.export_type.get()
        date_f   = self.date_from.get().strip() or "1900-01-01"
        date_t   = self.date_to.get().strip()   or datetime.today().strftime("%Y-%m-%d")

        if exp_type == "transactions":
            return self.db.fetchall(
                """SELECT t.date, t.title, c.name as category, t.type,
                          t.amount, t.is_recurring, t.recurring_interval, t.note
                   FROM transactions t
                   LEFT JOIN categories c ON t.category_id = c.id
                   WHERE t.date BETWEEN ? AND ?
                   ORDER BY t.date DESC""",
                (date_f, date_t)
            )
        elif exp_type == "stocks":
            return self.db.fetchall(
                "SELECT ticker, name, quantity, buy_price, current_price, buy_date, source FROM stocks ORDER BY name"
            )
        elif exp_type == "summary":
            rows = self.db.fetchall(
                """SELECT t.type, c.name as category, SUM(t.amount) as total, COUNT(*) as count
                   FROM transactions t
                   LEFT JOIN categories c ON t.category_id = c.id
                   WHERE t.date BETWEEN ? AND ?
                   GROUP BY t.type, c.name
                   ORDER BY t.type, total DESC""",
                (date_f, date_t)
            )
            return rows
        return []

    # ── Format ────────────────────────────────────────────────────
    def _to_csv(self, rows) -> str:
        if not rows:
            return "No data found."
        keys = rows[0].keys()
        lines = [",".join(keys)]
        for row in rows:
            vals = []
            for k in keys:
                v = str(row[k] or "").replace('"', '""')
                if "," in v or '"' in v:
                    v = f'"{v}"'
                vals.append(v)
            lines.append(",".join(vals))
        return "\n".join(lines)

    def _to_json(self, rows) -> str:
        import json
        data = [dict(r) for r in rows]
        return json.dumps(data, indent=2, ensure_ascii=False)

    def _format(self, rows) -> str:
        fmt = self.export_format.get()
        return self._to_csv(rows) if fmt == "csv" else self._to_json(rows)

    def _file_ext(self) -> str:
        return ".csv" if self.export_format.get() == "csv" else ".json"

    # ── Aktionen ──────────────────────────────────────────────────
    def _update_preview(self):
        try:
            rows    = self._get_data()
            content = self._format(rows)
            # Nur erste 50 Zeilen anzeigen
            lines   = content.split("\n")
            preview = "\n".join(lines[:50])
            if len(lines) > 50:
                preview += f"\n\n... and {len(lines)-50} more rows"
            self.preview.delete("1.0", "end")
            self.preview.insert("1.0", preview)
            self.status_lbl.configure(
                text=f"{len(rows)} records ready for export.", text_color="gray"
            )
        except Exception as e:
            self.status_lbl.configure(text=f"Error: {e}", text_color="#E74C3C")

    def _export(self):
        try:
            rows = self._get_data()
            if not rows:
                self.status_lbl.configure(text="No data to export.", text_color="#F39C12")
                return

            exp_type = self.export_type.get()
            default  = f"{exp_type}_{datetime.today().strftime('%Y%m%d')}{self._file_ext()}"
            ext      = self._file_ext()
            ftypes   = [("CSV files","*.csv")] if ext==".csv" else [("JSON files","*.json")]

            filepath = filedialog.asksaveasfilename(
                defaultextension=ext,
                initialfile=default,
                filetypes=ftypes,
                title="Save Export"
            )
            if not filepath:
                return

            content = self._format(rows)
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)

            self.status_lbl.configure(
                text=f"✅ Exported {len(rows)} records to {filepath.split('/')[-1]}",
                text_color="#26C281"
            )
        except Exception as e:
            self.status_lbl.configure(text=f"Error: {e}", text_color="#E74C3C")

    def on_show(self):
        self._update_preview()
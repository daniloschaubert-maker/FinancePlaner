import customtkinter as ctk
from tkinter import filedialog
from ui.base_page import BasePage
from services.pdf_parser import PDFParser


class ImportPage(BasePage):
    def setup_ui(self):
        ctk.CTkLabel(
            self,
            text="PDF Import",
            font=ctk.CTkFont(size=26, weight="bold")
        ).grid(row=0, column=0, padx=10, pady=(0, 10), sticky="w")

        self.container = ctk.CTkFrame(self)
        self.container.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        self.container.grid_columnconfigure(0, weight=1)
        self.container.grid_rowconfigure(1, weight=1)

        self._build_upload_area()
        self._build_result_area()

    def _build_upload_area(self):
        upload = ctk.CTkFrame(self.container)
        upload.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        upload.grid_columnconfigure(0, weight=1)
        upload.grid_columnconfigure(1, weight=1)

        ctk.CTkButton(
            upload,
            text="📄  Sparkasse PDF importieren",
            height=45,
            fg_color="#2980B9",
            hover_color="#2471a3",
            font=ctk.CTkFont(size=14, weight="bold"),
            command=lambda: self._import_pdf("sparkasse")
        ).grid(row=0, column=0, padx=15, pady=15, sticky="ew")

        ctk.CTkButton(
            upload,
            text="📄  Trade Republic PDF importieren",
            height=45,
            fg_color="#5E81F4",
            hover_color="#4a6bc4",
            font=ctk.CTkFont(size=14, weight="bold"),
            command=lambda: self._import_pdf("trade_republic")
        ).grid(row=0, column=1, padx=15, pady=15, sticky="ew")

        self.status_label = ctk.CTkLabel(
            upload,
            text="Noch keine Datei importiert.",
            text_color="gray",
            font=ctk.CTkFont(size=13)
        )
        self.status_label.grid(row=1, column=0, columnspan=2, pady=(0, 10))

    def _build_result_area(self):
        self.result_frame = ctk.CTkScrollableFrame(self.container)
        self.result_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.result_frame.grid_columnconfigure(0, weight=1)

    # ─────────────────────────────────────────────
    # IMPORT ENTRY POINT
    # ─────────────────────────────────────────────
    def _import_pdf(self, expected_type: str):
        filepath = filedialog.askopenfilename(
            title="PDF auswählen",
            filetypes=[("PDF Dateien", "*.pdf *.PDF")]
        )
        if not filepath:
            return

        # Bestätigungs-Dialog
        import os
        filename = os.path.basename(filepath)
        if not self._confirm_import(filename, expected_type):
            return

        self.status_label.configure(text="⏳ PDF wird verarbeitet...", text_color="orange")
        self.update()

        try:
            result = PDFParser.parse(filepath)

            if "error" in result:
                self.status_label.configure(
                    text=f"❌ {result['error']}", text_color="#E74C3C"
                )
                return

            if result["type"] != expected_type:
                type_names = {"sparkasse": "Sparkasse", "trade_republic": "Trade Republic"}
                self.status_label.configure(
                    text=f"❌ Falsches PDF. Erwartet: {type_names.get(expected_type, expected_type)}",
                    text_color="#E74C3C"
                )
                return

            if result["type"] == "trade_republic":
                self._save_trade_republic(result)
            elif result["type"] == "sparkasse":
                self._save_sparkasse(result)

        except Exception as e:
            self.status_label.configure(
                text=f"❌ Fehler: {e}", text_color="#E74C3C"
            )

    # ─────────────────────────────────────────────
    # TRADE REPUBLIC SPEICHERN
    # ─────────────────────────────────────────────
    def _save_trade_republic(self, result: dict):
        stats = {
            "stocks_saved": 0,
            "stocks_skipped": [],
            "tx_saved": 0,
            "tx_skipped": 0,
            "interest_saved": False,
        }

        # 1) Cash-Konto speichern / aktualisieren
        if result.get("cash_balance") is not None:
            existing = self.db.fetchone("SELECT id FROM cash_account LIMIT 1")
            if existing:
                self.db.execute(
                    """UPDATE cash_account
                       SET balance = ?, interest = ?, last_updated = datetime('now')
                       WHERE id = ?""",
                    (result["cash_balance"], result.get("total_interest", 0.0), existing["id"])
                )
            else:
                self.db.execute(
                    "INSERT INTO cash_account (balance, interest) VALUES (?, ?)",
                    (result["cash_balance"], result.get("total_interest", 0.0))
                )

        # 2) Aktien speichern (INSERT OR REPLACE — überschreibt bei gleichem Ticker)
        for isin, stock in result.get("stocks", {}).items():
            ticker = stock.get("ticker")
            if not ticker:
                stats["stocks_skipped"].append(stock["name"])
                continue
            try:
                self.db.execute(
                    """INSERT OR REPLACE INTO stocks
                       (ticker, name, quantity, buy_price, source)
                       VALUES (?, ?, ?, ?, 'trade_republic')""",
                    (
                        ticker,
                        stock["name"],
                        stock["total_quantity"],
                        stock["avg_buy_price"],
                    )
                )
                stats["stocks_saved"] += 1
            except Exception:
                stats["stocks_skipped"].append(stock["name"])

        # 3) Zinsen als einmalige Einnahme-Transaktion speichern
        total_interest = result.get("total_interest", 0.0)
        if total_interest > 0:
            # Nur speichern wenn noch nicht vorhanden (note = 'TR Zinsen Import')
            existing_interest = self.db.fetchone(
                "SELECT id FROM transactions WHERE note = 'TR Zinsen Import' LIMIT 1"
            )
            if not existing_interest:
                cat = self.db.fetchone(
                    "SELECT id FROM categories WHERE name = 'Investment' LIMIT 1"
                )
                cat_id = cat["id"] if cat else None
                self.db.execute(
                    """INSERT INTO transactions
                       (title, amount, type, category_id, date, note)
                       VALUES (?, ?, 'income', ?, date('now'), 'TR Zinsen Import')""",
                    ("Trade Republic Zinsen (gesamt)", total_interest, cat_id)
                )
                stats["interest_saved"] = True

        # 4) Alle Einzeltransaktionen aus dem Auszug speichern
        # Duplikate vermeiden: gleicher Titel + Datum + Betrag → überspringen
        for tx in result.get("transactions", []):
            try:
                existing = self.db.fetchone(
                    """SELECT id FROM transactions
                       WHERE date = ? AND amount = ? AND title = ?""",
                    (tx["date"], tx["amount"], tx["title"])
                )
                if existing:
                    stats["tx_skipped"] += 1
                    continue

                cat = self.db.fetchone(
                    "SELECT id FROM categories WHERE name = ? LIMIT 1",
                    (tx.get("category", "Other Expense"),)
                )
                # Fallback: passende Kategorie nach Typ
                if not cat:
                    cat = self.db.fetchone(
                        "SELECT id FROM categories WHERE type = ? LIMIT 1",
                        (tx["type"],)
                    )
                cat_id = cat["id"] if cat else None

                self.db.execute(
                    """INSERT INTO transactions
                       (title, amount, type, category_id, date, note)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (
                        tx["title"],
                        tx["amount"],
                        tx["type"],
                        cat_id,
                        tx["date"],
                        tx.get("note", "Trade Republic Import"),
                    )
                )
                stats["tx_saved"] += 1
            except Exception:
                stats["tx_skipped"] += 1

        # Status-Meldung
        status = (
            f"✅ Trade Republic importiert: "
            f"Cash €{result.get('cash_balance', 0):.2f} | "
            f"Zinsen €{result.get('total_interest', 0):.2f} | "
            f"Aktien: {stats['stocks_saved']} | "
            f"Buchungen: {stats['tx_saved']} neu"
        )
        if stats["stocks_skipped"]:
            status += f" | ⚠️ Kein Ticker: {', '.join(stats['stocks_skipped'])}"
        if stats["tx_skipped"]:
            status += f" | {stats['tx_skipped']} bereits vorhanden"

        self.status_label.configure(text=status, text_color="#26C281")
        self._display_tr_summary(result, stats)

    # ─────────────────────────────────────────────
    # SPARKASSE SPEICHERN
    # ─────────────────────────────────────────────
    def _save_sparkasse(self, result: dict):
        saved = 0
        skipped = 0

        for tx in result.get("transactions", []):
            try:
                # Duplikat-Check: gleicher Titel + Datum + Betrag
                existing = self.db.fetchone(
                    """SELECT id FROM transactions
                       WHERE date = ? AND amount = ? AND title = ?""",
                    (tx["date"], tx["amount"], tx["title"])
                )
                if existing:
                    skipped += 1
                    continue

                cat = self.db.fetchone(
                    "SELECT id FROM categories WHERE name = ? LIMIT 1",
                    (tx.get("category", "Other Expense"),)
                )
                if not cat:
                    cat = self.db.fetchone(
                        "SELECT id FROM categories WHERE type = ? LIMIT 1",
                        (tx["type"],)
                    )
                cat_id = cat["id"] if cat else None

                self.db.execute(
                    """INSERT INTO transactions
                       (title, amount, type, category_id, date, note)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (
                        tx["title"],
                        tx["amount"],
                        tx["type"],
                        cat_id,
                        tx["date"],
                        tx.get("note", "Sparkasse Import"),
                    )
                )
                saved += 1
            except Exception:
                skipped += 1

        status = (
            f"✅ Sparkasse importiert: {saved} Buchungen gespeichert"
            + (f", {skipped} bereits vorhanden" if skipped else "")
        )
        self.status_label.configure(text=status, text_color="#26C281")
        self._display_sparkasse_summary(result, saved, skipped)

    # ─────────────────────────────────────────────
    # ERGEBNIS-ANZEIGE
    # ─────────────────────────────────────────────
    def _clear_result(self):
        for widget in self.result_frame.winfo_children():
            widget.destroy()

    def _add_result_label(self, row: int, text: str, bold=False, color=None):
        kwargs = {"text": text, "anchor": "w"}
        if bold:
            kwargs["font"] = ctk.CTkFont(size=13, weight="bold")
        if color:
            kwargs["text_color"] = color
        ctk.CTkLabel(self.result_frame, **kwargs).grid(
            row=row, column=0, padx=15, pady=2, sticky="w"
        )

    def _display_tr_summary(self, result: dict, stats: dict):
        self._clear_result()
        row = 0

        self._add_result_label(row, "Import-Zusammenfassung — Trade Republic", bold=True)
        row += 1
        self._add_result_label(row, "─" * 60, color="gray")
        row += 1

        # Konto-Übersicht
        self._add_result_label(row, "💰  Kontostand", bold=True)
        row += 1
        self._add_result_label(row, f"   Cash-Konto: €{result.get('cash_balance', 0):.2f}")
        row += 1
        self._add_result_label(row, f"   Zinsen (gesamt): €{result.get('total_interest', 0):.2f}")
        row += 1

        # Aktien
        self._add_result_label(row, "📈  Aktien / ETFs", bold=True)
        row += 1
        for isin, s in result.get("stocks", {}).items():
            ticker = s.get("ticker") or "⚠️ kein Ticker"
            color = None if s.get("ticker") else "#F39C12"
            self._add_result_label(
                row,
                f"   {s['name'][:40]}  |  {s['total_quantity']:.4f} Stk  |  "
                f"Ø €{s['avg_buy_price']:.2f}  |  Ticker: {ticker}",
                color=color
            )
            row += 1

        if stats["stocks_skipped"]:
            self._add_result_label(
                row, "⚠️  Kein Ticker bekannt (manuell nachtragen):", bold=True, color="#F39C12"
            )
            row += 1
            for name in stats["stocks_skipped"]:
                self._add_result_label(row, f"   • {name}", color="#F39C12")
                row += 1

        # Buchungen
        self._add_result_label(row, "📋  Buchungen", bold=True)
        row += 1
        self._add_result_label(row, f"   {stats['tx_saved']} neu gespeichert, {stats['tx_skipped']} bereits vorhanden")
        row += 1

        # Letzte 10 Transaktionen
        self._add_result_label(row, "   Letzte importierte Buchungen:", color="gray")
        row += 1
        recent = [t for t in result.get("transactions", [])][-10:]
        for t in reversed(recent):
            sign = "+" if t["type"] == "income" else "-"
            color = "#26C281" if t["type"] == "income" else "#E74C3C"
            self._add_result_label(
                row,
                f"   {t['date']}  {sign}€{t['amount']:.2f}  {t['title'][:55]}",
                color=color
            )
            row += 1

    def _display_sparkasse_summary(self, result: dict, saved: int, skipped: int):
        self._clear_result()
        row = 0

        self._add_result_label(row, "Import-Zusammenfassung — Sparkasse", bold=True)
        row += 1
        self._add_result_label(row, "─" * 60, color="gray")
        row += 1

        if result.get("opening_balance") is not None:
            self._add_result_label(row, f"Anfangssaldo: €{result['opening_balance']:.2f}")
            row += 1
        if result.get("closing_balance") is not None:
            self._add_result_label(row, f"Endsaldo:     €{result['closing_balance']:.2f}")
            row += 1

        self._add_result_label(row, f"✅  {saved} Buchungen gespeichert, {skipped} übersprungen")
        row += 1
        self._add_result_label(row, "")
        row += 1

        self._add_result_label(row, "Importierte Buchungen:", bold=True)
        row += 1
        for t in result.get("transactions", []):
            sign = "+" if t["type"] == "income" else "-"
            color = "#26C281" if t["type"] == "income" else "#E74C3C"
            self._add_result_label(
                row,
                f"   {t['date']}  {sign}€{t['amount']:.2f}  {t['category']:15}  {t['title'][:50]}",
                color=color
            )
            row += 1

    def _confirm_import(self, filename: str, expected_type: str) -> bool:
        type_names = {"sparkasse": "Sparkasse", "trade_republic": "Trade Republic"}
        type_name = type_names.get(expected_type, expected_type)
        dialog = ctk.CTkToplevel(self)
        dialog.title("Import bestätigen")
        dialog.geometry("440x180")
        dialog.grab_set()
        dialog.lift()
        dialog.focus_force()

        ctk.CTkLabel(
            dialog,
            text=f"Datei importieren?",
            font=ctk.CTkFont(size=15, weight="bold")
        ).pack(pady=(20, 5))
        ctk.CTkLabel(
            dialog,
            text=f"{filename}",
            font=ctk.CTkFont(size=12),
            text_color="gray"
        ).pack(pady=(0, 5))
        ctk.CTkLabel(
            dialog,
            text=f"Bank: {type_name}",
            font=ctk.CTkFont(size=12)
        ).pack(pady=(0, 15))

        result = [False]

        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.pack()

        def confirm():
            result[0] = True
            dialog.destroy()

        ctk.CTkButton(
            btn_frame, text="✅  Ja, importieren",
            fg_color="#26C281", hover_color="#1ea86d",
            width=160, command=confirm
        ).grid(row=0, column=0, padx=10)

        ctk.CTkButton(
            btn_frame, text="❌  Abbrechen",
            fg_color="#E74C3C", hover_color="#c0392b",
            width=130, command=dialog.destroy
        ).grid(row=0, column=1, padx=10)

        dialog.wait_window()
        return result[0]

    def on_show(self):
        pass
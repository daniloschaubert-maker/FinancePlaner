from ui.base_page import BasePage


class BudgetPage(BasePage):
    def setup_ui(self):
        pass

    def on_show(self):
        pass

import customtkinter as ctk
from tkinter import ttk
from datetime import datetime
from ui.base_page import BasePage


class BudgetPage(BasePage):
    def setup_ui(self):
        ctk.CTkLabel(
            self,
            text="Budget",
            font=ctk.CTkFont(size=26, weight="bold")
        ).grid(row=0, column=0, padx=10, pady=(0, 10), sticky="w")

        self.container = ctk.CTkFrame(self)
        self.container.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        self.container.grid_columnconfigure(1, weight=1)
        self.container.grid_rowconfigure(0, weight=1)

        self._build_form()
        self._build_overview()

    def _build_form(self):
        form = ctk.CTkFrame(self.container, width=280)
        form.grid(row=0, column=0, sticky="nsew", padx=(10, 5), pady=10)
        form.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            form,
            text="Add Budget",
            font=ctk.CTkFont(size=16, weight="bold")
        ).grid(row=0, column=0, padx=15, pady=(15, 10))

        # Category
        ctk.CTkLabel(form, text="Category (Expense)").grid(row=1, column=0, padx=15, sticky="w")
        self.category_var = ctk.StringVar()
        self.category_dropdown = ctk.CTkOptionMenu(form, variable=self.category_var)
        self.category_dropdown.grid(row=2, column=0, padx=15, pady=(0, 10), sticky="ew")

        # Amount
        ctk.CTkLabel(form, text="Monthly Budget (€)").grid(row=3, column=0, padx=15, sticky="w")
        self.amount_entry = ctk.CTkEntry(form, placeholder_text="0.00")
        self.amount_entry.grid(row=4, column=0, padx=15, pady=(0, 10), sticky="ew")

        # Month
        ctk.CTkLabel(form, text="Month").grid(row=5, column=0, padx=15, sticky="w")
        months = ["January", "February", "March", "April", "May", "June",
                  "July", "August", "September", "October", "November", "December"]
        self.month_var = ctk.StringVar(value=months[datetime.now().month - 1])
        ctk.CTkOptionMenu(
            form,
            values=months,
            variable=self.month_var
        ).grid(row=6, column=0, padx=15, pady=(0, 10), sticky="ew")

        # Year
        ctk.CTkLabel(form, text="Year").grid(row=7, column=0, padx=15, sticky="w")
        years = [str(y) for y in range(datetime.now().year - 3, datetime.now().year + 5)]
        self.year_var = ctk.StringVar(value=str(datetime.now().year))
        ctk.CTkOptionMenu(
            form,
            values=years,
            variable=self.year_var
        ).grid(row=8, column=0, padx=15, pady=(0, 10), sticky="ew")

        # Alert threshold
        ctk.CTkLabel(form, text="Alert at (%)").grid(row=9, column=0, padx=15, sticky="w")
        self.threshold_entry = ctk.CTkEntry(form, placeholder_text="80")
        self.threshold_entry.insert(0, "80")
        self.threshold_entry.grid(row=10, column=0, padx=15, pady=(0, 10), sticky="ew")

        # Alert email
        ctk.CTkLabel(form, text="Alert Email").grid(row=11, column=0, padx=15, sticky="w")
        self.email_entry = ctk.CTkEntry(form, placeholder_text="your@email.com")
        self.email_entry.grid(row=12, column=0, padx=15, pady=(0, 10), sticky="ew")

        ctk.CTkButton(
            form,
            text="Save Budget",
            fg_color="#26C281",
            hover_color="#1ea86d",
            command=self._save_budget
        ).grid(row=13, column=0, padx=15, pady=(10, 5), sticky="ew")

        ctk.CTkButton(
            form,
            text="Delete Selected",
            fg_color="#E74C3C",
            hover_color="#c0392b",
            command=self._delete_budget
        ).grid(row=14, column=0, padx=15, pady=(0, 15), sticky="ew")

    def _build_overview(self):
        right = ctk.CTkFrame(self.container)
        right.grid(row=0, column=1, sticky="nsew", padx=(5, 10), pady=10)
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)

        # Month selector
        top = ctk.CTkFrame(right, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        top.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(top, text="View Month:").grid(row=0, column=0, padx=(0, 10))
        months = ["January", "February", "March", "April", "May", "June",
                  "July", "August", "September", "October", "November", "December"]
        self.view_month_var = ctk.StringVar(value=months[datetime.now().month - 1])
        ctk.CTkOptionMenu(
            top,
            values=months,
            variable=self.view_month_var,
            command=lambda e: self._load_budgets()
        ).grid(row=0, column=1, sticky="w")

        self.view_year_var = ctk.StringVar(value=str(datetime.now().year))
        ctk.CTkOptionMenu(
            top,
            values=[str(y) for y in range(datetime.now().year - 3, datetime.now().year + 5)],
            variable=self.view_year_var,
            command=lambda e: self._load_budgets()
        ).grid(row=0, column=2, padx=10, sticky="w")

        # Treeview
        columns = ("id", "category", "budget", "spent", "remaining", "percent")
        self.tree = ttk.Treeview(right, columns=columns, show="headings", height=20)

        headers = {
            "id": ("ID", 40),
            "category": ("Category", 150),
            "budget": ("Budget (€)", 100),
            "spent": ("Spent (€)", 100),
            "remaining": ("Remaining (€)", 120),
            "percent": ("Used %", 80),
        }

        for col, (heading, width) in headers.items():
            self.tree.heading(col, text=heading)
            self.tree.column(col, width=width, anchor="center")

        self.tree.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))

        scrollbar = ctk.CTkScrollbar(right, command=self.tree.yview)
        scrollbar.grid(row=1, column=1, sticky="ns", pady=(0, 10))
        self.tree.configure(yscrollcommand=scrollbar.set)

    def _load_categories(self):
        try:
            rows = self.db.fetchall(
                "SELECT name FROM categories WHERE type = 'expense' ORDER BY name"
            )
            names = [r["name"] for r in rows]
            self.category_dropdown.configure(values=names)
            if names:
                self.category_var.set(names[0])
        except Exception as e:
            self.show_error(str(e))

    def _load_budgets(self):
        try:
            months = ["January", "February", "March", "April", "May", "June",
                      "July", "August", "September", "October", "November", "December"]
            month_num = months.index(self.view_month_var.get()) + 1
            year_num = int(self.view_year_var.get())

            rows = self.db.fetchall("""
                SELECT b.id, c.name as category, b.amount as budget,
                       b.alert_threshold, b.alert_email,
                       COALESCE(SUM(t.amount), 0) as spent
                FROM budgets b
                JOIN categories c ON b.category_id = c.id
                LEFT JOIN transactions t ON t.category_id = b.category_id
                    AND t.type = 'expense'
                    AND strftime('%m', t.date) = ?
                    AND strftime('%Y', t.date) = ?
                WHERE b.month = ? AND b.year = ?
                GROUP BY b.id
            """, (f"{month_num:02d}", str(year_num), month_num, year_num))

            self.tree.delete(*self.tree.get_children())
            for row in rows:
                spent = row["spent"]
                budget = row["budget"]
                remaining = budget - spent
                percent = (spent / budget * 100) if budget > 0 else 0

                self.tree.insert("", "end", values=(
                    row["id"],
                    row["category"],
                    f"{budget:.2f}",
                    f"{spent:.2f}",
                    f"{remaining:.2f}",
                    f"{percent:.1f}%"
                ))

                # Check alert
                if percent >= row["alert_threshold"] and row["alert_email"]:
                    self._send_alert(row["category"], percent, row["alert_email"])

        except Exception as e:
            self.show_error(str(e))

    def _save_budget(self):
        try:
            months = ["January", "February", "March", "April", "May", "June",
                      "July", "August", "September", "October", "November", "December"]
            category_name = self.category_var.get()
            amount_str = self.amount_entry.get().strip()
            month_num = months.index(self.month_var.get()) + 1
            year_num = int(self.year_var.get())
            threshold = float(self.threshold_entry.get().strip() or 80)
            email = self.email_entry.get().strip()

            if not amount_str:
                self.show_error("Please enter a budget amount.")
                return

            amount = float(amount_str)
            if amount <= 0:
                self.show_error("Amount must be greater than 0.")
                return

            category = self.db.fetchone(
                "SELECT id FROM categories WHERE name = ?", (category_name,)
            )
            if not category:
                self.show_error("Category not found.")
                return

            existing = self.db.fetchone(
                "SELECT id FROM budgets WHERE category_id = ? AND month = ? AND year = ?",
                (category["id"], month_num, year_num)
            )

            if existing:
                self.db.execute(
                    """UPDATE budgets SET amount = ?, alert_threshold = ?, alert_email = ?
                       WHERE id = ?""",
                    (amount, threshold, email, existing["id"])
                )
            else:
                self.db.execute(
                    """INSERT INTO budgets (category_id, amount, month, year, alert_threshold, alert_email)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (category["id"], amount, month_num, year_num, threshold, email)
                )

            self.amount_entry.delete(0, "end")
            self.email_entry.delete(0, "end")
            self._load_budgets()

        except ValueError:
            self.show_error("Invalid amount or threshold.")
        except Exception as e:
            self.show_error(str(e))

    def _delete_budget(self):
        selected = self.tree.selection()
        if not selected:
            self.show_error("Please select a budget to delete.")
            return
        try:
            for item in selected:
                b_id = self.tree.item(item)["values"][0]
                self.db.execute("DELETE FROM budgets WHERE id = ?", (b_id,))
            self._load_budgets()
        except Exception as e:
            self.show_error(str(e))

    def _send_alert(self, category: str, percent: float, email: str):
        try:
            from services.email_service import EmailService
            EmailService.send_budget_alert(category, percent, email)
        except Exception:
            pass

    def on_show(self):
        self._load_categories()
        self._load_budgets()
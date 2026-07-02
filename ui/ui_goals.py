from ui.base_page import BasePage


class GoalsPage(BasePage):
    def setup_ui(self):
        pass

    def on_show(self):
        pass

import customtkinter as ctk
from tkinter import ttk
from ui.base_page import BasePage


class GoalsPage(BasePage):
    def setup_ui(self):
        ctk.CTkLabel(
            self,
            text="Saving Goals",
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
            text="Add Goal",
            font=ctk.CTkFont(size=16, weight="bold")
        ).grid(row=0, column=0, padx=15, pady=(15, 10))

        # Title
        ctk.CTkLabel(form, text="Goal Title").grid(row=1, column=0, padx=15, sticky="w")
        self.title_entry = ctk.CTkEntry(form, placeholder_text="e.g. Vacation Fund")
        self.title_entry.grid(row=2, column=0, padx=15, pady=(0, 10), sticky="ew")

        # Target amount
        ctk.CTkLabel(form, text="Target Amount (€)").grid(row=3, column=0, padx=15, sticky="w")
        self.target_entry = ctk.CTkEntry(form, placeholder_text="0.00")
        self.target_entry.grid(row=4, column=0, padx=15, pady=(0, 10), sticky="ew")

        # Current amount
        ctk.CTkLabel(form, text="Already Saved (€)").grid(row=5, column=0, padx=15, sticky="w")
        self.current_entry = ctk.CTkEntry(form, placeholder_text="0.00")
        self.current_entry.grid(row=6, column=0, padx=15, pady=(0, 10), sticky="ew")

        # Deadline
        ctk.CTkLabel(form, text="Deadline (YYYY-MM-DD)").grid(row=7, column=0, padx=15, sticky="w")
        self.deadline_entry = ctk.CTkEntry(form, placeholder_text="optional")
        self.deadline_entry.grid(row=8, column=0, padx=15, pady=(0, 10), sticky="ew")

        # Color
        ctk.CTkLabel(form, text="Color").grid(row=9, column=0, padx=15, sticky="w")
        self.color_var = ctk.StringVar(value="#5E81F4")
        colors = ["#5E81F4", "#26C281", "#E74C3C", "#F39C12", "#9B59B6", "#1ABC9C"]
        ctk.CTkOptionMenu(
            form,
            values=colors,
            variable=self.color_var
        ).grid(row=10, column=0, padx=15, pady=(0, 10), sticky="ew")

        ctk.CTkButton(
            form,
            text="Add Goal",
            fg_color="#26C281",
            hover_color="#1ea86d",
            command=self._add_goal
        ).grid(row=11, column=0, padx=15, pady=(10, 5), sticky="ew")

        # Add money to goal
        ctk.CTkLabel(
            form,
            text="Add Money to Selected Goal",
            font=ctk.CTkFont(size=13, weight="bold")
        ).grid(row=12, column=0, padx=15, pady=(20, 5))

        self.add_amount_entry = ctk.CTkEntry(form, placeholder_text="Amount to add (€)")
        self.add_amount_entry.grid(row=13, column=0, padx=15, pady=(0, 10), sticky="ew")

        ctk.CTkButton(
            form,
            text="Add Money",
            fg_color="#5E81F4",
            hover_color="#4a6bc4",
            command=self._add_money
        ).grid(row=14, column=0, padx=15, pady=(0, 5), sticky="ew")

        ctk.CTkButton(
            form,
            text="Delete Selected",
            fg_color="#E74C3C",
            hover_color="#c0392b",
            command=self._delete_goal
        ).grid(row=15, column=0, padx=15, pady=(0, 15), sticky="ew")

    def _build_overview(self):
        right = ctk.CTkFrame(self.container)
        right.grid(row=0, column=1, sticky="nsew", padx=(5, 10), pady=10)
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            right,
            text="Your Saving Goals",
            font=ctk.CTkFont(size=16, weight="bold")
        ).grid(row=0, column=0, padx=15, pady=(15, 10), sticky="w")

        columns = ("id", "title", "target", "saved", "remaining", "percent", "deadline")
        self.tree = ttk.Treeview(right, columns=columns, show="headings", height=20)

        headers = {
            "id": ("ID", 40),
            "title": ("Goal", 180),
            "target": ("Target (€)", 100),
            "saved": ("Saved (€)", 100),
            "remaining": ("Remaining (€)", 120),
            "percent": ("Progress", 80),
            "deadline": ("Deadline", 100),
        }

        for col, (heading, width) in headers.items():
            self.tree.heading(col, text=heading)
            self.tree.column(col, width=width, anchor="center")

        self.tree.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))

        scrollbar = ctk.CTkScrollbar(right, command=self.tree.yview)
        scrollbar.grid(row=1, column=1, sticky="ns", pady=(0, 10))
        self.tree.configure(yscrollcommand=scrollbar.set)

    def _load_goals(self):
        try:
            rows = self.db.fetchall("SELECT * FROM saving_goals ORDER BY created_at DESC")
            self.tree.delete(*self.tree.get_children())
            for row in rows:
                target = row["target_amount"]
                saved = row["current_amount"]
                remaining = target - saved
                percent = (saved / target * 100) if target > 0 else 0
                self.tree.insert("", "end", values=(
                    row["id"],
                    row["title"],
                    f"{target:.2f}",
                    f"{saved:.2f}",
                    f"{remaining:.2f}",
                    f"{percent:.1f}%",
                    row["deadline"] or "-"
                ))
        except Exception as e:
            self.show_error(str(e))

    def _add_goal(self):
        try:
            title = self.title_entry.get().strip()
            target_str = self.target_entry.get().strip()
            current_str = self.current_entry.get().strip()
            deadline = self.deadline_entry.get().strip() or None
            color = self.color_var.get()

            if not title:
                self.show_error("Please enter a goal title.")
                return
            if not target_str:
                self.show_error("Please enter a target amount.")
                return

            target = float(target_str)
            current = float(current_str) if current_str else 0.0

            if target <= 0:
                self.show_error("Target amount must be greater than 0.")
                return

            self.db.execute(
                """INSERT INTO saving_goals (title, target_amount, current_amount, deadline, color)
                   VALUES (?, ?, ?, ?, ?)""",
                (title, target, current, deadline, color)
            )

            self.title_entry.delete(0, "end")
            self.target_entry.delete(0, "end")
            self.current_entry.delete(0, "end")
            self.deadline_entry.delete(0, "end")
            self._load_goals()

        except ValueError:
            self.show_error("Invalid amount. Please enter a number.")
        except Exception as e:
            self.show_error(str(e))

    def _add_money(self):
        selected = self.tree.selection()
        if not selected:
            self.show_error("Please select a goal first.")
            return
        try:
            amount_str = self.add_amount_entry.get().strip()
            if not amount_str:
                self.show_error("Please enter an amount to add.")
                return

            amount = float(amount_str)
            if amount <= 0:
                self.show_error("Amount must be greater than 0.")
                return

            goal_id = self.tree.item(selected[0])["values"][0]
            self.db.execute(
                "UPDATE saving_goals SET current_amount = current_amount + ? WHERE id = ?",
                (amount, goal_id)
            )
            self.add_amount_entry.delete(0, "end")
            self._load_goals()

        except ValueError:
            self.show_error("Invalid amount.")
        except Exception as e:
            self.show_error(str(e))

    def _delete_goal(self):
        selected = self.tree.selection()
        if not selected:
            self.show_error("Please select a goal to delete.")
            return
        try:
            for item in selected:
                goal_id = self.tree.item(item)["values"][0]
                self.db.execute("DELETE FROM saving_goals WHERE id = ?", (goal_id,))
            self._load_goals()
        except Exception as e:
            self.show_error(str(e))

    def on_show(self):
        self._load_goals()
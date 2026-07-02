import customtkinter as ctk
from database.database import Database


class BasePage(ctk.CTkFrame):
    def __init__(self, parent, db: Database):
        super().__init__(parent, corner_radius=0, fg_color="transparent")
        self.db = db
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.setup_ui()

    def setup_ui(self):
        """Override this method in each page to build the UI."""
        pass

    def on_show(self):
        """Called every time the page becomes visible. Override to refresh data."""
        pass

    def show_error(self, message: str):
        """Display an error dialog."""
        dialog = ctk.CTkToplevel(self)
        dialog.title("Error")
        dialog.geometry("400x150")
        dialog.grab_set()
        ctk.CTkLabel(
            dialog,
            text=message,
            font=ctk.CTkFont(size=14),
            wraplength=360
        ).pack(pady=30, padx=20)
        ctk.CTkButton(dialog, text="OK", command=dialog.destroy).pack(pady=5)

    def show_success(self, message: str):
        """Display a success dialog."""
        dialog = ctk.CTkToplevel(self)
        dialog.title("Success")
        dialog.geometry("400x150")
        dialog.grab_set()
        ctk.CTkLabel(
            dialog,
            text=message,
            font=ctk.CTkFont(size=14),
            text_color="#26C281",
            wraplength=360
        ).pack(pady=30, padx=20)
        ctk.CTkButton(dialog, text="OK", command=dialog.destroy).pack(pady=5)
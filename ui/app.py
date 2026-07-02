import customtkinter as ctk
from database.database import Database
from ui.base_page import BasePage


class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("FinancePlanner Pro")
        self.geometry("1280x800")
        self.minsize(1000, 650)

        self.db = Database()

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_content_area()

        self.pages: dict[str, BasePage] = {}
        self._register_pages()

        self.show_page("Dashboard")

    def _build_sidebar(self):
        self.sidebar = ctk.CTkFrame(self, width=220, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(12, weight=1)

        ctk.CTkLabel(
            self.sidebar,
            text="💰 FinancePlanner",
            font=ctk.CTkFont(size=18, weight="bold")
        ).grid(row=0, column=0, padx=20, pady=(25, 30))

        self.nav_buttons: dict[str, ctk.CTkButton] = {}
        nav_items = [
            ("Dashboard", "🏠"),
            ("Transactions", "💳"),
            ("Budget", "📊"),
            ("Goals", "🎯"),
            ("Stocks", "📈"),
            ("Reports", "📉"),
            ("Import", "📥"),
            ("Export", "📤"),
            ("Settings", "⚙️"),
        ]

        for i, (name, icon) in enumerate(nav_items):
            btn = ctk.CTkButton(
                self.sidebar,
                text=f"{icon}  {name}",
                anchor="w",
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                hover_color=("gray70", "gray30"),
                height=40,
                command=lambda n=name: self.show_page(n)
            )
            btn.grid(row=i + 1, column=0, padx=10, pady=3, sticky="ew")
            self.nav_buttons[name] = btn

        self.theme_switch = ctk.CTkSwitch(
            self.sidebar,
            text="Dark Mode",
            command=self._toggle_theme
        )
        self.theme_switch.grid(row=13, column=0, padx=20, pady=20, sticky="s")
        self.theme_switch.select()

    def _build_content_area(self):
        self.content_frame = ctk.CTkFrame(
            self, corner_radius=0, fg_color="transparent"
        )
        self.content_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        self.content_frame.grid_columnconfigure(0, weight=1)
        self.content_frame.grid_rowconfigure(0, weight=1)

    def _register_pages(self):
        from ui.ui_dashboard import DashboardPage
        from ui.ui_transactions import TransactionsPage
        from ui.ui_budget import BudgetPage
        from ui.ui_goals import GoalsPage
        from ui.ui_stocks import StocksPage
        from ui.ui_reports import ReportsPage
        from ui.ui_import import ImportPage
        from ui.ui_export import ExportPage
        from ui.ui_settings import SettingsPage

        page_classes = [
            ("Dashboard", DashboardPage),
            ("Transactions", TransactionsPage),
            ("Budget", BudgetPage),
            ("Goals", GoalsPage),
            ("Stocks", StocksPage),
            ("Reports", ReportsPage),
            ("Import", ImportPage),
            ("Export", ExportPage),
            ("Settings", SettingsPage),
        ]

        for name, cls in page_classes:
            self.pages[name] = cls(self.content_frame, self.db)

    def show_page(self, name: str):
        for page in self.pages.values():
            page.grid_remove()

        for btn_name, btn in self.nav_buttons.items():
            btn.configure(fg_color=("gray70", "gray30") if btn_name == name else "transparent")

        self.pages[name].grid(row=0, column=0, sticky="nsew")
        self.pages[name].on_show()

    def _toggle_theme(self):
        mode = "dark" if self.theme_switch.get() else "light"
        ctk.set_appearance_mode(mode)

    def run(self):
        self.protocol("WM_DELETE_WINDOW", self._on_closing)
        self.mainloop()

    def _on_closing(self):
        self.db.close()
        self.destroy()
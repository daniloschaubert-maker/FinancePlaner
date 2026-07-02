-- Categories Table
CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
    color TEXT DEFAULT '#5E81F4'
);

-- Transactions Table
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    amount REAL NOT NULL,
    type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
    category_id INTEGER,
    date TEXT NOT NULL,
    note TEXT,
    is_recurring INTEGER DEFAULT 0,
    recurring_interval TEXT CHECK(recurring_interval IN ('daily', 'weekly', 'monthly', 'yearly')),
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (category_id) REFERENCES categories(id)
);

-- Budgets Table
CREATE TABLE IF NOT EXISTS budgets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id INTEGER NOT NULL,
    amount REAL NOT NULL,
    month INTEGER NOT NULL,
    year INTEGER NOT NULL,
    alert_threshold REAL DEFAULT 80.0,
    alert_email TEXT,
    FOREIGN KEY (category_id) REFERENCES categories(id)
);

-- Saving Goals Table
CREATE TABLE IF NOT EXISTS saving_goals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    target_amount REAL NOT NULL,
    current_amount REAL DEFAULT 0.0,
    deadline TEXT,
    color TEXT DEFAULT '#5E81F4',
    created_at TEXT DEFAULT (datetime('now'))
);

-- Stocks Table (mit current_price für Live-Tracking)
CREATE TABLE IF NOT EXISTS stocks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    quantity REAL NOT NULL,
    buy_price REAL NOT NULL,
    buy_date TEXT,
    source TEXT DEFAULT 'manual',
    current_price REAL
);

-- Settings Table
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

-- Trade Republic Cash Account
CREATE TABLE IF NOT EXISTS cash_account (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    balance REAL DEFAULT 0.0,
    interest REAL DEFAULT 0.0,
    last_updated TEXT DEFAULT (datetime('now'))
);

-- Default Categories
INSERT OR IGNORE INTO categories (name, type, color) VALUES
    ('Salary', 'income', '#26C281'),
    ('Freelance', 'income', '#36D7B7'),
    ('Investment', 'income', '#5E81F4'),
    ('Other Income', 'income', '#8E44AD'),
    ('Rent', 'expense', '#E74C3C'),
    ('Groceries', 'expense', '#E67E22'),
    ('Transport', 'expense', '#F39C12'),
    ('Entertainment', 'expense', '#9B59B6'),
    ('Health', 'expense', '#1ABC9C'),
    ('Utilities', 'expense', '#2980B9'),
    ('Other Expense', 'expense', '#7F8C8D');

-- Default Settings
INSERT OR IGNORE INTO settings (key, value) VALUES
    ('theme', 'dark'),
    ('currency', 'EUR'),
    ('email_alerts', 'false'),
    ('alert_email', '');
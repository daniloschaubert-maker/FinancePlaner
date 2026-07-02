import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "finance_planner.db")
SCHEMA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "schema.sql")


class Database:
    def __init__(self):
        self.connection = None
        self.cursor = None
        self.connect()
        self.initialize_schema()

    def connect(self):
        try:
            self.connection = sqlite3.connect(DB_PATH)
            self.connection.row_factory = sqlite3.Row
            self.cursor = self.connection.cursor()
            self.cursor.execute("PRAGMA foreign_keys = ON")
        except sqlite3.Error as e:
            raise Exception(f"Database connection failed: {e}")

    def initialize_schema(self):
        try:
            with open(SCHEMA_PATH, "r") as f:
                sql = f.read()
            self.cursor.executescript(sql)
            self.connection.commit()
            self._migrate()
        except Exception as e:
            raise Exception(f"Schema initialization failed: {e}")

    def _migrate(self):
        """
        Kleine, sichere Migrationen für bestehende Datenbanken:
        fügt fehlende Spalten hinzu, ohne Daten zu verlieren.
        Wird bei jedem Start ausgeführt und übersprungen, falls die
        Spalte bereits existiert.
        """
        migrations = [
            ("budgets", "alert_sent", "INTEGER DEFAULT 0"),
        ]
        for table, column, col_type in migrations:
            try:
                existing_cols = [r["name"] for r in self.fetchall(f"PRAGMA table_info({table})")]
                if column not in existing_cols:
                    self.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}")
            except sqlite3.Error:
                pass

    def execute(self, query, params=()):
        try:
            self.cursor.execute(query, params)
            self.connection.commit()
            return self.cursor
        except sqlite3.Error as e:
            raise Exception(f"Query failed: {e}")

    def fetchall(self, query, params=()):
        try:
            self.cursor.execute(query, params)
            return self.cursor.fetchall()
        except sqlite3.Error as e:
            raise Exception(f"Query failed: {e}")

    def fetchone(self, query, params=()):
        try:
            self.cursor.execute(query, params)
            return self.cursor.fetchone()
        except sqlite3.Error as e:
            raise Exception(f"Query failed: {e}")

    def close(self):
        if self.connection:
            self.connection.close()
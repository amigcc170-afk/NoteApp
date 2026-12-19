""" Data Base Baray App"""
import sqlite3
from datetime import datetime

DEFAULT_CATEGORIES = ["خرید"]


class Database:
    def __init__(self, path="expenses.db"):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row  # access columns by name
        self._create_tables()

    def _create_tables(self):
        self.conn.execute(
            """CREATE TABLE IF NOT EXISTS income (
                   month  TEXT PRIMARY KEY,
                   amount REAL NOT NULL
               )"""
        )
        self.conn.execute(
            """CREATE TABLE IF NOT EXISTS categories (
                   name TEXT PRIMARY KEY
               )"""
        )
        self.conn.execute(
            """CREATE TABLE IF NOT EXISTS expenses (
                   id       INTEGER PRIMARY KEY AUTOINCREMENT,
                   month    TEXT NOT NULL,
                   title    TEXT NOT NULL,
                   amount   REAL NOT NULL,
                   category TEXT NOT NULL,
                   created  TEXT NOT NULL
               )"""
        )
        # first run: fill the categories table with some defaults
        count = self.conn.execute("SELECT COUNT(*) AS c FROM categories").fetchone()["c"]
        if count == 0:
            self.conn.executemany(
                "INSERT INTO categories (name) VALUES (?)",
                [(name,) for name in DEFAULT_CATEGORIES],
            )
        self.conn.commit()

    # ---------- income ----------
    def set_income(self, month, amount):
        # INSERT OR REPLACE = create the row, or overwrite it if the month exists
        self.conn.execute(
            "INSERT OR REPLACE INTO income (month, amount) VALUES (?, ?)",
            (month, amount),
        )
        self.conn.commit()

    def get_income(self, month):
        row = self.conn.execute(
            "SELECT amount FROM income WHERE month = ?", (month,)
        ).fetchone()
        return row["amount"] if row else 0.0

    # ---------- categories ----------
    def get_categories(self):
        rows = self.conn.execute("SELECT name FROM categories ORDER BY rowid").fetchall()
        return [r["name"] for r in rows]

    def add_category(self, name):
        """Returns True if added, False if a category with this name exists."""
        try:
            self.conn.execute("INSERT INTO categories (name) VALUES (?)", (name,))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def delete_category(self, name):
        """Remove a category from the list. Old expenses keep their category
        name, so nothing already recorded is lost."""
        self.conn.execute("DELETE FROM categories WHERE name = ?", (name,))
        self.conn.commit()

    # ---------- expenses ----------
    def add_expense(self, month, title, amount, category):
        created = datetime.now().strftime("%Y-%m-%d %H:%M")
        self.conn.execute(
            "INSERT INTO expenses (month, title, amount, category, created) "
            "VALUES (?, ?, ?, ?, ?)",
            (month, title, amount, category, created),
        )
        self.conn.commit()

    def get_expenses(self, month):
        return self.conn.execute(
            "SELECT * FROM expenses WHERE month = ? ORDER BY id DESC", (month,)
        ).fetchall()

    def delete_expense(self, expense_id):
        self.conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
        self.conn.commit()

    # ---------- reports ----------
    def total_expenses(self, month):
        row = self.conn.execute(
            "SELECT COALESCE(SUM(amount), 0) AS total FROM expenses WHERE month = ?",
            (month,),
        ).fetchone()
        return row["total"]

    def totals_by_category(self, month):
        rows = self.conn.execute(
            "SELECT category, SUM(amount) AS total FROM expenses "
            "WHERE month = ? GROUP BY category ORDER BY total DESC",
            (month,),
        ).fetchall()
        return [(r["category"], r["total"]) for r in rows]

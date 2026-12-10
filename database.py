import sqlite3

DB_NAME = "startup_ideas.db"


def init_db():
    """Создаёт таблицу ideas при отсутствии."""
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ideas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                target_audience TEXT,
                c0 REAL,
                fixed_cost REAL,
                var_cost REAL,
                price REAL,
                tax_rate REAL DEFAULT 6.0,
                start_clients INTEGER,
                monthly_growth INTEGER,
                demand_score INTEGER,
                competition_score INTEGER,
                total_score INTEGER,
                breakeven_clients INTEGER,
                payback_month INTEGER,
                status TEXT
            )
        """)


def save_idea(data: tuple):
    """Сохраняет оценённую стартап-идею в БД."""
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            INSERT INTO ideas (
                name, target_audience, c0, fixed_cost, var_cost, price, tax_rate,
                start_clients, monthly_growth, demand_score, competition_score,
                total_score, breakeven_clients, payback_month, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, data)


def load_ideas() -> list:
    """Возвращает все записи реестра в обратном порядке добавления."""
    with sqlite3.connect(DB_NAME) as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM ideas ORDER BY id DESC")
        return cur.fetchall()


def delete_idea(idea_id: int):
    """Удаляет запись из реестра по идентификатору."""
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("DELETE FROM ideas WHERE id = ?", (idea_id,))
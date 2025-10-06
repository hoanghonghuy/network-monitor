# src/network_speed_widget/database.py
import sqlite3
from pathlib import Path
from datetime import datetime, time

DB_FILE = Path(__file__).parent.parent.parent / "network_usage.db"

class Database:
    def __init__(self, db_file: Path = DB_FILE):
        self.db_file = db_file
        self.conn = sqlite3.connect(self.db_file, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self._create_table()

    def _create_table(self):
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS usage (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp INTEGER NOT NULL,
                bytes_sent INTEGER NOT NULL,
                bytes_received INTEGER NOT NULL
            )
        """)
        self.conn.commit()

    def insert_usage(self, bytes_sent: int, bytes_received: int):
        timestamp = int(datetime.now().timestamp())
        self.cursor.execute(
            "INSERT INTO usage (timestamp, bytes_sent, bytes_received) VALUES (?, ?, ?)",
            (timestamp, bytes_sent, bytes_received)
        )
        self.conn.commit()
    
    def get_usage_since(self, start_timestamp: int) -> tuple[int, int]:
        self.cursor.execute(
            "SELECT SUM(bytes_sent), SUM(bytes_received) FROM usage WHERE timestamp >= ?",
            (start_timestamp,)
        )
        result = self.cursor.fetchone()
        return (result[0] or 0, result[1] or 0)

    def get_total_usage_today(self) -> tuple[int, int]:
        today_start = datetime.combine(datetime.now().date(), time.min)
        start_timestamp = int(today_start.timestamp())
        return self.get_usage_since(start_timestamp)

    def get_total_usage_this_month(self) -> tuple[int, int]:
        month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        start_timestamp = int(month_start.timestamp())
        return self.get_usage_since(start_timestamp)
        
    def get_recent_logs(self, limit: int = 20) -> list:
        self.cursor.execute(
            "SELECT timestamp, bytes_sent, bytes_received FROM usage ORDER BY timestamp DESC LIMIT ?",
            (limit,)
        )
        return self.cursor.fetchall()

    def close(self):
        self.conn.close()
# network_monitor/database.py

import sqlite3
from pathlib import Path
from datetime import datetime, time

# Tên file database
DB_FILE = Path(__file__).parent.parent / "network_usage.db"

class Database:
    def __init__(self, db_file: Path = DB_FILE):
        """Khởi tạo và kết nối tới database."""
        self.db_file = db_file
        self.conn = sqlite3.connect(self.db_file, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self._create_table()

    def _create_table(self):
        """Tạo bảng 'usage' nếu nó chưa tồn tại."""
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
        """Chèn một bản ghi sử dụng mạng mới."""
        timestamp = int(datetime.now().timestamp())
        self.cursor.execute(
            "INSERT INTO usage (timestamp, bytes_sent, bytes_received) VALUES (?, ?, ?)",
            (timestamp, bytes_sent, bytes_received)
        )
        self.conn.commit()
    
    # --- CÁC HÀM TRUY VẤN MỚI CHO DASHBOARD ---
    def get_usage_since(self, start_timestamp: int) -> tuple[int, int]:
        """Lấy tổng dung lượng sử dụng từ một mốc thời gian."""
        self.cursor.execute(
            "SELECT SUM(bytes_sent), SUM(bytes_received) FROM usage WHERE timestamp >= ?",
            (start_timestamp,)
        )
        result = self.cursor.fetchone()
        return (result[0] or 0, result[1] or 0)

    def get_total_usage_today(self) -> tuple[int, int]:
        """Lấy tổng dung lượng sử dụng trong ngày hôm nay."""
        today_start = datetime.combine(datetime.now().date(), time.min)
        start_timestamp = int(today_start.timestamp())
        return self.get_usage_since(start_timestamp)

    def get_total_usage_this_month(self) -> tuple[int, int]:
        """Lấy tổng dung lượng sử dụng trong tháng này."""
        month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        start_timestamp = int(month_start.timestamp())
        return self.get_usage_since(start_timestamp)
        
    def get_recent_logs(self, limit: int = 20) -> list:
        """Lấy các bản ghi gần nhất để hiển thị trên bảng."""
        self.cursor.execute(
            "SELECT timestamp, bytes_sent, bytes_received FROM usage ORDER BY timestamp DESC LIMIT ?",
            (limit,)
        )
        return self.cursor.fetchall()

    def close(self):
        """Đóng kết nối database."""
        self.conn.close()
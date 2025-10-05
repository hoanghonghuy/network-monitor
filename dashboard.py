import psutil
import time
from datetime import datetime
from collections import deque

from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Static, DataTable
from textual.containers import Grid, Horizontal, Vertical
from textual.binding import Binding
from textual_plotext import PlotextPlot as plotext

from network_monitor.database import Database

def format_bytes(size_bytes: int) -> str:
    if size_bytes < 1024: return f"{size_bytes} B"
    if size_bytes < 1024**2: return f"{size_bytes/1024:.2f} KB"
    if size_bytes < 1024**3: return f"{size_bytes/1024**2:.2f} MB"
    return f"{size_bytes/1024**3:.2f} GB"

def format_speed(speed_bytes: int) -> str:
    return f"{format_bytes(speed_bytes)}/s"


# --- Ứng dụng Dashboard Chính ---
class DashboardApp(App):
    """Một dashboard giám sát mạng trong terminal."""
    
    BINDINGS = [Binding(key="q", action="quit", description="Thoát")]
    
    CSS = """
    Grid {
        grid-size: 2 3;
        grid-gutter: 1;
        grid-rows: 5 1fr 8;
    }
    #summary-container {
        column-span: 2;
        height: 100%;
    }
    #realtime-chart {
        column-span: 2;
        height: 100%;
    }
    #log-table {
        column-span: 2;
        height: 100%;
    }
    .summary-box {
        border: round white;
        width: 1fr;
        height: 100%;
        /* <<< Căn lề nội dung sang trái thay vì chính giữa */
        content-align: left middle;
        padding: 0 1;
    }
    #realtime-chart .plotext {
        border: round white;
        padding: 0 1;
    }
    """
    
    def __init__(self):
        super().__init__()
        self.db = Database()
        self.last_stat = psutil.net_io_counters()
        self.last_time = time.time()
        self.down_data = deque([0.0] * 60, maxlen=60)
        self.up_data = deque([0.0] * 60, maxlen=60)

    def compose(self) -> ComposeResult:
        """Tạo các widget con và sắp xếp chúng."""
        yield Header(name="Bảng điều khiển Giám sát Mạng")
        with Grid():
            with Horizontal(id="summary-container"):
                yield Static(id="summary-network", classes="summary-box")
                # <<< Panel này sẽ được cập nhật thông tin hệ thống
                yield Static(id="summary-system", classes="summary-box")
            
            with Vertical(id="realtime-chart"):
                yield plotext()

            yield DataTable(id="log-table")
        yield Footer()

    def on_mount(self) -> None:
        """Khởi chạy các bộ đếm thời gian khi ứng dụng được gắn vào."""
        # <<< [TỐI ƯU] Tách riêng lịch trình cập nhật cho từng thành phần
        self.set_interval(1, self.update_realtime)
        self.set_interval(2, self.update_system_info)
        self.set_interval(10, self.update_summaries_and_logs)
        
        table = self.query_one(DataTable)
        table.add_columns("Thời gian", "Tải xuống", "Tải lên")

        # Cập nhật thông tin lần đầu ngay khi khởi động
        self.update_system_info()
        self.update_summaries_and_logs()

    # <<< [MỚI] Hàm riêng để cập nhật thông tin hệ thống (CPU, RAM)
    def update_system_info(self) -> None:
        """Cập nhật panel thông tin hệ thống."""
        cpu_percent = psutil.cpu_percent()
        mem = psutil.virtual_memory()
        mem_percent = mem.percent
        mem_used_gb = mem.used / (1024**3)
        mem_total_gb = mem.total / (1024**3)

        system_text = (
            f"CPU : {cpu_percent:5.1f} %\n"
            f"RAM : {mem_percent:5.1f} % ({mem_used_gb:.2f}/{mem_total_gb:.2f} GB)"
        )
        
        sys_widget = self.query_one("#summary-system", Static)
        sys_widget.update(system_text)

    def update_realtime(self):
        """Cập nhật tốc độ hiện tại và biểu đồ thời gian thực (chạy mỗi 1s)."""
        current_time = time.time()
        time_delta = current_time - self.last_time
    
        if time_delta == 0: return
        
        current_stat = psutil.net_io_counters()
        down_speed = (current_stat.bytes_recv - self.last_stat.bytes_recv) / time_delta
        up_speed = (current_stat.bytes_sent - self.last_stat.bytes_sent) / time_delta
        
        self.last_stat = current_stat
        self.last_time = current_time
        
        self.down_data.append(down_speed / 1024)
        self.up_data.append(up_speed / 1024)
        
        chart = self.query_one(plotext)
        chart.plt.clear_data()
        chart.plt.plot(list(self.down_data), label=f"Download ({format_speed(int(down_speed))})", color="cyan")
        chart.plt.plot(list(self.up_data), label=f"Upload ({format_speed(int(up_speed))})", color="lightgreen")
        chart.plt.title("Tốc độ Thời gian thực (KB/s) - 60 giây qua")
        chart.refresh()

    # <<< [TỐI ƯU] Đổi tên và nhiệm vụ cho hàm này
    def update_summaries_and_logs(self):
        """Cập nhật các ô tóm tắt mạng và bảng log (chạy mỗi 10s)."""
        total_sent_today, total_recv_today = self.db.get_total_usage_today()
        total_sent_month, total_recv_month = self.db.get_total_usage_this_month()
        
        summary_text = (
            f"Hôm nay  : ↓ {format_bytes(total_recv_today)} | ↑ {format_bytes(total_sent_today)}\n"
            f"Tháng này: ↓ {format_bytes(total_recv_month)} | ↑ {format_bytes(total_sent_month)}"
        )
        
        summary_widget = self.query_one("#summary-network", Static)
        summary_widget.update(summary_text)
        
        self.update_log_table()

    def update_log_table(self):
        """Cập nhật bảng dữ liệu với các log gần nhất."""
        table = self.query_one(DataTable)
        table.clear()
        
        logs = self.db.get_recent_logs(20)
        for timestamp, sent, recv in logs:
            dt_object = datetime.fromtimestamp(timestamp)
            time_str = dt_object.strftime("%H:%M:%S")
            table.add_row(
                time_str,
                format_bytes(recv),
                format_bytes(sent),
                key=str(timestamp)
            )

if __name__ == "__main__":
    app = DashboardApp()
    app.run()
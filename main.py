# main.py

import customtkinter as ctk
import psutil
import threading
import time
from PIL import Image
from pystray import MenuItem as item
import pystray

# --- CẬP NHẬT: Thêm thư viện để tương tác với Windows API ---
try:
    from win32gui import SetWindowLong, GetWindowLong
    from win32con import GWL_EXSTYLE, WS_EX_TOOLWINDOW
except ImportError:
    print("Lỗi: Vui lòng cài đặt thư viện 'pywin32' bằng lệnh: pip install pywin32")
    exit()

# --- Lớp Chính của Ứng dụng (GUI Widget) ---
class NetworkMonitorApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Network Monitor")
        self.geometry("180x70")
        self.overrideredirect(True)
        self.wm_attributes("-topmost", True)
        self.wm_attributes("-transparentcolor", "black")
        self.configure(fg_color="black")

        self._offset_x = 0
        self._offset_y = 0
        self.bind("<Button-1>", self.on_mouse_press)
        self.bind("<B1-Motion>", self.on_mouse_drag)
        self.bind("<Button-3>", self.show_context_menu) # Sẽ hiện menu thay vì thoát ngay

        self.font_style = ("Segoe UI", 12, "bold")
        self.down_label = ctk.CTkLabel(self, text="↓ Down: 0.0 KB/s", font=self.font_style, text_color="cyan")
        self.down_label.pack(pady=(5, 1), padx=10, anchor="w") 
        self.up_label = ctk.CTkLabel(self, text="↑ Up:   0.0 KB/s", font=self.font_style, text_color="lightgreen")
        self.up_label.pack(pady=(1, 5), padx=10, anchor="w")

        self.running = True
        self.last_net_stat = psutil.net_io_counters()
        self.update_interval, self.idle_counter = 1.0, 0
        self.IDLE_THRESHOLD, self.IDLE_INTERVAL, self.NORMAL_INTERVAL = 5, 3.0, 1.0
        
        self.monitor_thread = threading.Thread(target=self.update_speed, daemon=True)
        self.monitor_thread.start()
        
        self.move_to_corner()
        self.after(100, self._hide_from_alt_tab)

    # --- Các hàm của Lớp (giữ nguyên và thêm 1 hàm mới) ---
    def show_context_menu(self, event):
        """Hàm này có thể dùng để hiện menu ngữ cảnh trong tương lai."""
        # Hiện tại để trống, vì menu chính sẽ nằm ở system tray
        pass

    def _hide_from_alt_tab(self):
        try:
            hwnd = self.winfo_id()
            style = GetWindowLong(hwnd, GWL_EXSTYLE)
            style |= WS_EX_TOOLWINDOW
            SetWindowLong(hwnd, GWL_EXSTYLE, style)
        except Exception as e:
            print(f"Không thể ẩn cửa sổ khỏi Alt+Tab: {e}")

    def move_to_corner(self):
        self.update_idletasks()
        screen_width, screen_height = self.winfo_screenwidth(), self.winfo_screenheight()
        widget_width, widget_height = self.winfo_width(), self.winfo_height()
        x_pos = screen_width - widget_width - 10
        y_pos = screen_height - widget_height - 45 
        self.geometry(f"{widget_width}x{widget_height}+{x_pos}+{y_pos}")

    def on_mouse_press(self, event):
        self._offset_x, self._offset_y = event.x, event.y

    def on_mouse_drag(self, event):
        x = self.winfo_pointerx() - self._offset_x
        y = self.winfo_pointery() - self._offset_y
        self.geometry(f"+{x}+{y}")
        
    def quit_app(self):
        self.running = False
        self.destroy()

    def format_speed(self, speed_bytes):
        if speed_bytes < 1024: return f"{speed_bytes:.1f} B/s"
        if speed_bytes < 1024**2: return f"{speed_bytes / 1024:.1f} KB/s"
        if speed_bytes < 1024**3: return f"{speed_bytes / 1024**2:.1f} MB/s"
        return f"{speed_bytes / 1024**3:.1f} GB/s"

    def update_speed(self):
        while self.running:
            time.sleep(self.update_interval)
            try:
                current_net_stat = psutil.net_io_counters()
                download_speed = (current_net_stat.bytes_recv - self.last_net_stat.bytes_recv) / self.update_interval
                upload_speed = (current_net_stat.bytes_sent - self.last_net_stat.bytes_sent) / self.update_interval
                self.last_net_stat = current_net_stat
                self.down_label.configure(text=f"↓ Down: {self.format_speed(download_speed)}")
                self.up_label.configure(text=f"↑ Up:   {self.format_speed(upload_speed)}")
                if download_speed < 1024 and upload_speed < 1024:
                    self.idle_counter += 1
                else:
                    self.idle_counter = 0
                    self.update_interval = self.NORMAL_INTERVAL
                if self.idle_counter >= self.IDLE_THRESHOLD:
                    self.update_interval = self.IDLE_INTERVAL
            except Exception:
                break

# --- CÁC HÀM QUẢN LÝ SYSTEM TRAY VÀ ỨNG DỤNG ---
def run_tk_app():
    """Hàm chạy ứng dụng GUI trong một luồng riêng."""
    global app
    app = NetworkMonitorApp()
    app.mainloop()

def quit_app(icon, item):
    """Hàm để thoát hoàn toàn ứng dụng."""
    icon.stop()
    app.quit_app()

def toggle_window(icon, item):
    """Hàm để Ẩn/Hiện cửa sổ widget."""
    global is_visible
    is_visible = not is_visible
    if is_visible:
        app.deiconify() # Hiện cửa sổ
    else:
        app.withdraw() # Ẩn cửa sổ

# --- ĐIỂM BẮT ĐẦU CHÍNH CỦA CHƯƠNG TRÌNH ---
if __name__ == "__main__":
    app = None
    is_visible = True

    # Chạy GUI trên một luồng daemon (sẽ tự tắt khi luồng chính tắt)
    gui_thread = threading.Thread(target=run_tk_app, daemon=True)
    gui_thread.start()

    # Chờ một chút để GUI khởi tạo
    time.sleep(1) 
    
    # Chuẩn bị icon và menu cho system tray
    try:
        image = Image.open("icon.png")
    except FileNotFoundError:
        print("Lỗi: Không tìm thấy file 'icon.png'. Vui lòng đặt file icon cùng thư mục.")
        exit()

    menu = (item('Ẩn/Hiện Widget', toggle_window), item('Thoát', quit_app))
    icon = pystray.Icon("NetworkMonitor", image, "Network Speed Monitor", menu)

    # Chạy icon ở luồng chính (sẽ giữ cho chương trình hoạt động)
    icon.run()
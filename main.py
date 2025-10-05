import customtkinter as ctk
import tkinter
import psutil
import threading
import time
from PIL import Image
from pystray import MenuItem as item
import pystray
from network_monitor.database import Database
import queue

# try:
#     from win32gui import SetWindowLong, GetWindowLong
#     from win32con import GWL_EXSTYLE, WS_EX_TOOLWINDOW
# except ImportError:
#     print("Lỗi: Vui lòng cài đặt thư viện 'pywin32' bằng lệnh: pip install pywin32")
#     exit()

class NetworkMonitorApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.db = Database()
        self.bytes_sent_agg = 0
        self.bytes_received_agg = 0
        self.data_queue = queue.Queue()

        self.withdraw()

        self.geometry("180x70")
        self.overrideredirect(True)
        self.wm_attributes("-topmost", True)
        self.wm_attributes("-transparentcolor", "black")
        # ẩn khỏi taskbar và alt+tab.
        self.wm_attributes("-toolwindow", True)

        self.configure(fg_color="black")
        
        self.bind("<Button-1>", self.on_mouse_press)
        self.bind("<B1-Motion>", self.on_mouse_drag)
        self.font_style = ("Segoe UI", 12, "bold")
        self.down_label = ctk.CTkLabel(self, text="↓ Down: 0.0 KB/s", font=self.font_style, text_color="cyan")
        self.down_label.pack(pady=(5, 1), padx=10, anchor="w") 
        self.up_label = ctk.CTkLabel(self, text="↑ Up:   0.0 KB/s", font=self.font_style, text_color="lightgreen")
        self.up_label.pack(pady=(1, 5), padx=10, anchor="w")

        self.running = True
        self.last_stat = psutil.net_io_counters()
        
        self.monitor_thread = threading.Thread(target=self.update_speed_worker, daemon=True)
        self.monitor_thread.start()
        
        self.move_to_corner()
        
        # self.after(100, self._hide_from_alt_tab)
        
        self.after(60000, self.log_to_database)
        self.process_queue()

    def log_to_database(self):
        if not self.running: return
        if self.bytes_sent_agg > 0 or self.bytes_received_agg > 0:
            self.db.insert_usage(self.bytes_sent_agg, self.bytes_received_agg)
        self.bytes_sent_agg, self.bytes_received_agg = 0, 0
        self.after(60000, self.log_to_database)

    def update_speed_worker(self):
        while self.running:
            last_stat = self.last_stat
            time.sleep(1)
            if not self.running: break
            
            current_stat = psutil.net_io_counters()
            
            bytes_recv_delta = current_stat.bytes_recv - last_stat.bytes_recv
            bytes_sent_delta = current_stat.bytes_sent - last_stat.bytes_sent
            
            self.bytes_received_agg += bytes_recv_delta
            self.bytes_sent_agg += bytes_sent_delta
            
            self.data_queue.put((bytes_recv_delta, bytes_sent_delta))
            
            self.last_stat = current_stat

    def process_queue(self):
        try:
            down_speed, up_speed = self.data_queue.get_nowait()
            self.down_label.configure(text=f"↓ Down: {self.format_speed(down_speed)}")
            self.up_label.configure(text=f"↑ Up:   {self.format_speed(up_speed)}")
        except queue.Empty:
            pass
        except (AttributeError, tkinter.TclError):
            return
        
        self.after(100, self.process_queue)

    def quit_app(self):
        self.running = False
        self.db.close()
        self.destroy()

    def show_window(self):
        self.deiconify()

    def hide_window(self):
        self.withdraw()

    # def _hide_from_alt_tab(self):
        
    def move_to_corner(self):
        self.update_idletasks()
        screen_width, screen_height = self.winfo_screenwidth(), self.winfo_screenheight()
        widget_width, widget_height = self.winfo_width(), self.winfo_height()
        x_pos, y_pos = screen_width - widget_width - 10, screen_height - widget_height - 45
        self.geometry(f"{widget_width}x{widget_height}+{x_pos}+{y_pos}")
        
    def on_mouse_press(self, event): self._offset_x, self._offset_y = event.x, event.y
    
    def on_mouse_drag(self, event): 
        x, y = self.winfo_pointerx() - self._offset_x, self.winfo_pointery() - self._offset_y
        self.geometry(f"+{x}+{y}")
        
    def format_speed(self, speed_bytes):
        if speed_bytes < 1024: return f"{speed_bytes:.1f} B/s"
        if speed_bytes < 1024**2: return f"{speed_bytes / 1024:.2f} KB/s"
        if speed_bytes < 1024**3: return f"{speed_bytes / 1024**2:.2f} MB/s"
        return f"{speed_bytes / 1024**3:.2f} GB/s"

# --- Logic chạy System Tray ---
def run_tk_app():
    global app
    app = NetworkMonitorApp()
    app.mainloop()

def quit_action(icon, item):
    if app:
        app.after(0, app.quit_app)
    icon.stop()

def toggle_window(icon, item):
    if app:
        # winfo_viewable() trả về 1 nếu cửa sổ đang hiển thị, 0 nếu đang bị ẩn
        if app.winfo_viewable():
            app.after(0, app.hide_window)
        else:
            app.after(0, app.show_window)

if __name__ == "__main__":
    app = None
    # is_visible = False 
    gui_thread = threading.Thread(target=run_tk_app, daemon=True)
    gui_thread.start()
    
    time.sleep(1) 

    try:
        image = Image.open("icon.png")
    except FileNotFoundError:
        print("Lỗi: Không tìm thấy file 'icon.png'. Vui lòng đặt file icon cùng thư mục với main.py")
        exit()
        
    menu = (item('Hiện/Ẩn Widget', toggle_window, default=True), item('Thoát', quit_action))
    icon = pystray.Icon("NetworkMonitor", image, "Network Speed Monitor", menu)
    icon.run()
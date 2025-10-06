# src/network_speed_widget/__main__.py
import threading
import queue
import time
from pathlib import Path

try:
    from PIL import Image
    import pystray
    from pystray import MenuItem as item
    from network_speed_widget.ui import NetworkMonitorApp
    from network_speed_widget.monitor import NetworkMonitor
except ImportError as e:
    print("="*50)
    print(f"Lỗi Import: {e}")
    print("Vui lòng cài đặt các thư viện cần thiết từ file requirements.txt")
    print("Chạy lệnh: pip install -r requirements.txt")
    print("="*50)
    input("Nhấn Enter để thoát...")
    exit(1)

app_instance = None
monitor_instance = None

def run_gui_app():
    global app_instance, monitor_instance
    data_queue = queue.Queue(maxsize=5)
    monitor_instance = NetworkMonitor(data_queue)
    monitor_instance.start()
    app_instance = NetworkMonitorApp(data_queue)
    app_instance.protocol("WM_DELETE_WINDOW", lambda: quit_action(None, None))
    app_instance.mainloop()
    if monitor_instance:
        monitor_instance.stop()

# [THAY ĐỔI] Sửa lại hàm quit_action để thoát an toàn
def quit_action(icon, item):
    """Hàm xử lý khi người dùng chọn Thoát một cách an toàn."""
    if app_instance:
        # Lên lịch cho hàm quit_app được gọi trên luồng GUI, tránh deadlock
        app_instance.after(0, app_instance.quit_app)
    if icon:
        # Dừng vòng lặp của icon tray
        icon.stop()

def toggle_window(icon, item):
    if not app_instance: return
    if app_instance.winfo_viewable():
        app_instance.withdraw()
    else:
        app_instance.deiconify()

def main():
    gui_thread = threading.Thread(target=run_gui_app, daemon=True)
    gui_thread.start()
    time.sleep(1) 
    icon_path = Path(__file__).parent.parent.parent / "icon.png"
    try:
        image = Image.open(icon_path)
    except FileNotFoundError:
        print(f"Lỗi: Không tìm thấy file '{icon_path}'.")
        gui_thread.join()
        return
    menu = (
        item('Hiện/Ẩn Widget', toggle_window, default=True),
        item('Thoát', quit_action)
    )
    icon = pystray.Icon("NetworkMonitor", image, "Network Speed Monitor", menu)
    icon.run()

if __name__ == "__main__":
    main()
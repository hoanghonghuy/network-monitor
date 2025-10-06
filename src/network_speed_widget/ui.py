# src/network_speed_widget/ui.py
import customtkinter as ctk
import tkinter
import queue
from network_speed_widget import config

class NetworkMonitorApp(ctk.CTk):
    def __init__(self, data_queue: queue.Queue):
        super().__init__()
        self.data_queue = data_queue
        self.withdraw()
        self.geometry("180x70")
        self.overrideredirect(True)
        self.wm_attributes("-topmost", True)
        self.wm_attributes("-transparentcolor", "black")
        self.wm_attributes("-toolwindow", True)
        self.configure(fg_color="black")
        self.bind("<Button-1>", self.on_mouse_press)
        self.bind("<B1-Motion>", self.on_mouse_drag)
        self.font_style = ("Segoe UI", 12, "bold")

        # --- [THAY ĐỔI QUAN TRỌNG] Sử dụng Grid Layout ---
        # Cấu hình grid để có 2 hàng và 1 cột
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Tạo và đặt các label vào các ô grid đã định sẵn
        self.down_label = self._create_outlined_label(self, "↓ Down: 0.0 KB/s", "cyan")
        # Đặt vào hàng 0, cột 0. sticky="w" để căn lề trái.
        self.down_label.grid(row=0, column=0, padx=10, pady=(5, 1), sticky="w")

        self.up_label = self._create_outlined_label(self, "↑ Up:   0.0 KB/s", "lightgreen")
        # Đặt vào hàng 1, cột 0.
        self.up_label.grid(row=1, column=0, padx=10, pady=(1, 5), sticky="w")
        # --- Hết thay đổi ---

        self._load_position()
        self.after(100, self.process_queue)

    def _create_outlined_label(self, parent, text: str, text_color: str):
        container = ctk.CTkFrame(parent, fg_color="transparent")
        
        shadow_positions = [(-1, -1), (1, -1), (-1, 1), (1, 1), (-1, 0), (1, 0), (0, -1), (0, 1)]
        shadow_labels = []
        for x_off, y_off in shadow_positions:
            lbl = ctk.CTkLabel(container, text=text, font=self.font_style, text_color="black")
            lbl.place(x=x_off, y=y_off)
            shadow_labels.append(lbl)
            
        main_label = ctk.CTkLabel(container, text=text, font=self.font_style, text_color=text_color)
        main_label.place(x=0, y=0)
        
        container.main_label = main_label
        container.shadow_labels = shadow_labels
        
        def update_text(new_text):
            # Cần cập nhật kích thước của container để grid có thể điều chỉnh
            container.main_label.configure(text=new_text)
            for lbl in container.shadow_labels:
                lbl.configure(text=new_text)
        
        container.update_text = update_text
        return container

    def _load_position(self):
        pos = config.load_widget_position()
        if pos and "x" in pos and "y" in pos:
            self.geometry(f"+{pos['x']}+{pos['y']}")
        else:
            self.move_to_corner()
        self.deiconify()

    def move_to_corner(self):
        self.update_idletasks()
        screen_width, screen_height = self.winfo_screenwidth(), self.winfo_screenheight()
        widget_width, widget_height = self.winfo_width(), self.winfo_height()
        x_pos, y_pos = screen_width - widget_width - 10, screen_height - widget_height - 50
        self.geometry(f"+{x_pos}+{y_pos}")

    def process_queue(self):
        try:
            down_speed, up_speed = self.data_queue.get_nowait()
            self.down_label.update_text(f"↓ Down: {self._format_speed(down_speed)}")
            self.up_label.update_text(f"↑ Up:   {self._format_speed(up_speed)}")
        except queue.Empty:
            pass
        except (AttributeError, tkinter.TclError):
            return
        self.after(100, self.process_queue)

    def on_mouse_press(self, event):
        self._offset_x, self._offset_y = event.x, event.y
    
    def on_mouse_drag(self, event):
        x, y = self.winfo_pointerx() - self._offset_x, self.winfo_pointery() - self._offset_y
        self.geometry(f"+{x}+{y}")
        
    def _format_speed(self, speed_bytes: int) -> str:
        if speed_bytes < 1024: return f"{speed_bytes:.1f} B/s"
        if speed_bytes < 1024**2: return f"{speed_bytes / 1024:.2f} KB/s"
        if speed_bytes < 1024**3: return f"{speed_bytes / 1024**2:.2f} MB/s"
        return f"{speed_bytes / 1024**3:.2f} GB/s"

    def quit_app(self):
        config.save_widget_position(self.winfo_x(), self.winfo_y())
        self.destroy()
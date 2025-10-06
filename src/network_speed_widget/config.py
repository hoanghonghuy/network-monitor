# src/network_speed_widget/config.py
import json
from pathlib import Path

CONFIG_FILE = Path(__file__).parent / "config.json"

def save_widget_position(x: int, y: int):
    config_data = {"position": {"x": x, "y": y}}
    try:
        with open(CONFIG_FILE, "w") as f:
            json.dump(config_data, f, indent=4)
    except IOError as e:
        print(f"Lỗi: Không thể lưu file cấu hình: {e}")

def load_widget_position() -> dict | None:
    if not CONFIG_FILE.exists():
        return None
    try:
        with open(CONFIG_FILE, "r") as f:
            config_data = json.load(f)
            return config_data.get("position")
    except (IOError, json.JSONDecodeError) as e:
        print(f"Lỗi: Không thể đọc file cấu hình: {e}")
        return None
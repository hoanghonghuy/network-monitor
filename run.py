# file: run.py
# Đây là file "bệ phóng" để chạy ứng dụng một cách đơn giản và ổn định.

import sys
import runpy
from pathlib import Path

# Lấy đường dẫn thư mục 'src'
project_root = Path(__file__).parent
src_path = project_root / "src"

# Thêm thư mục 'src' vào sys.path để Python có thể tìm thấy package 'network_speed_widget'
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

if __name__ == "__main__":
    try:
        print("Starting widget...")
        # Chạy module 'network_speed_widget'
        # Vì 'src' đã có trong sys.path, Python sẽ tìm thấy nó
        runpy.run_module("network_speed_widget", run_name="__main__")
        
    except Exception as e:
        print("\n" + "="*20 + " AN ERROR OCCURRED " + "="*20)
        import traceback
        traceback.print_exc()
        print("="*62)
        input("Press Enter to exit...")
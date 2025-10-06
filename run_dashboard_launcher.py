# file: run_dashboard_launcher.py
# File này dùng để khởi chạy dashboard một cách ổn định.

import sys
from pathlib import Path

# Thêm thư mục 'src' vào đường dẫn tìm kiếm của Python
project_root = Path(__file__).parent
src_path = project_root / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

if __name__ == "__main__":
    try:
        print("Launching dashboard...")
        # Import và chạy DashboardApp
        from network_speed_widget.dashboard import DashboardApp
        app = DashboardApp()
        app.run()
        
    except Exception as e:
        print("\n" + "="*20 + " AN ERROR OCCURRED " + "="*20)
        import traceback
        traceback.print_exc()
        print("="*62)
        input("Press Enter to exit...")
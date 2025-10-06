# src/network_speed_widget/monitor.py
import psutil
import time
import threading
import queue
from network_speed_widget.database import Database

class NetworkMonitor:
    def __init__(self, data_queue: queue.Queue):
        self.data_queue = data_queue
        self.db = Database()
        self.running = False
        self.monitor_thread = None
        self.bytes_sent_agg = 0
        self.bytes_received_agg = 0
        self.last_log_time = time.time()

    def start(self):
        if self.running: return
        self.running = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()

    def stop(self):
        self.running = False
        self._log_to_database()
        self.db.close()
        if self.monitor_thread:
            self.monitor_thread.join(timeout=2)

    def _log_to_database(self):
        if self.bytes_sent_agg > 0 or self.bytes_received_agg > 0:
            self.db.insert_usage(self.bytes_sent_agg, self.bytes_received_agg)
        self.bytes_sent_agg, self.bytes_received_agg = 0, 0

    def _monitor_loop(self):
        last_stat = psutil.net_io_counters()
        while self.running:
            time.sleep(1)
            if not self.running: break
            current_stat = psutil.net_io_counters()
            bytes_recv_delta = current_stat.bytes_recv - last_stat.bytes_recv
            bytes_sent_delta = current_stat.bytes_sent - last_stat.bytes_sent
            self.bytes_received_agg += bytes_recv_delta
            self.bytes_sent_agg += bytes_sent_delta
            try:
                self.data_queue.put((bytes_recv_delta, bytes_sent_delta))
            except queue.Full:
                pass
            last_stat = current_stat
            current_time = time.time()
            if current_time - self.last_log_time >= 60:
                self._log_to_database()
                self.last_log_time = current_time
import os
import sys
import time
import socket
import threading
import webbrowser
from app.config import Config
from app import create_app
from app.routes.api import get_last_heartbeat


def find_available_port(preferred=12233, max_attempts=10):
    for offset in range(max_attempts):
        port = preferred + offset
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.bind(('127.0.0.1', port))
            s.close()
            return port
        except OSError:
            continue
    return None


def wait_for_server(url, timeout=30):
    import requests
    start = time.time()
    while time.time() - start < timeout:
        try:
            resp = requests.get(url, timeout=1)
            if resp.status_code == 200:
                return True
        except Exception:
            pass
        time.sleep(0.5)
    return False


class HeartbeatMonitor:
    def __init__(self, timeout=10):
        self.timeout = timeout
        self._stop = False

    def run(self):
        while not self._stop:
            time.sleep(2)
            elapsed = time.time() - get_last_heartbeat()
            if elapsed > self.timeout:
                print(f"[TrendRadar] Browser heartbeat lost ({elapsed:.0f}s), shutting down...")
                os._exit(0)

    def stop(self):
        self._stop = True


def main():
    print("[TrendRadar] Starting...")

    Config.init()

    app = create_app()

    port = find_available_port(12233)
    if port is None:
        print("[TrendRadar] Error: No available port found.")
        sys.exit(1)

    url = f"http://127.0.0.1:{port}"

    # Start Flask in background thread
    flask_thread = threading.Thread(
        target=lambda: app.run(host='127.0.0.1', port=port, debug=False, use_reloader=False),
        daemon=True
    )
    flask_thread.start()

    # Wait for server
    print(f"[TrendRadar] Waiting for server on {url}...")
    if not wait_for_server(f"{url}/api/heartbeat", timeout=30):
        print("[TrendRadar] Error: Server failed to start.")
        sys.exit(1)

    print(f"[TrendRadar] Server ready. Opening browser...")
    webbrowser.open(url)

    # Start heartbeat monitor
    monitor = HeartbeatMonitor(timeout=Config.HEARTBEAT_TIMEOUT)
    heartbeat_thread = threading.Thread(target=monitor.run, daemon=True)
    heartbeat_thread.start()

    # Start smart backfill in background
    def run_backfill():
        try:
            from app.services.collector import RSSCollector, _collection_state
            collector = RSSCollector()
            collector.smart_backfill()
            tokenizer = app.tokenizer
            processed = tokenizer.process_all_unprocessed()
            _collection_state['message'] += f'，分词处理 {processed} 篇'
        except Exception as e:
            from app.services.collector import _collection_state
            _collection_state['in_progress'] = False
            _collection_state['message'] = f'启动补采出错: {str(e)[:200]}'
            print(f"[TrendRadar] Backfill error: {e}")

    backfill_thread = threading.Thread(target=run_backfill, daemon=True)
    backfill_thread.start()

    print(f"[TrendRadar] Running at {url}")
    try:
        flask_thread.join()
    except KeyboardInterrupt:
        print("[TrendRadar] Shutting down...")
        os._exit(0)


if __name__ == '__main__':
    main()

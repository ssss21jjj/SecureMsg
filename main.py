# main.py
import threading
from server import MessageServer
from gui import GUIApp


def start_server():
    """Start the TCP server in a background daemon thread."""
    server = MessageServer()
    server.start()


if __name__ == "__main__":
    # Launch server in background thread
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()

    # Small delay to let the server bind
    import time
    time.sleep(0.8)

    # Launch GUI on main thread
    app = GUIApp()
    app.run()

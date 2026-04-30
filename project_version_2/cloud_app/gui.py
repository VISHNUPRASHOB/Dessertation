"""
Cloud Server GUI — PyQt5 Desktop Application.

Features:
  - Start/stop cloud server with mode selection (TLS / mTLS)
  - Configure host, port, and identity server address
  - Real-time connection log with color-coded messages
  - Live statistics dashboard (requests, devices, bytes)
  - Server status indicator
  - Integrated with Identity Server registration
"""

import sys
import os
import time
import subprocess
import threading
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt5 import QtWidgets, QtCore, QtGui

from config import (
    CERTS_DIR, SERVER_CERT, SERVER_KEY, CA_CERT,
    DEFAULT_SERVER_HOST, CLOUD_TLS_PORT,
    IDENTITY_PORT, BASE_DIR, LOG_DIR,
)


class ServerLogReader(QtCore.QThread):
    """Background thread that tails the server log file."""
    new_line = QtCore.pyqtSignal(str)

    def __init__(self, log_path):
        super().__init__()
        self.log_path = log_path
        self.running = True

    def run(self):
        while self.running and not os.path.exists(self.log_path):
            time.sleep(0.2)

        if not self.running:
            return

        with open(self.log_path, "r") as f:
            while self.running:
                line = f.readline()
                if line:
                    self.new_line.emit(line.strip())
                else:
                    time.sleep(0.3)

    def stop(self):
        self.running = False


class CloudServerGUI(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.server_process = None
        self.log_reader = None
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("☁️ Cloud Server — mTLS Edge-Cloud System v2")
        self.setMinimumSize(900, 700)
        self.setStyleSheet(self._stylesheet())

        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        layout = QtWidgets.QVBoxLayout(central)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        # ─── Header ────────────────────────────────────────────────────
        header = QtWidgets.QLabel("☁️  Cloud Server Control Panel")
        header.setObjectName("header")
        header.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(header)

        # ─── Status Indicator ───────────────────────────────────────────
        status_row = QtWidgets.QHBoxLayout()
        self.status_dot = QtWidgets.QLabel("●")
        self.status_dot.setStyleSheet("color: #EF4444; font-size: 24px;")
        self.status_label = QtWidgets.QLabel("Server Stopped")
        self.status_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #94A3B8;")
        status_row.addStretch()
        status_row.addWidget(self.status_dot)
        status_row.addWidget(self.status_label)
        status_row.addStretch()
        layout.addLayout(status_row)

        # ─── Configuration Panel ────────────────────────────────────────
        config_group = QtWidgets.QGroupBox("Server Configuration")
        config_group.setObjectName("config-group")
        config_layout = QtWidgets.QGridLayout()
        config_group.setLayout(config_layout)

        # Mode
        config_layout.addWidget(QtWidgets.QLabel("Security Mode:"), 0, 0)
        self.mode_combo = QtWidgets.QComboBox()
        self.mode_combo.addItems(["mTLS (Mutual TLS)", "TLS (Server Only)"])
        config_layout.addWidget(self.mode_combo, 0, 1)

        # Host
        config_layout.addWidget(QtWidgets.QLabel("Bind Address:"), 0, 2)
        self.host_input = QtWidgets.QLineEdit(DEFAULT_SERVER_HOST)
        self.host_input.setPlaceholderText("0.0.0.0")
        config_layout.addWidget(self.host_input, 0, 3)

        # Port
        config_layout.addWidget(QtWidgets.QLabel("Port:"), 1, 0)
        self.port_input = QtWidgets.QSpinBox()
        self.port_input.setRange(1024, 65535)
        self.port_input.setValue(CLOUD_TLS_PORT)
        config_layout.addWidget(self.port_input, 1, 1)

        # Identity Server
        config_layout.addWidget(QtWidgets.QLabel("Identity Server IP:"), 1, 2)
        self.identity_host_input = QtWidgets.QLineEdit(DEFAULT_SERVER_HOST)
        config_layout.addWidget(self.identity_host_input, 1, 3)

        # Identity Port
        config_layout.addWidget(QtWidgets.QLabel("Identity Port:"), 2, 0)
        self.identity_port_input = QtWidgets.QSpinBox()
        self.identity_port_input.setRange(1024, 65535)
        self.identity_port_input.setValue(IDENTITY_PORT)
        config_layout.addWidget(self.identity_port_input, 2, 1)

        layout.addWidget(config_group)

        # ─── Control Buttons ────────────────────────────────────────────
        btn_layout = QtWidgets.QHBoxLayout()

        self.start_btn = QtWidgets.QPushButton("▶  Start Server")
        self.start_btn.setObjectName("start-btn")
        self.start_btn.setMinimumHeight(48)
        self.start_btn.clicked.connect(self.start_server)
        btn_layout.addWidget(self.start_btn)

        self.stop_btn = QtWidgets.QPushButton("■  Stop Server")
        self.stop_btn.setObjectName("stop-btn")
        self.stop_btn.setMinimumHeight(48)
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop_server)
        btn_layout.addWidget(self.stop_btn)

        layout.addLayout(btn_layout)

        # ─── Stats Panel ───────────────────────────────────────────────
        stats_group = QtWidgets.QGroupBox("Live Statistics")
        stats_layout = QtWidgets.QHBoxLayout()
        stats_group.setLayout(stats_layout)

        self.stat_requests = self._make_stat_card("Total Requests", "0")
        self.stat_devices = self._make_stat_card("Unique Devices", "0")
        self.stat_bytes = self._make_stat_card("Bytes Received", "0")
        self.stat_uptime = self._make_stat_card("Uptime", "0s")

        stats_layout.addWidget(self.stat_requests)
        stats_layout.addWidget(self.stat_devices)
        stats_layout.addWidget(self.stat_bytes)
        stats_layout.addWidget(self.stat_uptime)

        layout.addWidget(stats_group)

        # ─── Log Area ──────────────────────────────────────────────────
        log_group = QtWidgets.QGroupBox("Server Log")
        log_layout = QtWidgets.QVBoxLayout()
        log_group.setLayout(log_layout)

        self.log_area = QtWidgets.QTextEdit()
        self.log_area.setReadOnly(True)
        self.log_area.setObjectName("log-area")
        self.log_area.setMinimumHeight(200)
        log_layout.addWidget(self.log_area)

        clear_btn = QtWidgets.QPushButton("Clear Log")
        clear_btn.clicked.connect(self.log_area.clear)
        log_layout.addWidget(clear_btn)

        layout.addWidget(log_group)

        # ─── Stats Timer ───────────────────────────────────────────────
        self.stats_timer = QtCore.QTimer()
        self.stats_timer.timeout.connect(self.refresh_stats)
        self.start_time = None

    def _make_stat_card(self, title, value):
        frame = QtWidgets.QFrame()
        frame.setObjectName("stat-card")
        v = QtWidgets.QVBoxLayout(frame)
        v.setAlignment(QtCore.Qt.AlignCenter)
        lbl_title = QtWidgets.QLabel(title)
        lbl_title.setStyleSheet("color: #94A3B8; font-size: 11px;")
        lbl_title.setAlignment(QtCore.Qt.AlignCenter)
        lbl_value = QtWidgets.QLabel(value)
        lbl_value.setStyleSheet("color: #F1F5F9; font-size: 22px; font-weight: bold;")
        lbl_value.setAlignment(QtCore.Qt.AlignCenter)
        lbl_value.setObjectName(f"stat-val-{title.lower().replace(' ', '-')}")
        v.addWidget(lbl_title)
        v.addWidget(lbl_value)
        frame._value_label = lbl_value
        return frame

    def log(self, msg, level="info"):
        colors = {"info": "#94A3B8", "success": "#22C55E", "error": "#EF4444", "warn": "#F59E0B"}
        color = colors.get(level, "#94A3B8")
        ts = time.strftime("%H:%M:%S")
        self.log_area.append(f'<span style="color:{color}">[{ts}] {msg}</span>')

    def start_server(self):
        mode = "mtls" if self.mode_combo.currentIndex() == 0 else "tls"
        host = self.host_input.text().strip() or DEFAULT_CLOUD_HOST
        port = self.port_input.value()
        id_host = self.identity_host_input.text().strip() or DEFAULT_IDENTITY_HOST
        id_port = self.identity_port_input.value()

        # Verify certs
        for f in [SERVER_CERT, SERVER_KEY, CA_CERT]:
            if not os.path.isfile(f):
                self.log(f"Certificate missing: {f}", "error")
                QtWidgets.QMessageBox.critical(self, "Error",
                    f"Certificate not found:\n{f}\n\nRun: python certs/generate_certs.py")
                return

        log_path = os.path.join(LOG_DIR, "cloud_server.log")
        os.makedirs(LOG_DIR, exist_ok=True)

        # Clear old log
        with open(log_path, "w") as f:
            f.write("")

        cmd = [
            sys.executable,
            os.path.join(BASE_DIR, "cloud_app", "run.py"),
            "--mode", mode,
            "--host", host,
            "--port", str(port),
            "--identity-host", id_host,
            "--identity-port", str(id_port),
        ]

        self.log(f"Starting server: {mode.upper()} on {host}:{port}", "info")

        try:
            self.server_process = subprocess.Popen(
                cmd,
                cwd=BASE_DIR,
                stdout=open(log_path, "a"),
                stderr=subprocess.STDOUT,
            )
        except Exception as e:
            self.log(f"Failed to start: {e}", "error")
            return

        # Start log reader
        self.log_reader = ServerLogReader(log_path)
        self.log_reader.new_line.connect(lambda line: self.log(line))
        self.log_reader.start()

        # Update UI
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.mode_combo.setEnabled(False)
        self.host_input.setEnabled(False)
        self.port_input.setEnabled(False)

        self.status_dot.setStyleSheet("color: #22C55E; font-size: 24px;")
        self.status_label.setText(f"Running — {mode.upper()} on port {port}")
        self.status_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #22C55E;")

        self.start_time = time.time()
        self.stats_timer.start(2000)
        self.log(f"✓ Server process started (PID: {self.server_process.pid})", "success")

    def stop_server(self):
        if self.server_process:
            self.server_process.terminate()
            try:
                self.server_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.server_process.kill()
            self.server_process = None

        if self.log_reader:
            self.log_reader.stop()
            self.log_reader.wait()
            self.log_reader = None

        self.stats_timer.stop()
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.mode_combo.setEnabled(True)
        self.host_input.setEnabled(True)
        self.port_input.setEnabled(True)

        self.status_dot.setStyleSheet("color: #EF4444; font-size: 24px;")
        self.status_label.setText("Server Stopped")
        self.status_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #94A3B8;")

        self.log("■ Server stopped", "warn")

    def refresh_stats(self):
        if self.start_time:
            elapsed = int(time.time() - self.start_time)
            mins, secs = divmod(elapsed, 60)
            self.stat_uptime._value_label.setText(f"{mins}m {secs}s")

        # Try to fetch /stats from the running server
        try:
            import requests as rq
            port = self.port_input.value()
            resp = rq.get(
                f"https://localhost:{port}/stats",
                verify=False, timeout=1,
                cert=(
                    os.path.join(CERT_DIR, "client_cert.pem"),
                    os.path.join(CERT_DIR, "client_key.pem"),
                ) if self.mode_combo.currentIndex() == 0 else None,
            )
            if resp.status_code == 200:
                data = resp.json()
                self.stat_requests._value_label.setText(str(data.get("total_requests", 0)))
                self.stat_devices._value_label.setText(str(data.get("unique_devices", 0)))
                b = data.get("total_bytes_received", 0)
                if b > 1_000_000:
                    self.stat_bytes._value_label.setText(f"{b/1_000_000:.1f} MB")
                elif b > 1_000:
                    self.stat_bytes._value_label.setText(f"{b/1_000:.1f} KB")
                else:
                    self.stat_bytes._value_label.setText(f"{b} B")
        except Exception:
            pass

    def closeEvent(self, event):
        self.stop_server()
        event.accept()

    def _stylesheet(self):
        return """
        QMainWindow {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 #0F172A, stop:1 #1E293B);
        }
        QLabel#header {
            font-size: 22px;
            font-weight: bold;
            color: #38BDF8;
            padding: 10px;
        }
        QGroupBox {
            color: #CBD5E1;
            font-weight: bold;
            border: 1px solid #334155;
            border-radius: 8px;
            margin-top: 10px;
            padding-top: 20px;
            background: rgba(30, 41, 59, 0.6);
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 15px;
            padding: 0 8px;
        }
        QLabel {
            color: #CBD5E1;
            font-size: 13px;
        }
        QLineEdit, QSpinBox, QComboBox {
            background: #1E293B;
            color: #F1F5F9;
            border: 1px solid #475569;
            border-radius: 6px;
            padding: 6px 10px;
            font-size: 13px;
        }
        QLineEdit:focus, QSpinBox:focus, QComboBox:focus {
            border-color: #38BDF8;
        }
        QPushButton#start-btn {
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #059669, stop:1 #10B981);
            color: white;
            font-weight: bold;
            font-size: 15px;
            border: none;
            border-radius: 8px;
        }
        QPushButton#start-btn:hover {
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #047857, stop:1 #059669);
        }
        QPushButton#start-btn:disabled {
            background: #374151;
            color: #6B7280;
        }
        QPushButton#stop-btn {
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #DC2626, stop:1 #EF4444);
            color: white;
            font-weight: bold;
            font-size: 15px;
            border: none;
            border-radius: 8px;
        }
        QPushButton#stop-btn:hover {
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #B91C1C, stop:1 #DC2626);
        }
        QPushButton#stop-btn:disabled {
            background: #374151;
            color: #6B7280;
        }
        QPushButton {
            background: #334155;
            color: #CBD5E1;
            border: 1px solid #475569;
            border-radius: 6px;
            padding: 8px 16px;
            font-size: 13px;
        }
        QPushButton:hover {
            background: #475569;
        }
        QTextEdit#log-area {
            background: #0F172A;
            color: #94A3B8;
            border: 1px solid #334155;
            border-radius: 6px;
            font-family: 'Consolas', 'Courier New', monospace;
            font-size: 12px;
            padding: 8px;
        }
        QFrame#stat-card {
            background: rgba(51, 65, 85, 0.5);
            border: 1px solid #475569;
            border-radius: 8px;
            padding: 10px;
            min-width: 140px;
        }
        """


def main():
    app = QtWidgets.QApplication(sys.argv)
    app.setFont(QtGui.QFont("Segoe UI", 10))
    window = CloudServerGUI()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()

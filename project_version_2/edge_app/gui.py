import sys
import os
import time
import json
import requests
from cryptography import x509
from cryptography.hazmat.backends import default_backend
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt5 import QtWidgets, QtCore, QtGui

# --- SYNC ---
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from config import (
    IDENTITY_PORT, CLOUD_TLS_PORT, CLOUD_MTLS_PORT, RESULTS_DIR, CLIENT_CERT
)
from edge_app.client import send_data

class MplCanvas(FigureCanvas):
    def __init__(self, parent=None, width=5, height=7, dpi=100):
        # 3 Subplots: Latency, Averages, Throughput
        fig = Figure(figsize=(width, height), dpi=dpi, facecolor='#0B1220')
        self.ax_latency = fig.add_subplot(311)
        self.ax_summary = fig.add_subplot(312)
        self.ax_throughput = fig.add_subplot(313)
        fig.tight_layout(pad=4.0)
        super(MplCanvas, self).__init__(fig)

class BenchmarkThread(QtCore.QThread):
    log_signal = QtCore.pyqtSignal(str)
    stats_signal = QtCore.pyqtSignal(dict)
    done_signal = QtCore.pyqtSignal(dict)

    def __init__(self, host, iterations, modes, ports):
        super().__init__()
        self.host = host; self.iterations = iterations; self.modes = modes; self.ports = ports

    def run(self):
        results = {}
        port_map = {"tls": self.ports["tls"], "mtls": self.ports["mtls"]}
        
        for mode in self.modes:
            port = port_map[mode]
            self.log_signal.emit(f"🚀 INITIATING {mode.upper()}...")
            latencies = []
            throughputs = []
            
            for i in range(self.iterations):
                start_t = time.perf_counter()
                res = send_data(self.host, port, mode=mode, 
                                identity_host=self.host, 
                                identity_port=self.ports["identity"])
                end_t = time.perf_counter()
                
                if res["status"] == "success":
                    latencies.append(res["latency_ms"])
                    # Simple throughput: 1 request / time_taken
                    tp = 1.0 / (end_t - start_t) 
                    throughputs.append(tp)
                    
                    self.stats_signal.emit({
                        "mode": mode,
                        "progress": int(((i+1)/self.iterations)*100),
                        "curr_lat": res["latency_ms"],
                        "curr_tp": tp
                    })
                    self.log_signal.emit(f"   [Pkt {i+1}] {res['latency_ms']:.2f}ms | {tp:.1f} req/s")
                time.sleep(0.01)
            
            results[mode] = {
                "latencies": latencies, 
                "throughputs": throughputs,
                "avg": sum(latencies)/len(latencies) if latencies else 0,
                "avg_tp": sum(throughputs)/len(throughputs) if throughputs else 0
            }
        self.done_signal.emit(results)

class EdgeClientGUI(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.current_analysis_data = None
        self.init_ui()
        self.check_network_timer = QtCore.QTimer()
        self.check_network_timer.timeout.connect(self.test_connection)
        self.check_network_timer.start(5000)

    def init_ui(self):
        self.setWindowTitle("Dissertation Engine — Advanced Analytics Console")
        self.setMinimumSize(1300, 1000)
        self.setStyleSheet(self._get_styles())

        central = QtWidgets.QWidget(); self.setCentralWidget(central)
        main_layout = QtWidgets.QHBoxLayout(central)

        # --- SIDEBAR (Live Telemetry) ---
        sidebar = QtWidgets.QWidget(); sidebar.setObjectName("sidebar"); sidebar.setFixedWidth(320)
        side_lyt = QtWidgets.QVBoxLayout(sidebar)
        
        side_lyt.addWidget(QtWidgets.QLabel("NODE MANAGEMENT"))
        self.host_in = QtWidgets.QLineEdit("127.0.0.1"); side_lyt.addWidget(QtWidgets.QLabel("Target IP:")); side_lyt.addWidget(self.host_in)
        
        # Port Spinners
        p_lyt = QtWidgets.QGridLayout()
        self.port_id = self._create_port_spin(IDENTITY_PORT, p_lyt, 0, "ID:")
        self.port_tls = self._create_port_spin(CLOUD_TLS_PORT, p_lyt, 1, "TLS:")
        self.port_mtls = self._create_port_spin(CLOUD_MTLS_PORT, p_lyt, 2, "mTLS:")
        side_lyt.addLayout(p_lyt)
        
        side_lyt.addSpacing(20); side_lyt.addWidget(QtWidgets.QLabel("LIVE TELEMETRY"))
        self.live_lat = self._create_stat_label("Current Latency", "-- ms")
        self.live_tp = self._create_stat_label("Current Throughput", "-- p/s")
        side_lyt.addLayout(self.live_lat["layout"]); side_lyt.addLayout(self.live_tp["layout"])
        
        side_lyt.addSpacing(20); side_lyt.addWidget(QtWidgets.QLabel("SYSTEM HEALTH"))
        self.id_status = self._create_status_row("Identity Server")
        self.cloud_status = self._create_status_row("Cloud Server")
        side_lyt.addLayout(self.id_status["layout"]); side_lyt.addLayout(self.cloud_status["layout"])

        side_lyt.addStretch()
        self.save_btn = QtWidgets.QPushButton("💾 SAVE ANALYSIS REPORT")
        self.save_btn.clicked.connect(self.save_report); self.save_btn.setEnabled(False)
        side_lyt.addWidget(self.save_btn)
        
        main_layout.addWidget(sidebar)

        # --- DASHBOARD ---
        dash = QtWidgets.QWidget(); dash_lyt = QtWidgets.QVBoxLayout(dash)
        
        self.analysis_box = QtWidgets.QGroupBox("Dissertation Assessment Matrix")
        aly_lyt = QtWidgets.QGridLayout(self.analysis_box)
        self.lbl_tls = QtWidgets.QLabel("TLS Avg: --"); self.lbl_mtls = QtWidgets.QLabel("mTLS Avg: --")
        self.lbl_cost = QtWidgets.QLabel("Security Cost Analysis: --")
        aly_lyt.addWidget(self.lbl_tls, 0, 0); aly_lyt.addWidget(self.lbl_mtls, 0, 1); aly_lyt.addWidget(self.lbl_cost, 1, 0, 1, 2)
        dash_lyt.addWidget(self.analysis_box)

        self.canvas = MplCanvas(self); dash_lyt.addWidget(self.canvas)

        ctrl = QtWidgets.QHBoxLayout()
        ctrl.addWidget(QtWidgets.QLabel("Iterations:")); self.iter_in = QtWidgets.QSpinBox(); self.iter_in.setValue(10); ctrl.addWidget(self.iter_in)
        self.run_btn = QtWidgets.QPushButton("🚀 COMMENCE FULL BENCHMARK"); self.run_btn.setObjectName("run-btn"); self.run_btn.clicked.connect(self.start_benchmark)
        ctrl.addWidget(self.run_btn); dash_lyt.addLayout(ctrl)

        self.log_box = QtWidgets.QTextEdit(); self.log_box.setReadOnly(True); self.log_box.setFixedHeight(80); dash_lyt.addWidget(self.log_box)
        self.pbar = QtWidgets.QProgressBar(); dash_lyt.addWidget(self.pbar)
        main_layout.addWidget(dash)

    def _create_port_spin(self, val, layout, row, label):
        sb = QtWidgets.QSpinBox(); sb.setRange(1, 65535); sb.setValue(val)
        layout.addWidget(QtWidgets.QLabel(label), row, 0); layout.addWidget(sb, row, 1); return sb

    def _create_stat_label(self, name, default):
        lyt = QtWidgets.QHBoxLayout(); lbl = QtWidgets.QLabel(name); val = QtWidgets.QLabel(default)
        val.setStyleSheet("color: #38BDF8; font-family: 'Consolas'; font-size: 14px;")
        lyt.addWidget(lbl); lyt.addStretch(); lyt.addWidget(val)
        return {"layout": lyt, "label": val}

    def _create_status_row(self, name):
        lyt = QtWidgets.QHBoxLayout(); lbl = QtWidgets.QLabel(name); ind = QtWidgets.QLabel("●")
        ind.setStyleSheet("color: gray; font-size: 18px;"); lyt.addWidget(lbl); lyt.addStretch(); lyt.addWidget(ind)
        return {"layout": lyt, "indicator": ind}

    def test_connection(self):
        h = self.host_in.text()
        def ok(u):
            try: return requests.get(u, verify=False, timeout=1).status_code == 200
            except: return False
        self.id_status["indicator"].setStyleSheet(f"color: {'#22C55E' if ok(f'https://{h}:{self.port_id.value()}/health') else '#EF4444'};")
        self.cloud_status["indicator"].setStyleSheet(f"color: {'#22C55E' if ok(f'https://{h}:{self.port_tls.value()}/health') else '#EF4444'};")

    def start_benchmark(self):
        self.log_box.clear(); self.run_btn.setEnabled(False); self.save_btn.setEnabled(False)
        ports = {"identity": self.port_id.value(), "tls": self.port_tls.value(), "mtls": self.port_mtls.value()}
        self.thread = BenchmarkThread(self.host_in.text(), self.iter_in.value(), ["tls", "mtls"], ports)
        self.thread.log_signal.connect(self.log_box.append)
        self.thread.stats_signal.connect(self._update_telemetry)
        self.thread.done_signal.connect(self._on_complete); self.thread.start()

    def _update_telemetry(self, data):
        self.pbar.setValue(data["progress"])
        self.live_lat["label"].setText(f"{data['curr_lat']:.2f} ms")
        self.live_tp["label"].setText(f"{data['curr_tp']:.1f} p/s")

    def _on_complete(self, results):
        self.run_btn.setEnabled(True); self.save_btn.setEnabled(True)
        self.current_analysis_data = results
        ax1 = self.canvas.ax_latency; ax2 = self.canvas.ax_summary; ax3 = self.canvas.ax_throughput
        ax1.clear(); ax2.clear(); ax3.clear()
        
        if "tls" in results and "mtls" in results:
            t = results["tls"]["avg"]; m = results["mtls"]["avg"]
            self.lbl_tls.setText(f"TLS Avg: {t:.2f} ms"); self.lbl_mtls.setText(f"mTLS Avg: {m:.2f} ms")
            self.lbl_cost.setText(f"Performance Overhead: {m-t:.2f} ms ({((m-t)/t)*100 if t>0 else 0:.1f}%)")
            
            # Graph 1: Latency (Lines)
            ax1.plot(results["tls"]["latencies"], label="Standard TLS", color="#38BDF8", marker='o')
            ax1.plot(results["mtls"]["latencies"], label="Mutual TLS", color="#FB7185", marker='s', ls='--')
            ax1.set_title("Response Latency Flow (ms)", color="white")
            
            # Graph 2: Throughput (Lines) - NEW
            ax3.plot(results["tls"]["throughputs"], label="TLS Throughput", color="#38BDF8", alpha=0.6)
            ax3.plot(results["mtls"]["throughputs"], label="mTLS Throughput", color="#FB7185", alpha=0.6)
            ax3.set_title("Data Throughput Matrix (Pkts/Sec)", color="white")
            
            # Graph 3: Comparison (Bars)
            ax2.bar(["TLS Avg", "mTLS Avg"], [t, m], color=["#38BDF8", "#FB7185"])
            ax2.set_title("Aggregate Security Cost", color="white")

        for ax in [ax1, ax2, ax3]:
            ax.set_facecolor('#0B1220'); ax.tick_params(colors='white'); ax.legend(prop={'size': 8})
        self.canvas.draw()

    def save_report(self):
        path, _ = QtWidgets.QFileDialog.getSaveFileName(self, "Save Analysis Report", "Analysis_Results.png", "Images (*.png)")
        if path:
            self.canvas.figure.savefig(path, facecolor='#0B1220')
            QtWidgets.QMessageBox.information(self, "Saved", "Analysis report has been exported successfully.")

    def _get_styles(self):
        return """
        QMainWindow { background-color: #0B1220; }
        QWidget#sidebar { background-color: #010409; border-right: 1px solid #1E293B; padding: 15px; }
        QLabel { color: #94A3B8; font-weight: bold; font-size: 11px; }
        QGroupBox { color: #38BDF8; font-weight: bold; border: 1px solid #1E293B; padding-top: 15px; background-color: #0D1117; }
        QPushButton#run-btn { background-color: #238636; color: white; font-weight: bold; padding: 10px; }
        QPushButton { background-color: #21262D; color: white; border: 1px solid #30363D; padding: 5px; border-radius: 4px; }
        QTextEdit { background-color: #010409; color: #38BDF8; font-family: 'Consolas'; border: 1px solid #1E293B; }
        QLineEdit, QSpinBox { background-color: #161B22; color: white; border: 1px solid #30363D; padding: 4px; }
        QProgressBar { background-color: #161B22; border: 1px solid #30363D; height: 10px; }
        QProgressBar::chunk { background-color: #38BDF8; }
        """

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = EdgeClientGUI()
    window.show()
    sys.exit(app.exec_())

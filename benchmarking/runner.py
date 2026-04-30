import subprocess
import time
import json
import os
import sys

SCRIPTS_DIR = r"E:\2026\Dessertation\Dessertation"
SERVER_RUNNER = os.path.join(SCRIPTS_DIR, "cloud_server", "run_server.py")
CLIENT_RUNNER = os.path.join(SCRIPTS_DIR, "edge_client", "client.py")
RESULTS_PATH = os.path.join(SCRIPTS_DIR, "results", "performance_analysis.json")


def benchmark_mode(
    mode: str,
    iterations: int = 100,
    payload_type: str = "json",
    file_path: str | None = None,
    devices: int = 1,
):
    print(
        f"--- Starting benchmark for {mode.upper()} "
        f"(payload_type={payload_type}, devices={devices}) ---"
    )

    # Run the server in the specified mode
    server_log_path = os.path.join(SCRIPTS_DIR, "results", f"server_{mode}.log")
    os.makedirs(os.path.dirname(server_log_path), exist_ok=True)
    server_log = open(server_log_path, "w")
    server_process = subprocess.Popen(
        ["python", SERVER_RUNNER, mode],
        cwd=os.path.join(SCRIPTS_DIR, "cloud_server"),
        stdout=server_log,
        stderr=server_log,
    )

    # Wait for the server to be ready
    import requests

    max_retries = 30
    for i in range(max_retries):
        try:
            time.sleep(0.5)
            if mode == "mtls":
                cert_dir = os.path.join(SCRIPTS_DIR, "certs")
                requests.get(
                    "https://localhost:8443/health",
                    verify=False,
                    cert=(
                        os.path.join(cert_dir, "client_cert.pem"),
                        os.path.join(cert_dir, "client_key.pem"),
                    ),
                    timeout=1,
                )
            else:
                requests.get("https://localhost:8443/health", verify=False, timeout=1)
            print("Server is up.")
            sys.stdout.flush()
            break
        except Exception:
            if i == max_retries - 1:
                print("Server failed to start in time.")
                server_process.terminate()
                return None
            continue

    # Collect results
    latencies = []

    # For file-based benchmarks we can derive throughput from known file size
    file_size = None
    if payload_type == "file" and file_path and os.path.isfile(file_path):
        file_size = os.path.getsize(file_path)

    for i in range(iterations):
        print(f"[{mode.upper()}] Iteration {i+1}/{iterations}...", end="\r")
        sys.stdout.flush()

        try:
            device_index = (i % max(devices, 1)) + 1
            device_id = f"edge-device-{device_index}"

            cmd = ["python", CLIENT_RUNNER, mode, payload_type]
            if payload_type == "file":
                if not file_path:
                    raise ValueError("file_path must be provided for file payload_type")
                cmd.append(file_path)
                cmd.append(device_id)
            else:
                cmd.append(device_id)

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
            )

            output = result.stdout
            # Extract latency from output like "... Latency: 45.23 ms"
            if "Latency:" in output:
                parts = output.split("Latency:")[1].split("ms")[0].strip()
                latencies.append(float(parts))
        except Exception as e:
            print(f"Error in iteration {i+1}: {e}")

    # Stop the server
    server_process.terminate()
    server_process.wait()

    if latencies:
        avg = sum(latencies) / len(latencies)
        result = {
            "mode": mode,
            "iterations": len(latencies),
            "average_latency": avg,
            "min": min(latencies),
            "max": max(latencies),
            "latencies": latencies,
            "payload_type": payload_type,
            "devices": devices,
        }
        if file_size and avg > 0:
            # Average throughput over all iterations in KB/s
            avg_throughput_kbps = (file_size / 1024.0) / (avg / 1000.0)
            result["file_size_bytes"] = file_size
            result["average_throughput_kbps"] = avg_throughput_kbps

        print(
            f"Benchmark finished: {mode.upper()} "
            f"Average Latency: {avg:.2f} ms"
        )
        return result
    return None


def run_all_benchmarks(
    iterations: int = 10,
    payload_type: str = "json",
    file_path: str | None = None,
    devices: int = 1,
):
    tls_results = benchmark_mode(
        "tls",
        iterations=iterations,
        payload_type=payload_type,
        file_path=file_path,
        devices=devices,
    )
    # Important to wait a bit between modes to release ports
    time.sleep(5)
    mtls_results = benchmark_mode(
        "mtls",
        iterations=iterations,
        payload_type=payload_type,
        file_path=file_path,
        devices=devices,
    )

    overhead_ms = 0
    overhead_percentage = 0
    if tls_results and mtls_results and tls_results["average_latency"] > 0:
        overhead_ms = mtls_results["average_latency"] - tls_results["average_latency"]
        overhead_percentage = (
            (mtls_results["average_latency"] / tls_results["average_latency"]) - 1
        ) * 100

    final_results = {
        "timestamp": time.ctime(),
        "iterations": iterations,
        "payload_type": payload_type,
        "file_path": file_path,
        "devices": devices,
        "tls": tls_results,
        "mtls": mtls_results,
        "overhead_ms": overhead_ms,
        "overhead_percentage": overhead_percentage,
    }

    os.makedirs(os.path.dirname(RESULTS_PATH), exist_ok=True)
    with open(RESULTS_PATH, "w") as f:
        json.dump(final_results, f, indent=4)

    print(
        f"--- All benchmarks completed. Results saved to {RESULTS_PATH} ---"
    )
    print(
        f"Observed Authentication Overhead: {final_results['overhead_ms']:.2f} ms "
        f"({final_results['overhead_percentage']:.2f}%)"
    )


if __name__ == "__main__":
    # Simple CLI wrapper; for more complex control you can import and call run_all_benchmarks
    # python runner.py [iterations] [payload_type] [file_path_if_file] [devices]
    iterations = 10
    payload_type = "json"
    file_path = None
    devices = 1

    if len(sys.argv) > 1:
        iterations = int(sys.argv[1])
    if len(sys.argv) > 2:
        payload_type = sys.argv[2].lower()
    if payload_type == "file":
        if len(sys.argv) > 3:
            file_path = sys.argv[3]
        if len(sys.argv) > 4:
            devices = int(sys.argv[4])
    else:
        if len(sys.argv) > 3:
            devices = int(sys.argv[3])

    run_all_benchmarks(
        iterations=iterations,
        payload_type=payload_type,
        file_path=file_path,
        devices=devices,
    )

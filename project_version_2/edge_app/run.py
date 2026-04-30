"""
Edge Client CLI Runner — sends data to Cloud Server.

Usage:
    python run.py --server-ip 192.168.1.100 --mode mtls --iterations 10
    python run.py --server-ip 192.168.1.100 --mode tls --payload file --file report.pdf
    python run.py --server-ip 192.168.1.100 --mode mtls --iterations 5 --device-id pi-sensor-01

All options:
    --server-ip       Cloud server IP address (required)
    --server-port     Cloud server port (default: 8443)
    --identity-ip     Identity server IP address (default: same as server-ip)
    --identity-port   Identity server port (default: 5505)
    --mode            tls or mtls (default: mtls)
    --iterations      Number of benchmark iterations (default: 10)
    --payload         json or file (default: json)
    --file            File path for upload benchmark
    --device-id       Custom device identifier
    --output          Save results to JSON file
"""

import argparse
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from edge_app.client import run_benchmark, send_data
from config import (
    DEFAULT_CLOUD_PORT, DEFAULT_IDENTITY_HOST, DEFAULT_IDENTITY_PORT,
    RESULTS_DIR,
)


def main():
    parser = argparse.ArgumentParser(
        description="Edge Client — Secure mTLS Communication",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--server-ip", required=True, help="Cloud Server IP address")
    parser.add_argument("--server-port", type=int, default=DEFAULT_CLOUD_PORT, help="Cloud Server port")
    parser.add_argument("--identity-ip", default=None, help="Identity Server IP (default: same as server-ip)")
    parser.add_argument("--identity-port", type=int, default=DEFAULT_IDENTITY_PORT, help="Identity Server port")
    parser.add_argument("--mode", choices=["tls", "mtls"], default="mtls", help="Security mode")
    parser.add_argument("--iterations", type=int, default=10, help="Benchmark iterations")
    parser.add_argument("--payload", choices=["json", "file"], default="json", help="Payload type")
    parser.add_argument("--file", default=None, help="File path for upload benchmark")
    parser.add_argument("--device-id", default="edge-device-1", help="Device identifier")
    parser.add_argument("--output", default=None, help="Save results to JSON file")
    parser.add_argument("--single", action="store_true", help="Send a single request (no benchmark)")

    args = parser.parse_args()

    identity_ip = args.identity_ip or args.server_ip

    if args.payload == "file" and not args.file:
        parser.error("--file is required when --payload is 'file'")

    if args.single:
        # Single request mode
        result = send_data(
            server_host=args.server_ip,
            server_port=args.server_port,
            mode=args.mode,
            payload_type=args.payload,
            file_path=args.file,
            device_id=args.device_id,
            identity_host=identity_ip,
            identity_port=args.identity_port,
        )
        if result:
            print(json.dumps(result, indent=2))
    else:
        # Benchmark mode
        results = run_benchmark(
            server_host=args.server_ip,
            server_port=args.server_port,
            mode=args.mode,
            iterations=args.iterations,
            payload_type=args.payload,
            file_path=args.file,
            device_id=args.device_id,
            identity_host=identity_ip,
            identity_port=args.identity_port,
        )

        # Save results
        output_path = args.output or os.path.join(RESULTS_DIR, f"benchmark_{args.mode}.json")
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w") as f:
            json.dump(results, f, indent=4)
        print(f"\n[SAVED] Results saved to: {output_path}")


if __name__ == "__main__":
    main()

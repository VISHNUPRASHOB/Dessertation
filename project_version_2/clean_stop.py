import os
import subprocess
import sys

def kill_port(port):
    """Surgically kill only the process on a specific port."""
    try:
        # Get the PID of the process on that port
        output = subprocess.check_output(f"netstat -aon | findstr LISTENING | findstr :{port}", shell=True).decode()
        for line in output.splitlines():
            parts = line.strip().split()
            if len(parts) > 4:
                pid = parts[-1]
                if pid != "0" and pid != str(os.getpid()): # Don't kill ourselves
                    print(f"[CLEANUP] Removing stale server (PID {pid}) on port {port}...")
                    subprocess.run(f"taskkill /F /PID {pid}", shell=True, capture_output=True)
    except Exception:
        pass

def main():
    print("--- SURGICAL PORT CLEANUP ---")
    # Only kill these specific ports
    target_ports = [5505, 5510, 5515, 8443, 8444]
    for p in target_ports:
        kill_port(p)
    print("--- PORTS CLEARED ---")

if __name__ == "__main__":
    main()

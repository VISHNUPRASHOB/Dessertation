import sys
import os
import subprocess
import time

# --- ADD PROJECT ROOT TO PATH ---
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

from config import (
    IDENTITY_PORT, CLOUD_TLS_PORT, CLOUD_MTLS_PORT
)

def launch_all_local():
    """Start Identity Server + Two Cloud Servers with detailed logging."""
    print("=" * 60)
    print("🚀 DUAL-SERVER STACK LAUNCHER")
    print(f"  Identity: {IDENTITY_PORT} | TLS: {CLOUD_TLS_PORT} | mTLS: {CLOUD_MTLS_PORT}")
    print("=" * 60)
    
    # 0. Clean Old Processes
    print("[0/3] Stopping stale servers...")
    subprocess.run([sys.executable, "clean_stop.py"], capture_output=True)
    time.sleep(2)

    log_dir = os.path.join(PROJECT_DIR, "logs")
    os.makedirs(log_dir, exist_ok=True)
    
    env = os.environ.copy()
    env["PYTHONPATH"] = PROJECT_DIR + os.pathsep + env.get("PYTHONPATH", "")

    procs = []
    
    try:
        # 1. Identity
        print(f"[1/3] Starting Identity Server on {IDENTITY_PORT}...")
        f1 = open(os.path.join(log_dir, "identity.log"), "w")
        procs.append(subprocess.Popen([sys.executable, "identity_server/run.py"], 
                                    cwd=PROJECT_DIR, env=env, stdout=f1, stderr=f1))
        time.sleep(5) 

        # 2. TLS
        print(f"[2/3] Starting Cloud TLS Server on {CLOUD_TLS_PORT}...")
        f2 = open(os.path.join(log_dir, "cloud_tls.log"), "w")
        procs.append(subprocess.Popen([sys.executable, "cloud_app/run.py", "--mode", "tls", "--port", str(CLOUD_TLS_PORT), "--identity-port", str(IDENTITY_PORT)], 
                                    cwd=PROJECT_DIR, env=env, stdout=f2, stderr=f2))
        time.sleep(5) 

        # 3. mTLS
        print(f"[3/3] Starting Cloud mTLS Server on {CLOUD_MTLS_PORT}...")
        f3 = open(os.path.join(log_dir, "cloud_mtls.log"), "w")
        procs.append(subprocess.Popen([sys.executable, "cloud_app/run.py", "--mode", "mtls", "--port", str(CLOUD_MTLS_PORT), "--identity-port", str(IDENTITY_PORT)], 
                                    cwd=PROJECT_DIR, env=env, stdout=f3, stderr=f3))
        
        print("\n[SUCCESS] All servers launched. Leave this window open!")
        print(f"Check logs in: {log_dir}")
        
        # Keep running
        while True:
            for i, p in enumerate(procs):
                if p.poll() is not None:
                    name = ["Identity", "TLS", "mTLS"][i]
                    print(f"!! CRITICAL: {name} Server crashed. check logs/{name.lower()}.log")
                    return
            time.sleep(2)

    except KeyboardInterrupt:
        print("\nStopping...")
        for p in procs: p.terminate()

if __name__ == "__main__":
    launch_all_local()

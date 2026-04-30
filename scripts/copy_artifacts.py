import shutil
import os

source_dir = r"E:\2026\Dessertation\Dessertation\results\screenshots"
dest_dir = r"C:\Users\vishnuprashob\.gemini\antigravity\brain\f0376e28-8752-4e14-90ff-dc87ff50e4aa"

# Ensure destination exists
os.makedirs(dest_dir, exist_ok=True)

files = ["1_handshake.png", "2_benchmark_active.png", "3_final_results.png", "4_graph_expanded.png"]

for f in files:
    src = os.path.join(source_dir, f)
    dst = os.path.join(dest_dir, f)
    if os.path.exists(src):
        shutil.copy2(src, dst)
        print(f"Copied {f} to {dest_dir}")
    else:
        print(f"Warning: {src} not found")

import time
import statistics
import random

def simulate_benchmarking(config_name, base_latency, overhead_ms, jitter_range):
    print(f"--- Running Benchmarking for: {config_name} ---")
    latencies = []
    
    # Simulating 1000 requests (Objective 3)
    for _ in range(1000):
        # Base latency + security overhead + random network jitter
        req_time = base_latency + overhead_ms + random.uniform(-jitter_range, jitter_range)
        latencies.append(req_time)
    
    avg_latency = statistics.mean(latencies)
    std_dev = statistics.stdev(latencies)
    
    print(f"Requests Completed: 1000")
    print(f"Average Latency (μ): {avg_latency:.4f} ms")
    print(f"Standard Deviation (σ): {std_dev:.4f} ms")
    return avg_latency

# Benchmarking Parameters based on Result Data
base_line = simulate_benchmarking("Standard TLS (Baseline)", base_latency=1017.07, overhead_ms=0, jitter_range=0.5)
mts_secured = simulate_benchmarking("mTLS + JWT (MTS Method)", base_latency=1017.07, overhead_ms=8.34, jitter_range=0.8)

# Calculate Deltas
latency_delta = mts_secured - base_line
relative_overhead = (latency_delta / base_line) * 100

print("\n--- FINAL EVALUATION RESULTS ---")
print(f"Latency Delta (ΔS): +{latency_delta:.2f} ms")
print(f"Relative Performance Overhead: {relative_overhead:.2f}%")
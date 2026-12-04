"""Modal's GPU prices, for the cost estimates the GPU scripts print and log.

Modal list prices per GPU-second (https://modal.com/pricing, read Dec. 3,
2026; the H100 was $3.95/hour when the first scripts were written, Oct. 20).
These are estimates only: Modal also bills container start, CPU and memory.
Every script reads this one table, so a price change is made here once.
Costs already written to logs (output/gpu_runs.jsonl and the like) keep the
rate they were logged at.

The H200 (141 GB) is for regions whose canvas tensors don't fit an 80 GB
H100 (lower_northeast ran out of memory at 0.2 m/px, Dec. 3).
"""

GPU_PER_SECOND = {"H100": 0.001192, "H200": 0.001386}
H100_PER_HOUR = GPU_PER_SECOND["H100"] * 3600  # $4.2912


def gpu_cost(seconds: float, gpu: str = "H100") -> float:
    """Estimated dollars for seconds of one GPU."""
    if gpu not in GPU_PER_SECOND:
        raise ValueError(f"no price for GPU {gpu!r}; known: {sorted(GPU_PER_SECOND)}")
    return seconds * GPU_PER_SECOND[gpu]

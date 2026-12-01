"""Module 0: check that PyTorch sees the GPU and can do maths on it.

uv run --group gpu python scripts/check_gpu.py
"""

import time

import torch

from mini_gpt.device import describe, pick_device


def main() -> None:
    for key, value in describe().items():
        print(f"{key:>14}: {value}")

    device = pick_device()
    x = torch.randn(4096, 4096, device=device)
    (x @ x).sum().item()  # warm-up: the first call also compiles GPU kernels
    started = time.perf_counter()
    for _ in range(10):
        y = x @ x
    y.sum().item()  # .item() waits for the GPU to finish
    seconds = (time.perf_counter() - started) / 10
    tflops = 2 * 4096**3 / seconds / 1e12
    print(f"{'matmul':>14}: 4096×4096 on {device} in {seconds * 1000:.1f} ms ({tflops:.1f} TFLOPS)")


if __name__ == "__main__":
    main()

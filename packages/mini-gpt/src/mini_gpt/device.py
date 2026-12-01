"""Which device to run on. ROCm builds of PyTorch (AMD GPUs) answer to "cuda" too."""

import torch


def pick_device(requested: str = "auto") -> torch.device:
    """ "auto" → the GPU if there is one, otherwise the CPU."""
    if requested == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    return torch.device(requested)


def describe() -> dict:
    """What PyTorch can see: version, GPU backend and GPU name."""
    info = {
        "torch": torch.__version__,
        "backend": "rocm" if torch.version.hip else "cuda" if torch.version.cuda else "cpu",
        "gpu_available": torch.cuda.is_available(),
    }
    if info["gpu_available"]:
        info["gpu"] = torch.cuda.get_device_name(0)
        info["gpu_memory_gb"] = round(torch.cuda.get_device_properties(0).total_memory / 1e9, 1)
    return info

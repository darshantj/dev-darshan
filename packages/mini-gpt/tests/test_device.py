import pytest

torch = pytest.importorskip("torch")  # skips the file when torch isn't installed (as in CI)

from mini_gpt.device import describe, pick_device


def test_pick_device():
    assert pick_device("cpu") == torch.device("cpu")
    assert pick_device("auto").type in {"cpu", "cuda"}


def test_describe_reports_backend():
    info = describe()
    assert info["backend"] in {"rocm", "cuda", "cpu"}
    assert ("gpu" in info) == info["gpu_available"]

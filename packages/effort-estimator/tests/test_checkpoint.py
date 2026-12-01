import pytest

torch = pytest.importorskip("torch")

from effort_estimator.checkpoint import load_checkpoint, save_checkpoint
from effort_estimator.mlp import MLP


def test_round_trip(tmp_path):
    model = MLP(4, [3], 2)
    path = tmp_path / "nested" / "m.pt"
    save_checkpoint(path, "bow", model.state_dict(), model_config={"hidden": [3]}, note="hi")

    payload = load_checkpoint(path, kind="bow")
    assert payload["model_config"] == {"hidden": [3]} and payload["note"] == "hi"
    copy = MLP(4, [3], 2)
    copy.load_state_dict(payload["state_dict"])
    x = torch.randn(2, 4)
    assert torch.equal(copy(x), model(x))


def test_wrong_kind_raises(tmp_path):
    path = tmp_path / "m.pt"
    save_checkpoint(path, "gpt-lm", {})
    with pytest.raises(ValueError, match="expected a 'gpt'"):
        load_checkpoint(path, kind="gpt")

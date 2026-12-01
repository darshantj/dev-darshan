import pandas as pd
import pytest

torch = pytest.importorskip("torch")

from effort_estimator.bow import Vocabulary
from effort_estimator.buckets import BUCKET_LABELS
from effort_estimator.checkpoint import save_checkpoint
from effort_estimator.estimator import bucket_points, load_estimator
from effort_estimator.mlp import MLP

TRAIN = pd.DataFrame(
    {
        "text": ["fix typo", "fix bug in login", "migrate the build", "redesign the editor"],
        "storypoint": [1, 2, 8, 13],
        "bucket": ["XS", "S", "L", "XL"],
    }
)


def test_bucket_points_are_medians_per_bucket():
    df = pd.DataFrame({"bucket": ["S", "S", "S", "M"], "storypoint": [2, 3, 3, 5]})
    assert bucket_points(df) == {"S": 3.0, "M": 5.0}


@pytest.fixture
def checkpoint(tmp_path):
    vocab = Vocabulary.build(TRAIN["text"].tolist(), min_count=1)
    model = MLP(len(vocab), [8], len(BUCKET_LABELS))
    path = tmp_path / "bow.pt"
    save_checkpoint(
        path,
        "bow",
        model.state_dict(),
        name="tiny bow",
        model_config={"in_features": len(vocab), "hidden": [8], "out_features": 6},
        vocab=vocab.to_dict(),
        bucket_points=bucket_points(TRAIN),
    )
    return path, model


def test_loaded_model_gives_the_same_logits(checkpoint):
    path, original = checkpoint
    est = load_estimator(path, device="cpu")
    x = torch.randn(3, original.layers[0].in_features)
    assert torch.equal(est.model(x), original.eval()(x))
    assert est.name == "tiny bow"


def test_predict_and_estimate(checkpoint):
    est = load_estimator(checkpoint[0], device="cpu")
    preds = est.predict(TRAIN)
    assert len(preds) == 4 and set(preds) <= set(BUCKET_LABELS)

    pred = est.estimate("Fix the &amp; typo", "{code}x{code}")  # raw text is cleaned first
    assert pred.bucket in BUCKET_LABELS
    assert sum(pred.probabilities.values()) == pytest.approx(1.0, abs=1e-5)
    assert pred.confidence == max(pred.probabilities.values())
    assert pred.points == bucket_points(TRAIN).get(pred.bucket)


def test_wrong_kind_raises(tmp_path):
    path = tmp_path / "lm.pt"
    save_checkpoint(path, "gpt-lm", {})
    with pytest.raises(ValueError, match="expected a 'bow'"):
        load_estimator(path, device="cpu")

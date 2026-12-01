import math

import pytest

torch = pytest.importorskip("torch")

import torch.nn.functional as F

from effort_estimator.from_scratch import cross_entropy, softmax


def test_softmax_matches_pytorch_and_rows_sum_to_one():
    torch.manual_seed(0)
    x = torch.randn(4, 6)
    assert torch.allclose(softmax(x), torch.softmax(x, dim=-1), atol=1e-6)
    assert torch.allclose(softmax(x).sum(dim=-1), torch.ones(4))


def test_softmax_big_logits_do_not_overflow():
    # Without subtracting the max, exp(1000) = inf and inf / inf = nan.
    probs = softmax(torch.tensor([1000.0, 1001.0, 1002.0]))
    assert not torch.isnan(probs).any()
    assert torch.allclose(probs, torch.softmax(torch.tensor([0.0, 1.0, 2.0]), dim=-1))


def test_cross_entropy_matches_pytorch():
    torch.manual_seed(1)
    logits, targets = torch.randn(8, 6), torch.randint(0, 6, (8,))
    assert torch.allclose(cross_entropy(logits, targets), F.cross_entropy(logits, targets))


def test_uniform_logits_give_log_of_class_count():
    # Equal logits → every class gets 1/6 → loss = -log(1/6) = log(6)
    loss = cross_entropy(torch.zeros(5, 6), torch.tensor([0, 1, 2, 3, 4]))
    assert math.isclose(loss.item(), math.log(6), rel_tol=1e-6)


def test_weighted_matches_pytorch():
    torch.manual_seed(2)
    logits, targets = torch.randn(10, 6), torch.randint(0, 6, (10,))
    w = torch.tensor([0.5, 1.0, 2.0, 3.0, 4.0, 8.0])
    expected = F.cross_entropy(logits, targets, weight=w)
    assert torch.allclose(cross_entropy(logits, targets, weight=w), expected)


def test_confident_and_right_is_near_zero_confident_and_wrong_is_large():
    logits = torch.tensor([[20.0, 0, 0, 0, 0, 0]])
    assert cross_entropy(logits, torch.tensor([0])).item() < 1e-6
    assert cross_entropy(logits, torch.tensor([1])).item() > 15


def test_shape_mismatch_raises():
    with pytest.raises(ValueError):
        cross_entropy(torch.zeros(3, 6), torch.zeros(4, dtype=torch.long))

import pytest

torch = pytest.importorskip("torch")  # skips the file when torch isn't installed (as in CI)

from torch import nn

from effort_estimator.mlp import MLP


def count_parameters(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters())


def test_output_shape():
    model = MLP(100, [16], 6)
    assert model(torch.randn(5, 100)).shape == (5, 6)


def test_parameter_count_iris():
    # 4→8: 4*8 + 8 = 40, 8→9: 8*9 + 9 = 81, 9→3: 9*3 + 3 = 30 → 40 + 81 + 30 = 151
    assert count_parameters(MLP(4, [8, 9], 3)) == 151


def test_parameter_count_first_estimator():
    # 5000→64: 5000*64 + 64 = 320,064, 64→6: 64*6 + 6 = 390 → 320,454
    assert count_parameters(MLP(5000, [64], 6)) == 320_454


def test_no_hidden_layers_is_one_linear():
    model = MLP(4, [], 3)
    linears = [m for m in model.modules() if isinstance(m, nn.Linear)]
    assert len(linears) == 1
    assert not any(isinstance(m, nn.ReLU) for m in model.modules())
    # 4*3 weights + 3 biases = 15
    assert count_parameters(model) == 15


def test_no_relu_after_the_last_layer():
    model = MLP(4, [8, 9], 3)
    assert isinstance(model.layers[-1], nn.Linear)


def test_outputs_are_logits():
    torch.manual_seed(0)
    logits = MLP(10, [16], 6)(torch.randn(8, 10))
    # Probabilities would be non-negative and sum to 1 per row; logits are neither.
    sums_to_one = torch.allclose(logits.sum(dim=1), torch.ones(8))
    assert (logits < 0).any() or not sums_to_one


def test_same_seed_same_model():
    x = torch.randn(3, 20)
    torch.manual_seed(41)
    first = MLP(20, [8], 6)
    torch.manual_seed(41)
    second = MLP(20, [8], 6)
    assert torch.equal(first(x), second(x))


def test_gradients_reach_every_layer():
    model = MLP(10, [16, 8], 6)
    params = list(model.parameters())
    assert len(params) == 6  # weight + bias for each of the 3 Linear layers; 0 with a plain list
    model(torch.randn(4, 10)).sum().backward()
    for p in params:
        assert p.grad is not None


@pytest.mark.parametrize(
    ("in_features", "hidden", "out_features"),
    [(0, [8], 6), (10, [0], 6), (10, [8, 0], 6), (10, [8], 0), (-1, [], 6)],
)
def test_invalid_sizes_raise(in_features, hidden, out_features):
    with pytest.raises(ValueError):
        MLP(in_features, hidden, out_features)

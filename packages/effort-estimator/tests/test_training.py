import pytest

torch = pytest.importorskip("torch")

from effort_estimator.mlp import MLP
from effort_estimator.training import (
    TrainConfig,
    iterate_batches,
    predict_logits,
    score,
    train_classifier,
)


def make_separable(n_per_class: int = 40, seed: int = 0):
    """6 classes; feature i is large exactly when the class is i. Easy to learn."""
    g = torch.Generator().manual_seed(seed)
    y = torch.arange(6).repeat(n_per_class)
    X = torch.randn(len(y), 6, generator=g) * 0.1
    X[torch.arange(len(y)), y] += 3.0
    return X, y


def test_iterate_batches_covers_every_row_once():
    x = torch.arange(10)
    batches = list(iterate_batches((x, x * 2), batch_size=4))
    assert [len(b[0]) for b in batches] == [4, 4, 2]
    assert torch.equal(torch.cat([b[0] for b in batches]), x)
    assert all(torch.equal(b[1], b[0] * 2) for b in batches)  # rows stay aligned


def test_shuffled_batches_are_repeatable_with_a_seed():
    x = torch.arange(20)

    def order(seed):
        g = torch.Generator().manual_seed(seed)
        return torch.cat([b[0] for b in iterate_batches((x,), 6, shuffle=True, generator=g)])

    assert torch.equal(order(1), order(1))
    assert not torch.equal(order(1), x)
    assert sorted(order(1).tolist()) == x.tolist()


def test_mismatched_row_counts_raise():
    with pytest.raises(ValueError):
        list(iterate_batches((torch.zeros(3), torch.zeros(4)), 2))


def test_learns_an_easy_problem_and_keeps_the_best_epoch():
    X, y = make_separable()
    torch.manual_seed(0)
    model = MLP(6, [16], 6)
    result = train_classifier(
        model, (X, y), (X, y), TrainConfig(epochs=30, lr=1e-2), log=lambda s: None
    )
    assert result.best_val_macro_f1 > 0.95
    # The model holds the best epoch's weights: re-scoring gives the recorded best.
    assert score(predict_logits(model, (X,)), y)["macro_f1"] == pytest.approx(
        result.best_val_macro_f1
    )


def test_early_stopping_with_no_learning():
    X, y = make_separable()
    model = MLP(6, [], 6)
    config = TrainConfig(epochs=50, lr=0.0, patience=2)  # lr 0: nothing ever improves
    result = train_classifier(model, (X, y), (X, y), config, log=lambda s: None)
    assert len(result.history) == 1 + config.patience
    assert result.best_epoch == 1


def test_predict_logits_restores_training_mode():
    model = MLP(6, [4], 6)
    model.train()
    logits = predict_logits(model, (torch.randn(5, 6),), batch_size=2)
    assert logits.shape == (5, 6)
    assert model.training

"""The training loop for size classifiers, shared by the bag-of-words MLP and the GPT.

Any model works as long as model(*inputs) returns (B, num_classes) logits:
    MLP:            inputs = (X,)              X: (N, vocab) floats
    GPTClassifier:  inputs = (ids, lengths)    ids: (N, T) token IDs, lengths: (N,)
"""

import math
import time
from collections.abc import Callable, Iterator
from dataclasses import asdict, dataclass, field

import torch
import torch.nn.functional as F
from torch import nn

from effort_estimator.buckets import BUCKET_LABELS
from effort_estimator.metrics import accuracy, macro_f1, within_one_accuracy


def pick_device(requested: str = "auto") -> torch.device:
    """ "auto" → the GPU if there is one (ROCm also answers to "cuda"), otherwise the CPU."""
    if requested == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    return torch.device(requested)


@dataclass
class TrainConfig:
    epochs: int = 20
    batch_size: int = 64
    lr: float = 1e-3
    weight_decay: float = 0.01
    patience: int = 3  # stop after this many epochs without a better val macro-F1
    max_grad_norm: float = 1.0  # clip gradients, so one bad batch can't blow up the weights
    seed: int = 1337


@dataclass
class TrainResult:
    history: list[dict] = field(default_factory=list)  # one row per epoch
    best_epoch: int = 0
    best_val_macro_f1: float = -1.0
    seconds: float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)


def iterate_batches(
    tensors: tuple[torch.Tensor, ...],
    batch_size: int,
    shuffle: bool = False,
    generator: torch.Generator | None = None,
) -> Iterator[tuple[torch.Tensor, ...]]:
    """Yield the same rows of every tensor, batch_size at a time. Each row appears once.

    With shuffle=True the order changes every epoch; pass a seeded generator to make it
    repeatable. The order is drawn on the CPU and moved to the tensors' device.
    """
    n = tensors[0].shape[0]
    if any(t.shape[0] != n for t in tensors):
        raise ValueError(
            f"all tensors need the same number of rows, got {[t.shape for t in tensors]}"
        )
    if shuffle:
        order = torch.randperm(n, generator=generator).to(tensors[0].device)
    else:
        order = torch.arange(n, device=tensors[0].device)
    for start in range(0, n, batch_size):
        index = order[start : start + batch_size]
        yield tuple(t[index] for t in tensors)


@torch.no_grad()
def predict_logits(model: nn.Module, inputs: tuple[torch.Tensor, ...], batch_size: int = 256):
    """All logits for inputs, in eval mode (dropout off), batched so big sets fit in memory."""
    was_training = model.training
    model.eval()
    parts = [model(*batch) for batch in iterate_batches(inputs, batch_size)]
    model.train(was_training)
    return torch.cat(parts)


def score(logits: torch.Tensor, y: torch.Tensor) -> dict[str, float]:
    """Macro-F1, accuracy and within-one for logits against true class IDs."""
    y_pred = [BUCKET_LABELS[i] for i in logits.argmax(dim=1).tolist()]
    y_true = [BUCKET_LABELS[i] for i in y.tolist()]
    return {
        "macro_f1": macro_f1(y_true, y_pred),
        "accuracy": accuracy(y_true, y_pred),
        "within_one": within_one_accuracy(y_true, y_pred),
    }


def train_classifier(
    model: nn.Module,
    train: tuple[torch.Tensor, ...],
    val: tuple[torch.Tensor, ...],
    config: TrainConfig,
    class_weight: torch.Tensor | None = None,
    log: Callable[[str], None] = print,
) -> TrainResult:
    """Train with AdamW and (weighted) cross-entropy; keep the epoch with the best val macro-F1.

    train and val are (*inputs, y) tuples already on the model's device. When training
    stops, the model holds the weights from its best epoch, not its last one.
    """
    torch.manual_seed(config.seed)
    generator = torch.Generator().manual_seed(config.seed)
    *val_inputs, val_y = val

    trainable = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(trainable, lr=config.lr, weight_decay=config.weight_decay)

    result = TrainResult()
    best_state: dict[str, torch.Tensor] | None = None
    epochs_without_gain = 0
    started = time.perf_counter()

    for epoch in range(1, config.epochs + 1):
        model.train()  # dropout on
        total_loss, total_rows = 0.0, 0
        for *inputs, y in iterate_batches(
            train, config.batch_size, shuffle=True, generator=generator
        ):
            logits = model(*inputs)
            loss = F.cross_entropy(logits, y, weight=class_weight)

            optimizer.zero_grad(set_to_none=True)  # 1. forget the last batch's gradients
            loss.backward()  # 2. compute new ones: how each weight affects the loss
            nn.utils.clip_grad_norm_(trainable, config.max_grad_norm)
            optimizer.step()  # 3. nudge every weight downhill

            total_loss += loss.item() * len(y)
            total_rows += len(y)

        val_logits = predict_logits(model, tuple(val_inputs))
        val_loss = F.cross_entropy(val_logits, val_y, weight=class_weight).item()
        row = {"epoch": epoch, "train_loss": total_loss / total_rows, "val_loss": val_loss}
        row |= {f"val_{name}": value for name, value in score(val_logits, val_y).items()}
        result.history.append(row)

        improved = row["val_macro_f1"] > result.best_val_macro_f1
        if improved:
            result.best_epoch, result.best_val_macro_f1 = epoch, row["val_macro_f1"]
            best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
            epochs_without_gain = 0
        else:
            epochs_without_gain += 1

        log(
            f"epoch {epoch:>3}  train loss {row['train_loss']:.4f}  val loss {val_loss:.4f}  "
            f"val macro-F1 {row['val_macro_f1']:.3f}  acc {row['val_accuracy']:.3f}"
            + ("  ← best" if improved else "")
        )
        if not math.isfinite(row["train_loss"]):
            raise RuntimeError("training loss is not finite; try a lower learning rate")
        if epochs_without_gain >= config.patience:
            log(f"no improvement for {config.patience} epochs, stopping")
            break

    if best_state is not None:
        model.load_state_dict(best_state)
    result.seconds = time.perf_counter() - started
    return result

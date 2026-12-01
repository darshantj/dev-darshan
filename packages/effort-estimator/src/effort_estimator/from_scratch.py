"""Our own softmax and cross-entropy, checked against PyTorch's in the tests.

The model code uses torch.nn.functional; these exist to prove we understand what it does.
"""

import torch


def softmax(logits: torch.Tensor) -> torch.Tensor:
    """Softmax over the last dimension. Numerically stable: subtract the row max first.

    Subtracting the same number from every logit in a row doesn't change the result,
    and it keeps exp() from overflowing to inf (inf / inf = nan).
    """
    shifted = logits - logits.max(dim=-1, keepdim=True).values
    exps = shifted.exp()
    return exps / exps.sum(dim=-1, keepdim=True)


def cross_entropy(
    logits: torch.Tensor,
    targets: torch.Tensor,
    weight: torch.Tensor | None = None,
) -> torch.Tensor:
    """Mean of -log(softmax(logits)[i, targets[i]]), weighted exactly like F.cross_entropy.

    logits: (B, C) floats. targets: (B,) class IDs (long). weight: optional (C,) per-class
    weights. With weights, PyTorch divides by the sum of the weights used, not by B.
    """
    if logits.ndim != 2 or targets.ndim != 1 or logits.shape[0] != targets.shape[0]:
        raise ValueError(
            f"expected logits (B, C) and targets (B,), got {logits.shape}, {targets.shape}"
        )
    probs = softmax(logits)
    rows = torch.arange(logits.shape[0], device=logits.device)
    losses = -torch.log(probs[rows, targets])  # row i, column targets[i]
    if weight is None:
        return losses.mean()
    w = weight[targets]  # each example gets its true class's weight
    return (w * losses).sum() / w.sum()

from itertools import pairwise

import torch
from torch import nn


class MLP(nn.Module):
    """Linear → ReLU → ... → Linear. Returns logits.

    MLP(5000, [64], 6)   your first estimator
    MLP(5000, [], 6)     logistic regression (no hidden layers)
    MLP(4, [8, 9], 3)    John Elder's Iris model
    """

    def __init__(self, in_features: int, hidden: list[int], out_features: int):
        super().__init__()
        sizes = [in_features, *hidden, out_features]
        if any(size < 1 for size in sizes):
            raise ValueError(f"every layer size must be at least 1, got {sizes}")

        layers: list[nn.Module] = []
        for n_in, n_out in pairwise(sizes):
            layers.append(nn.Linear(n_in, n_out))
            layers.append(nn.ReLU())
        layers.pop()  # no ReLU after the last layer: the output is logits, which can be negative

        # nn.Sequential, not a plain list: PyTorch only registers parameters it can see,
        # so a plain list would leave model.parameters() empty and training would learn nothing.
        self.layers = nn.Sequential(*layers)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.layers(x)

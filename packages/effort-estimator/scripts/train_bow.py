"""Module 2: train the bag-of-words estimator (word counts → MLP → size).

    uv run --group gpu python scripts/train_bow.py                     # within split, 1 hidden layer
    uv run --group gpu python scripts/train_bow.py --hidden            # no hidden layer: logistic regression
    uv run --group gpu python scripts/train_bow.py --split cross

Writes checkpoints/bow-{split}.pt. Scores are on val; test stays sealed until Module 7.
"""

import argparse
from pathlib import Path

import torch

from effort_estimator.bow import Vocabulary, vectorize
from effort_estimator.buckets import BUCKET_LABELS, bucket_counts
from effort_estimator.checkpoint import save_checkpoint
from effort_estimator.data import load_processed
from effort_estimator.estimator import bucket_points
from effort_estimator.labels import class_weights, encode_labels
from effort_estimator.mlp import MLP
from effort_estimator.training import TrainConfig, pick_device, train_classifier


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Train the bag-of-words MLP estimator.")
    p.add_argument("--split", choices=["within", "cross"], default="within")
    p.add_argument("--data", type=Path, default=Path("data/processed"))
    p.add_argument(
        "--hidden", type=int, nargs="*", default=[64], help="hidden sizes; none = linear"
    )
    p.add_argument("--max-vocab", type=int, default=5000)
    p.add_argument("--min-count", type=int, default=5)
    p.add_argument("--epochs", type=int, default=30)
    p.add_argument("--batch-size", type=int, default=64)
    p.add_argument("--lr", type=float, default=1e-3)
    p.add_argument("--weight-decay", type=float, default=0.01)
    p.add_argument("--patience", type=int, default=4)
    p.add_argument("--no-class-weights", action="store_true", help="plain, unweighted loss")
    p.add_argument("--seed", type=int, default=1337)
    p.add_argument("--device", default="auto")
    p.add_argument("--out", type=Path, help="default: checkpoints/bow-{split}.pt")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    device = pick_device(args.device)
    splits = load_processed(args.data, args.split)
    train, val = splits["train"], splits["val"]

    vocab = Vocabulary.build(train["text"].tolist(), args.min_count, args.max_vocab)  # train only
    X_train = vectorize(train["text"].tolist(), vocab).to(device)
    X_val = vectorize(val["text"].tolist(), vocab).to(device)
    y_train = encode_labels(train["bucket"].tolist()).to(device)
    y_val = encode_labels(val["bucket"].tolist()).to(device)
    weight = None
    if not args.no_class_weights:
        weight = class_weights(bucket_counts(train["storypoint"].tolist())).to(device)

    torch.manual_seed(args.seed)
    model = MLP(len(vocab), args.hidden, len(BUCKET_LABELS)).to(device)
    n_params = sum(p.numel() for p in model.parameters())
    print(
        f"{args.split}: {len(train):,} train / {len(val):,} val issues, vocab {len(vocab):,}, "
        f"MLP hidden={args.hidden}, {n_params:,} parameters, device {device}"
    )

    config = TrainConfig(
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        weight_decay=args.weight_decay,
        patience=args.patience,
        seed=args.seed,
    )
    result = train_classifier(model, (X_train, y_train), (X_val, y_val), config, weight)
    best = result.history[result.best_epoch - 1]
    print(
        f"\nbest epoch {result.best_epoch}: val macro-F1 {best['val_macro_f1']:.3f}, "
        f"accuracy {best['val_accuracy']:.3f}, within-one {best['val_within_one']:.3f} "
        f"({result.seconds:.0f}s)"
    )

    hidden_name = "-".join(map(str, args.hidden)) or "linear"
    out = args.out or Path(f"checkpoints/bow-{args.split}.pt")
    save_checkpoint(
        out,
        kind="bow",
        state_dict=model.state_dict(),
        name=f"BoW MLP [{hidden_name}]",
        model_config={
            "in_features": len(vocab),
            "hidden": list(args.hidden),
            "out_features": len(BUCKET_LABELS),
        },
        vocab=vocab.to_dict(),
        bucket_points=bucket_points(train),
        train_info={
            "split": args.split,
            "args": {k: str(v) for k, v in vars(args).items()},
            "result": result.to_dict(),
        },
    )
    print(f"saved {out}")


if __name__ == "__main__":
    main()

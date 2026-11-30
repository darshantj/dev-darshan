# Glossary

> The terms the GPT from scratch guide uses, in one or two lines.

::: info Work in progress
This page fills up as modules are written. Terms are grouped by the module where you first meet them.
:::

## 00 · Setup

### Tensor

An n-dimensional array where every element has the same type, stored on one device (CPU or GPU).

### dtype

The type of every element in a tensor. Token IDs and labels use `torch.long`; anything you do maths on uses `float32`.

### Broadcasting

How PyTorch combines tensors of different shapes: line them up from the right; each pair must be equal or one of them must be 1.

### ROCm

AMD's platform for running GPU code, the equivalent of NVIDIA's CUDA. PyTorch's ROCm build still uses the `torch.cuda` API.

### Virtual environment

A private copy of Python with its own packages, kept in `.venv/`. Python's version of `node_modules`.

# Glossary

> The terms the GPT from scratch guide uses, in one or two lines.

::: info Work in progress
This page fills up as modules are written. Terms are grouped by the module where you first meet them.
:::

## 00 · Setup

### PyTorch

The Python library we build the model with: tensors, automatic gradients and GPU support.

### Tensor

An n-dimensional array where every element has the same type, stored on one device (CPU or GPU).

### ROCm

AMD's platform for running GPU code, the equivalent of NVIDIA's CUDA. PyTorch's ROCm build still uses the `torch.cuda` API.

### Virtual environment

A private copy of Python with its own packages, kept in `.venv/`. Python's version of `node_modules`.

### Dependency group

A named set of extra packages, like `devDependencies`. We use `dev` for tools and `gpu` for PyTorch.

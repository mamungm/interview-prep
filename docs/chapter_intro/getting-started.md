---
jupytext:
  text_representation:
    extension: .md
    format_name: myst
kernelspec:
  display_name: Python 3
  language: python
  name: python3
---

# Getting Started

This page is a template for a section. Prose, math, and code live in one
Markdown file. The code cells below run on every build.

## Math

The probability of a sequence factorizes as

$$
P(x_1, \ldots, x_T) = \prod_{t=1}^{T} P(x_t \mid x_1, \ldots, x_{t-1}).
$$ (eq-chain-rule)

You can reference it elsewhere with {eq}`eq-chain-rule`.

## Code

```{code-cell} ipython3
import numpy as np

x = np.linspace(0, 2 * np.pi, 5)
np.sin(x).round(3)
```

## A plot

```{code-cell} ipython3
import matplotlib.pyplot as plt

t = np.linspace(0, 2 * np.pi, 200)
plt.plot(t, np.sin(t))
plt.xlabel("t")
plt.ylabel("sin(t)")
plt.show()
```

## Tabs for variants

Use tabs when the same idea has several implementations (for example,
different frameworks):

::::{tab-set}
:::{tab-item} NumPy
```python
np.mean([1, 2, 3])
```
:::
:::{tab-item} Pure Python
```python
sum([1, 2, 3]) / 3
```
:::
::::

## Summary

- One Markdown file per section.
- Code cells are executed during the build.

## Exercises

1. Change the plot above to show $\cos(t)$.

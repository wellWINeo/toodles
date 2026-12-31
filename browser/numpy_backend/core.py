"""NumPy equivalents of the operations used by Compact 32 inference."""
import numpy as np
from numpy import (arange, array, bool_, concatenate, float16, inf, int32, maximum,
                   ones, split, stack, take_along_axis, where)


def zeros(shape, dtype=np.float32):
    return np.zeros(shape, dtype=dtype)


def softmax(x, axis):
    p = np.exp(x - x.max(axis=axis, keepdims=True))
    return p / p.sum(axis=axis, keepdims=True)


def eval(*arrays):
    # NumPy computes eagerly.
    pass

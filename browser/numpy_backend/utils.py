"""Walk the decoder's nested modules and lists to identify trained parameters."""
import numpy as np


def tree_flatten(model, prefix=""):
    if isinstance(model, np.ndarray):
        yield prefix, model
    elif isinstance(model, list) or hasattr(model, "__dict__"):
        items = enumerate(model) if isinstance(model, list) else vars(model).items()
        for key, value in items:
            yield from tree_flatten(value, f"{prefix}.{key}" if prefix else str(key))

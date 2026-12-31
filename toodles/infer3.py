"""Predict a JSON tool call for one transcript. Never execute the prediction."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from .codec3 import Batch, FIELDS, TOOLS, TYPES
from .data import LANGUAGES, LENGTH, words


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key!r}")
        result[key] = value
    return result


def _keys(obj, expected, path):
    if not isinstance(obj, dict) or set(obj) != expected:
        raise ValueError(f"{path} must contain exactly {', '.join(sorted(expected))}")


def _description(obj, path):
    if not isinstance(obj["description"], str) or not words(obj["description"]):
        raise ValueError(f"{path}.description must contain recognizable words")


def validate_tools(tools):
    """Check all schema keywords before the model sees the catalog."""
    if not isinstance(tools, (list, tuple)) or not 1 <= len(tools) <= TOOLS:
        raise ValueError(f"Expected a list of 1 to {TOOLS} tools")
    names = set()
    for i, tool in enumerate(tools):
        path = f"tools[{i}]"
        _keys(tool, {"name", "description", "parameters"}, path)
        name = tool["name"]
        if not isinstance(name, str) or not name.strip() or name in names:
            raise ValueError(f"{path}.name must be a nonempty, unique string")
        names.add(name)
        _description(tool, path)
        params = tool["parameters"]
        keys = {"type", "properties", "required"}
        # Decoding can only return declared keys, so this constraint is enforced.
        if isinstance(params, dict) and params.get("additionalProperties") is False:
            keys.add("additionalProperties")
        _keys(params, keys, f"{path}.parameters")
        props, required = params["properties"], params["required"]
        if (params["type"] != "object" or not isinstance(props, dict) or len(props) > FIELDS
                or any(not isinstance(key, str) or not key.strip() for key in props)):
            raise ValueError(f"{path} expects an object with at most {FIELDS} named properties")
        if (not isinstance(required, list) or not all(isinstance(k, str) for k in required)
                or len(required) != len(props) or set(required) != set(props)):
            raise ValueError(f"{path} must require each property exactly once")
        for key, prop in props.items():
            field = f"{path}.parameters.properties.{key}"
            _keys(prop, {"type", "description"}, field)
            if prop["type"] not in TYPES[1:]:
                raise ValueError(f"{field}.type must be one of {', '.join(TYPES[1:])}")
            _description(prop, field)


def _load(run):
    meta = json.loads((run / "train.json").read_text(encoding="utf-8"))
    if (not isinstance(meta, dict) or meta.get("lang") not in LANGUAGES
            or not isinstance(meta.get("arch"), str) or type(meta.get("width")) is not int
            or meta["width"] < 64 or meta["width"] % 64):
        raise ValueError(f"Invalid model configuration in {run / 'train.json'}")

    import mlx.core as mx
    from .model3 import Dynamic

    model = Dynamic(meta["arch"], meta["width"])
    model.load_weights(str(run / "weights.safetensors"))
    model.eval()
    return meta["lang"], model, mx.array


class Recognizer:
    """Reuse weights across revisions. Each revision replaces the entire text."""

    def __init__(self, run, tools):
        validate_tools(tools)
        self.tools = tuple(deepcopy(tools))
        self.lang, self.model, self.array = _load(Path(run))

    def revise(self, text):
        tokens = words(text)
        if not tokens:
            return {"status": "no_call"}
        if len(tokens) > LENGTH:
            raise ValueError(f"Transcript exceeds {LENGTH} words")
        batch = Batch([(tokens, self.tools, None)], self.lang)
        cache = self.model.prepare(*map(self.array, batch.banks))
        prediction = self.model(cache, *map(self.array, batch.inputs))
        return batch.decode(prediction.tolist())[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True, help="Directory with train.json and weights.safetensors")
    parser.add_argument("--tools", type=Path, required=True, help="JSON file containing a list of tool schemas")
    parser.add_argument("--text", required=True, help=f"Current full transcript, up to {LENGTH} words")
    args = parser.parse_args()
    try:
        tools = json.loads(args.tools.read_text(encoding="utf-8"), object_pairs_hook=_object)
        prediction = Recognizer(args.run, tools).revise(args.text)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))
    print(json.dumps(prediction, ensure_ascii=False))


if __name__ == "__main__":
    main()

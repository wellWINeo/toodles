"""Reproducible, source-only runtime + the ten frozen bilingual weight files.

Run with python -B -m benchmarks.bundle24 from the repository root. No refit.
"""
import ast
from hashlib import sha256
import inspect
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile


OUTPUT = Path("results/exp24/compact24.zip")

# Runtime-only modules are copied verbatim. Keep only the listed definitions
# from files shared with experiments, data generators or legacy loaders.
WHOLE = {
    "benchmarks": """pair24 polarity14 risk14 scope15 semantics16 coverage18 contrast18
                     alignment20 evidence22 difference24 facets24 slots22 slots20 slots18
                     slots16 slots15 slots14""",
    "toodles": "__init__ values3 copy11 ground duration6 codec3 model3",
}
PARTS = {
    "benchmarks.guard14": "FILLER STOP_TAIL lexical encode align schema eligible evaluate",
    "benchmarks.pair16": "ROOT query physical Encoder",
    "benchmarks.pair18": "margin",
    "benchmarks.pair20": "ROOT Selector",
    "benchmarks.pair22": "pooled penalties",
    "benchmarks.shrink20": "ROOT _check _read Router load_decoder Engine",
    "toodles.compact11": """DEFAULT STOP stem surface_pair Lexicon interaction
                            observation Menu recurrent CompactRecognizer""",
    "toodles.compact12": "input_features bind Selector spoken Recognizer",
    "toodles.fields12": "RPM OTHER_UNIT ENABLE DISABLE VALUE boolean_value resolve",
    "toodles.model": "VARIANTS Config Attention Stack",
    "toodles.data": "LENGTH words",
    "toodles.evaluate5": "decode",
    "toodles.evaluate3": "predict",
    "toodles.typed4": "CORRECTION DURATION PERCENT ROOM BOOLEAN intent cues describe compatibility",
    "toodles.runtime": "ROOT PACKAGE routing_text Recognizer",
    "toodles.infer3": "_keys _description validate_tools",
    "toodles.adapter": "validate",
    "toodles.router4": "CUT VETO clean veto linear",
}


def project(path, exports):
    """Preserve whole definitions, decorators and comments, pruning unused imports."""
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(path))
    wanted = set(exports.split())
    keep = []
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
        elif isinstance(node, (ast.ClassDef, ast.FunctionDef)):
            name = node.name
        else:
            continue
        if name in wanted:
            keep.append(node)
            wanted.remove(name)
    if wanted:
        raise ValueError(f"{path} lacks {sorted(wanted)}")
    used = {n.id for root in keep for n in ast.walk(root)
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    imports = []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            node.names = [a for a in node.names if (a.asname or a.name) in used]
            if node.names:
                imports.append(ast.unparse(node))
    lines = source.splitlines(keepends=True)
    sections = ["\n".join(imports)]
    for node in keep:
        decorators = getattr(node, "decorator_list", [])
        start = decorators[0].lineno if decorators else node.lineno
        sections.append("".join(lines[start-1:node.end_lineno]).rstrip())
    output = "\n\n".join(sections) + "\n"
    compile(output, str(path), "exec")
    return output.encode()


def files(manifest, *, whole=WHOLE, parts=PARTS):
    result = {"benchmarks/__init__.py": b"", "requirements.txt": Path("requirements.txt").read_bytes()}
    for package, names in whole.items():
        for name in names.split():
            path = f"{package}/{name}.py"
            result[path] = Path(path).read_bytes()
    for module, exports in parts.items():
        path = module.replace(".", "/") + ".py"
        result[path] = project(Path(path), exports)
    for path, size in manifest["sizes"].items():
        value = Path(path).read_bytes()
        if len(value) != size or sha256(value).hexdigest() != manifest["hashes"][path]:
            raise ValueError(f"Unverified model {path}")
        result[path] = value
    return result


def pack(entries):
    data = BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        for path, value in sorted(entries.items()):
            # Fixed DOS epoch, permissions, order and compression settings.
            info = zipfile.ZipInfo(path, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, value, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return data.getvalue()


def smoke(module="benchmarks.pair24"):
    from importlib import import_module
    import numpy as np

    def tool(name, desc, label, kind="integer"):
        prop = dict(type=kind, description=label)
        params = dict(type="object", required=["x7"], properties={"x7": prop})
        return dict(name=name, description=desc, parameters=params)

    engine = import_module(module).Engine()
    results = {}
    for lang, volume, light, percent, statement, cancel, lookup, label, question in (
        ("en", "Set speaker volume", "Set screen brightness", "Level in percent",
         "Set speaker volume to 37 percent", "never mind",
         "Show weather in a city", "City name", "Show weather for oslo"),
        ("ru", "Установить громкость динамика", "Установить яркость экрана", "Уровень в процентах",
         "Установи громкость динамика на 37 процентов", "отбой",
         "Показать погоду в городе", "Название города", "Покажи погоду для осло"),
    ):
        session = engine.open(lang, [tool("aux_41", light, percent), tool("aux_67", volume, percent)])
        trace = {}
        draft = session.predict(" ".join(statement.split()[:2]))
        answer = session.predict(statement, trace=trace)
        # A normalized word posterior, with the original text carrying OOV words.
        posterior = np.zeros((len(statement.split()), len(session.vocab)), np.float32)
        posterior[:, 1] = 1.
        via_soft = session.predict(statement.lower(), soft=posterior)
        rejected = session.predict(statement + " " + cancel)
        other = engine.open(lang, [tool("custom_39", lookup, label, "string")]).predict(question)
        if (answer != dict(status="call", tool="aux_67", arguments={"x7": 37})
                or not trace["passes"] or via_soft != answer):
            raise RuntimeError((lang, answer, trace))
        if rejected != dict(status="no_call"):
            raise RuntimeError((lang, rejected))
        if other != dict(status="call", tool="custom_39", arguments={"x7": question.split()[-1]}):
            raise RuntimeError((lang, other))
        results[lang] = [draft, answer, rejected, other, len(trace["passes"])]
        if module=="benchmarks.pair36":
            name="aux_67"
            hints={name:dict(yes=[statement.replace("37","42"),volume+" 38",volume+" 15 %"],
                             no=[light,light+" 30",light+" 70 %"])}
            # Include the observed false rejection on the two-item Russian menu
            # in the parity check. The supported benchmark uses ten candidates.
            menu=[tool("aux_41",light,percent),tool(name,volume,percent)]
            for size in (2,10):
                items=menu+[tool("c"+str(i),lookup,label,"string") for i in range(size-2)]
                extra=engine.open(lang,items,hints)
                x={}
                got=extra.predict(statement,trace=x)
                expected=dict(status="no_call") if lang=="ru" and size==2 else answer
                if got!=expected or (size==2 and x["candidates"][0]["score"]==trace["candidates"][0]["score"]):
                    raise RuntimeError(("Retrieval",lang,x))
                results[lang].append(got)
    return results


def isolated():
    import json
    import os
    from pathlib import Path
    import sys

    base = Path.cwd()
    repo = Path(sys.argv[1])
    venv = Path(sys.prefix).resolve()
    module_name = sys.argv[2]
    expected = {base / name for name in sys.argv[3:]}
    seen = set()

    def audit(event, args):
        if event != "open" or not isinstance(args[0], (bytes, str)):
            return
        path = Path(os.fsdecode(args[0])).resolve()
        if path.is_relative_to(repo) and not path.is_relative_to(venv):
            raise PermissionError(f"Repository fallback: {path}")
        if path.suffix in {".npz", ".xz", ".npy", ".safetensors"}:
            if path not in expected:
                raise PermissionError(f"Unexpected model: {path}")
            seen.add(path)

    sys.addaudithook(audit)
    sys.path.insert(0, str(base))
    result = smoke(module_name)
    if seen != expected:
        raise RuntimeError(f"Unused model files: {expected - seen}")
    sources = set()
    for key, module in sys.modules.items():
        if key.split(".")[0] in ("benchmarks", "toodles"):
            sources.add(Path(module.__file__).resolve().relative_to(base))
    unused = {p.relative_to(base) for p in base.rglob("*.py")} - sources
    if unused:
        raise RuntimeError(f"Unused source files: {unused}")
    print(json.dumps(result))


def check(archive, weights, module="benchmarks.pair24"):
    with tempfile.TemporaryDirectory(prefix="compact-") as directory:
        if Path(directory).resolve().is_relative_to(Path.cwd()):
            raise ValueError("Choose a temporary directory outside the repository")
        with zipfile.ZipFile(BytesIO(archive)) as bundle:
            bundle.extractall(directory)
        code = inspect.getsource(smoke) + "\n" + inspect.getsource(isolated) + "\nisolated()"
        cmd = [sys.executable, "-I", "-B", "-c", code, str(Path.cwd()), module, *sorted(weights)]
        child = subprocess.run(cmd, cwd=directory, text=True, stdout=subprocess.PIPE)
        if child.returncode:
            raise RuntimeError(f"Isolated smoke failed ({child.returncode})")
        result = json.loads(child.stdout)
    if result != smoke(module):
        raise ValueError("Bundled predictions differ from the original engine")
    return result


def export(manifest, entries, output, module):
    archive = pack(entries)
    predictions = check(archive, manifest["sizes"], module)
    output.write_bytes(archive)
    print(json.dumps(dict(path=str(output), sha256=sha256(archive).hexdigest(),
                          models=manifest["bytes"], files=len(entries),
                          sources=sum(len(data) for name, data in entries.items() if name.endswith(".py")),
                          unpacked=sum(map(len, entries.values())), packed=len(archive),
                          smoke=predictions), ensure_ascii=False, indent=2))


def main():
    from benchmarks.freeze24 import verify
    manifest = verify()
    export(manifest, files(manifest), OUTPUT, "benchmarks.pair24")


if __name__ == "__main__":
    main()

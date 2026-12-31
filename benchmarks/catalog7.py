"""Paired final-text probe. Vary only the descriptions of three added tools."""
import hashlib
import json
from pathlib import Path

from toodles.runtime import Engine, PACKAGE, default_tools
from toodles.semantic4 import REV

OUT = Path("results/exp7/catalog.json")
VARIANTS = {"generic": (0, 0), "units": (0, 1), "command": (1, 0), "both": (1, 1)}

# Fixed before inference. Each action has two literal commands, two paraphrases
# and two unsupported requests. Replay every positive without its target too.
# The two literal commands deliberately share the wording of the short schema.
PLAN = {
    "start_watering": {
        "key": "minutes",
        "values": (10, 25, 10, 25),
        "ru": (("Запускает полив газона на заданный срок", "запусти полив газона"),
               ("длительность", "длительность в минутах"),
               ("запусти полив газона на десять минут",
                "пожалуйста запусти полив газона на 25 минут",
                "поливай газон десять минут", "включи орошение лужайки на 25 минут",
                "останови полив газона", "запусти полив газона на десять минут каждый день")),
        "en": (("Starts watering the lawn for a specified duration", "start watering the lawn"),
               ("duration", "duration in minutes"),
               ("start watering the lawn for ten minutes",
                "please start watering the lawn for 25 minutes",
                "water the lawn for ten minutes", "run the lawn sprinklers for 25 minutes",
                "stop watering the lawn", "start watering the lawn for ten minutes every day")),
    },
    "set_layer_opacity": {
        "key": "percent",
        "values": (40, 75, 40, 75),
        "ru": (("Изменяет непрозрачность активного слоя", "установи непрозрачность слоя"),
               ("непрозрачность", "непрозрачность в процентах"),
               ("установи непрозрачность слоя на сорок процентов",
                "пожалуйста установи непрозрачность слоя на 75 процентов",
                "задай слою непрозрачность сорок процентов", "пусть непрозрачность слоя будет 75 процентов",
                "увеличь непрозрачность слоя на сорок процентов",
                "установи непрозрачность слоя на 75 процентов во всех документах")),
        "en": (("Changes the opacity of the active layer", "set the layer opacity"),
               ("opacity", "opacity in percent"),
               ("set the layer opacity to forty percent",
                "please set the layer opacity to 75 percent",
                "change the opacity of this layer to forty percent", "make this layer 75 percent opaque",
                "increase the layer opacity by forty percent",
                "set the layer opacity to 75 percent in all documents")),
    },
    "take_screenshot": {
        "key": None,
        "values": (None,) * 4,
        "ru": (("Сохраняет изображение всего экрана", "сделай снимок экрана"), (),
               ("сделай снимок экрана", "пожалуйста сделай снимок экрана",
                "сохрани изображение экрана", "сними скриншот",
                "удали снимок экрана", "сделай снимок экрана только в пределах окна")),
        "en": (("Saves an image of the entire screen", "take a screenshot"), (),
               ("take a screenshot", "please take a screenshot",
                "save an image of the screen", "capture the display",
                "delete the screenshot", "take a screenshot of just this window")),
    },
}


def catalog(lang, command, units):
    tools = default_tools(lang)
    for name, spec in PLAN.items():
        desc, field, _ = spec[lang]
        key = spec["key"]
        props = {key: dict(type="integer", description=field[units])} if key else {}
        tools.append(dict(name=name, description=desc[command],
                          parameters=dict(type="object", properties=props, required=list(props))))
    return tools


def cases(lang):
    for name, spec in PLAN.items():
        for i, text in enumerate(spec[lang][2]):
            if i < 4:
                args = {spec["key"]: spec["values"][i]} if spec["key"] else {}
                expected = dict(status="call", tool=name, arguments=args)
                yield dict(action=name, text=text, group="literal" if i < 2 else "paraphrase",
                           expected=expected)
            group = "missing" if i < 4 else "near"
            yield dict(action=name, text=text, group=group, expected=dict(status="no_call"))


def metrics(rows, variant):
    result = {}
    for group in ("literal", "paraphrase", "missing", "near"):
        subset = [r for r in rows if r["group"] == group]
        result[group] = dict(n=len(subset), exact=sum(r[variant] == r["expected"] for r in subset),
                             calls=sum(r[variant]["status"] == "call" for r in subset),
                             incomplete=sum(r[variant]["status"] == "incomplete" for r in subset))
    return result


def run():
    frozen = json.loads((PACKAGE / "checksums.json").read_text())
    engine = Engine(normalize_timers=True)
    report = dict(encoder_revision=REV, weights=frozen, normalize_timers=True, languages={})
    for lang in ("ru", "en"):
        for file, digest in frozen[lang].items():
            if hashlib.sha256((PACKAGE / lang / file).read_bytes()).hexdigest() != digest:
                raise ValueError(f"Changed checkpoint: {lang}/{file}")
        rows = list(cases(lang))
        catalogs = {key: catalog(lang, *pair) for key, pair in VARIANTS.items()}
        for key, tools in catalogs.items():
            models = {omit: engine.open(lang, [t for t in tools if t["name"] != omit])
                      for omit in (None, *PLAN)}
            for row in rows:
                omit = row["action"] if row["group"] == "missing" else None
                row[key] = models[omit].predict(row["text"])
        summary = {k: metrics(rows, k) for k in VARIANTS}
        report["languages"][lang] = dict(summary=summary, catalogs=catalogs, rows=rows)
        print(lang, summary)
    OUT.parent.mkdir(exist_ok=True, parents=True)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


if __name__ == "__main__":
    run()

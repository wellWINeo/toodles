"""Reproduce the observed speech prefixes with the experiment 3 catalog."""
import random

import numpy as np

from .codec3 import token
from .corpus3 import catalog, dataset
from .data import words
from .evaluate import cases_for_speech


# The same options for every recording, including unsupported requests.
_NAMES = ("set_timer", "set_volume", "set_light", "call_contact", "send_photo",
          "open_app", "install_app", "check_battery")


def _vocabulary(lang):
    observed = {w for case in dataset(lang)["train"] for w in words(case.text)}
    # CTCWords chooses the transcript independently of its word lookup table.
    # Include partial words too, but never read references or targets here.
    reserved = ["<pad>", "<unk>"]
    for _, _, _, packets in cases_for_speech(lang, reserved):
        for _, transcript, _ in packets:
            observed.update(transcript.split())
    return reserved + sorted(observed.difference(reserved))


def speech_data(lang):
    """Return parallel metadata, text and posterior rows, including empty packets."""
    catalog_by_name = catalog(lang)
    vocab = _vocabulary(lang)
    embeddings = np.stack([token(w) for w in vocab])
    metadata, text_rows, soft_rows = [], [], []
    for name, reference, label, packets in cases_for_speech(lang, vocab):
        order = random.Random(f"voice3/{lang}/{name}").sample(_NAMES, len(_NAMES))
        tools = tuple(catalog_by_name[k] for k in order)
        for i, (t, transcript, x) in enumerate(packets):
            # One CTC row per whitespace-delimited word. Splitting contractions
            # at apostrophes with data.words() would shift the pointer indices.
            tokens = transcript.split()
            if x.shape != (len(tokens), len(vocab)):
                raise ValueError(f"CTC alignment mismatch in {name}, packet {i}")
            metadata.append(dict(name=name, time=float(t), transcript=transcript,
                                 reference=reference, expected=label if i == len(packets)-1 else None))
            text_rows.append((tokens, tools, None))
            soft_rows.append((tokens, tools, x @ embeddings))
    return metadata, text_rows, soft_rows

"""Vietnamese word segmentation for lexical retrieval."""

import re

_TOKEN = re.compile(r"[^\W_]+(?:_[^\W_]+)*")


def tokenize_vi(text: str) -> list[str]:
    from pyvi import ViTokenizer

    return _TOKEN.findall(ViTokenizer.tokenize(text).lower())

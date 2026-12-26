"""Find repeated messages, so the same message is never used for both training and testing."""

import re
from collections import Counter, defaultdict

from ml.english import normalise

# Share of the shorter message's word pairs that both messages must have. We read samples at each level:
# from 0.5 up they were the same message with a new company, amount or ending. Below that, many were not.
NEAR_COPY = 0.5


def exact_key(text: str) -> str:
    return " ".join(normalise(text).casefold().split())


def word_pairs(text: str) -> set[tuple[str, str]]:
    """Pairs of neighbouring words. Links, addresses and numbers count as one kind of word each."""
    text = normalise(text).casefold()
    text = re.sub(r"https?://\S+|www\.\S+|<url>|\[link\]", " linktoken ", text)
    text = re.sub(r"\S+@\S+|\[email\]", " emailtoken ", text)
    text = re.sub(r"\d[\d,.]*", " 0 ", text)
    words = ["", *re.findall(r"[^\W_]+", text), ""]
    return set(zip(words, words[1:]))


class NearCopies:
    """Looks up which of the given messages are nearly the same as another one."""

    def __init__(self, texts: list[str]):
        self.sizes = []
        self.index = defaultdict(list)
        for number, text in enumerate(texts):
            pairs = word_pairs(text)
            self.sizes.append(len(pairs))
            for pair in pairs:
                self.index[pair].append(number)

    def of(self, text: str) -> dict[int, float]:
        """Return the number and overlap of each near-copy."""
        pairs = word_pairs(text)
        shared = Counter(number for pair in pairs for number in self.index.get(pair, ()))
        overlaps = {number: count / min(len(pairs), self.sizes[number]) for number, count in shared.items()}
        return {number: overlap for number, overlap in overlaps.items() if overlap >= NEAR_COPY}

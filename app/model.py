"""Our own small word model. It gives a message a score, and app/analyzer.py may use it to add a warning.

ml/train_model.py makes the numbers in model.json. This file needs no machine learning library, so the
website stays small. Training uses features() too, so both always read a message in the same way.
"""

import json
import math
import re
from collections import Counter
from pathlib import Path

from app.text import plain

# Never seen by the model: links, addresses, numbers, amounts and the tags that some datasets put in
# their place. They say more about where a message comes from than about what it asks for.
HIDDEN = re.compile(
    r"https?://\S+|www\.\S+|\S+@\S+|<\w+>|\[[^\]\n]{1,30}\]|\{[^}\n]{1,30}\}"
    r"|\b[\w-]+(?:\.[\w-]+)*\.(?:com|in|org|net|co|io|info|xyz|top|me|ly|site|online|example)\b\S*"
    r"|(?:\brs\.?|\binr|\busd|[₹$€£])? ?\+?\d[\d,.]*(?:k\b|/-)?"
)
# Labels of form-like job adverts, such as "Location:". Only one of our datasets has them.
FIELD_NAMES = re.compile(r"^(?:job title|location|employment type|about the company|description|requirements|benefits|subject) ?:", re.M)
# Everyday words that both honest and scam messages use, and currency names left over from amounts.
EVERYDAY = frozenset(
    "a about all am an and any are as at be been but by can could dear do does for from get had has have hello her here hey hi him his i i'm if in "
    "is it it's its just let madam may me mr mrs ms my of on or our please regards she he sir so some thank thanks that the their them then there "
    "these they this those to too us very was we we're we'll were what when which who will with would you you'll you're your yours "
    "rs inr usd".split()
)
MODEL_FILE = Path(__file__).with_name("model.json")


def features(message: str) -> list[str]:
    """The words the model looks at, alone and in neighbouring pairs."""
    text = FIELD_NAMES.sub(" ", HIDDEN.sub(" ", plain(message)))
    words = [word for word in re.findall(r"[a-z]+(?:'[a-z]+)?", text) if word not in EVERYDAY]
    return words + [f"{first} {second}" for first, second in zip(words, words[1:])]


def load() -> dict | None:
    try:
        return json.loads(MODEL_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


MODEL = load()


def score(message: str) -> float | None:
    """How close the wording is to scam messages, from 0 to 1. None when there is nothing to go on."""
    if MODEL is None:
        return None
    known = {word: count for word, count in Counter(features(message)).items() if word in MODEL["words"]}
    if not known:
        return None
    # The usual TF-IDF sum: rare words count more, repeated words only a little more.
    size, total = 0.0, 0.0
    for word, count in known.items():
        rarity, weight = MODEL["words"][word]
        value = (1 + math.log(count)) * rarity
        size += value * value
        total += value * weight
    return 1 / (1 + math.exp(-MODEL["start"] - total / math.sqrt(size)))

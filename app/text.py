"""Make a message easier to search without moving any letter."""

import re
import unicodedata

QUOTES = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-"})


def plain(message: str) -> str:
    """Return the message in ordinary lower-case letters, with every character in the same place.

    Same length in and out, so a position found here is also right in the original message.
    """
    letters = []
    for letter in message:
        # Styled letters, such as bold maths letters, become ordinary ones.
        simple = unicodedata.normalize("NFKC", letter).lower()
        letters.append(simple if len(simple) == 1 else letter)
    text = "".join(letters).translate(QUOTES)
    # Scammers write "h0me" and "j0b" to get past filters. Leave real numbers such as "10am" alone.
    return re.sub(r"(?<![\d.,])0(?=[a-z])|(?<=[a-z])0(?![\d.,])", "o", text)

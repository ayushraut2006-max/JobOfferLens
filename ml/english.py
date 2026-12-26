"""Keep only clearly English messages. Used to prepare data, never by the live site."""

import re
import unicodedata
from functools import cache

NOT_LATIN = "not in Latin script"
HINGLISH = "Hinglish"
NOT_ENGLISH = "not clearly English"

# Hindi words in Latin letters that are not English words or common names. One is enough.
HINGLISH_WORDS = set(
    """
    aaj aapka aapke aapki aapko aapne abhi achha accha agar apna apne apni baad baithe banaye batao bataye
    bhejo bheje bhejein bhejiye bhej bhi chahiye chahte dijiye diya diye gaya gaye ghar hai hain hazar
    hoga hogi honge hua hui humare hamare hamara hamari humein hume jaldi jama jayega jayegi kaam
    kaise kamaye kamao kamaiye kamai karein karen karke karna karne karo karta karte karwaye kijiye
    kisi kitna koi kripya kuch kya kyunki lekar liye mahina mahine mein mera mere milega milegi milenge
    mujhe nahi nahin nahi paisa paise pehle pehla raha rahe rahi rozana rupaye sahi sakte sampark
    shuru sirf turant wala wale wali yahan yaha zaroorat zarurat zyada
    """.split()
)

# These can also be names, sounds or abbreviations, so it takes two different ones.
HINGLISH_HINTS = set("aap aur bas bina dein din ek hum ji ka kal kar ke ki ko naukri par roz se tak tum ya yeh".split())


def normalise(text: str) -> str:
    """Turn styled letters, such as bold maths letters, into ordinary ones."""
    return unicodedata.normalize("NFKC", text)


def has_non_latin_word(text: str) -> bool:
    """Two such letters in a row, so a lone symbol such as a micro sign does not count."""
    previous = False
    for letter in normalise(text):
        # Vowel signs in Indian scripts sit between letters, so skip them.
        if unicodedata.category(letter).startswith("M"):
            continue
        current = letter.isalpha() and not unicodedata.name(letter, "").startswith("LATIN")
        if current and previous:
            return True
        previous = current
    return False


def is_hinglish(text: str) -> bool:
    words = re.findall(r"[a-z]+", normalise(text), re.IGNORECASE)
    if HINGLISH_WORDS & {word.lower() for word in words}:
        return True
    # Short capitals are usually codes, such as SE in "Java SE" or KA for Karnataka.
    hints = {word.lower() for word in words if not word.isupper()}
    return len(HINGLISH_HINTS & hints) >= 2


@cache
def _detector():
    # Imported here because only data preparation needs this package: see requirements-data.txt.
    from lingua import LanguageDetectorBuilder

    return LanguageDetectorBuilder.from_all_languages_with_latin_script().build()


def is_english(text: str) -> bool:
    # Links, addresses, placeholders and numbers say nothing about the language.
    words = re.sub(r"https?://\S+|\S+@\S+|<\w+>|\[\w+\]|\d+", " ", normalise(text))
    language = _detector().detect_language_of(words)
    return language is not None and language.name == "ENGLISH"


def why_not_english(text: str) -> str | None:
    """Return why a message is left out, or None when it is English."""
    if has_non_latin_word(text):
        return NOT_LATIN
    if is_hinglish(text):
        return HINGLISH
    if not is_english(text):
        return NOT_ENGLISH
    return None

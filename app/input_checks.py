"""Decide whether we can check a message at all, before looking for warning signs."""

import re
import unicodedata

from app.schemas import RiskBand
from app.text import plain

MIN_WORDS = 3
MIN_CHARACTERS = 12
# A little text in another script, such as a greeting, should not hide a scam written in English.
MAX_OTHER_SCRIPT_SHARE = 0.2

# One of these is enough. In our training data they are in most job messages and about 1% of others.
JOB_WORDS = re.compile(
    r"\b(?:"
    + "|".join(
        [
            r"jobs?|vacanc(?:y|ies)|openings? for|hiring|hired (?:for|as)|recruit\w*|interviews?|walk-?in",
            r"candidates?|resumes?|cv|short-?listed|(?:offer|joining|appointment|call) letter|onboarding",
            r"salar(?:y|ies)|stipend|ctc|lpa|employ(?:ment|ers?|ees?)|human resources?|(?:job|work) offer",
            r"intern(?:s|ships?)?|freelanc\w*|campus (?:drive|recruitment|placement)|business partner",
            r"payroll|timesheets?|joining (?:bonus|fee|kit)|reship\w*",
            r"(?:part|full)[ -]?time(?:rs?)?|wfh|(?:work\w*|earn\w*|typing) (?:from|at) home|home[ -]based|(?:day|night) shift",
            r"data[ -]entry|form[ -]filling|task (?:group|team|platform)|your portfolio|approved your offer",
            r"joining date|careers?|(?:need|want|looking for) (?:some |any |a )?work|work schedule|(?:this|the|a) position|position (?:as|of|for)",
            r"(?:driv\w+|car|vehicle|truck)\b[^.!?\n]{0,60}\b(?:stickers?|decals?|logo)|(?:stickers?|decals?|logo)\b[^.!?\n]{0,60}\b(?:car|vehicle|truck)",
            r"for the [\w ,/-]{2,40} (?:role|position|post)|(?:role|post) of",
        ]
    )
    + r")\b"
)

# These are common elsewhere too, so it takes two different ones.
JOB_HINTS = [
    re.compile(rf"\b(?:{words})\b")
    for words in [
        r"tasks?",
        r"earn\w*|income|(?:make|get) (?:over |up ?to )?(?:rs\.? ?|[$\u20b9\u20ac\u00a3])?[\d,.]+k?|make money",
        r"commissions?",
        r"positions?|roles?|openings?",
        r"staff|workers?|helpers?|labou?rers?|team lead|assistant|coordinator",
        r"appl(?:y|ied|ication|icants?)",
        r"joining|join (?:us|our)",
        r"work(?:ing)?",
        r"placements?",
        r"remote(?:ly)?|from (?:home|your phone|anywhere)",
        r"company",
        r"opportunit(?:y|ies)|vacant",
        r"qualifications?|experience",
        r"interested",
        r"hr",
        r"daily|(?:per|a|each) (?:day|week|month|review|task|hour|shift)|/ ?(?:day|week|month|review|task)|(?:morning |evening |your )?shift",
        r"selected|your profile",
        r"reviews?|ratings?|rate \d+|likes?|subscribe|screenshots?",
        r"we(?:'ll| will)? pay|get paid|receive your money",
        r"training",
        r"unlock|withdraw\w*",
        r"stickers?|decals?|your (?:car|vehicle|truck|bike)",
    ]
]

# People are told to pay for these to get a job abroad, often in messages that never say "job".
WORK_ABROAD = re.compile(r"\b(?:visa|work permit)\b")
MONEY = re.compile(r"\b(?:pay|paid|payment|fees?|deposit|charges?|rs|inr|usd|aed)\b|[\u20b9$\u20ac\u00a3]")


# Everyday payments and deliveries. Without a job word, a message about one of these has nothing to do with a job.
OTHER_TOPIC = re.compile(
    r"\b(?:bills?|electricity|broadband|recharge|rent|school|tuition|cylinder|groceries|parcels?|packages?|couriers?"
    r"|emi|loans?|tax|challan|donations?|lottery|prizes?|pay (?:you|it) back)\b"
)


def other_script_share(message: str) -> float:
    letters = [letter for letter in unicodedata.normalize("NFKC", message) if letter.isalpha()]
    other = sum(not unicodedata.name(letter, "").startswith("LATIN") for letter in letters)
    return other / len(letters) if letters else 0.0


def is_about_a_job(message: str) -> bool:
    text = plain(message)
    if JOB_WORDS.search(text):
        return True
    if sum(bool(hint.search(text)) for hint in JOB_HINTS) >= 2:
        return True
    return bool(WORK_ABROAD.search(text) and MONEY.search(text))


def is_about_something_else(message: str) -> bool:
    return bool(OTHER_TOPIC.search(plain(message)))


def check_input(message: str) -> RiskBand | None:
    """Return the band for a message we cannot check, or None when the rules should look at it."""
    if other_script_share(message) > MAX_OTHER_SCRIPT_SHARE:
        return "UNSUPPORTED_LANGUAGE"
    if len(re.findall(r"\w+", message)) < MIN_WORDS or len("".join(message.split())) < MIN_CHARACTERS:
        return "TOO_SHORT"
    if not is_about_a_job(message):
        return "NOT_JOB_RELATED"
    return None

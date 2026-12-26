"""The warning signs we look for, and how we find them in a message."""

import re
from typing import Literal, NamedTuple

from app.context import is_denied
from app.schemas import RedFlag
from app.text import plain

# Enough to show a repeated request without filling the page with the same reason.
MAX_FLAGS_PER_RULE = 2


class Rule(NamedTuple):
    code: str
    severity: Literal["strong", "weak"]
    title: str
    explanation: str
    scam_type: str | None
    patterns: list[re.Pattern[str]]


def pattern(words: str) -> re.Pattern[str]:
    """Build a pattern. Capitals in braces stand for the shared pieces below."""
    for name, piece in PIECES.items():
        words = words.replace("{" + name + "}", piece)
    return re.compile(words)


CURRENCY = r"(?:[a-z]{0,3}[\u20b9$\u20ac\u00a3\u20a6\u20b1\u20b5]|\b(?:rs|inr|usd|aed|sar|qar|pkr|bdt|npr|lkr|ksh|kes|ngn|ghs|zar|rm|php|sgd|aud|cad|nzd|gbp|eur|[rn](?=\d))\b\.?|\br(?=\d)|\bn(?=\d))"
PIECES = {
    "AMOUNT": rf"(?:{CURRENCY} ?(?:\d[\d,]{{0,12}}(?:\.\d{{1,2}})?k?\b|<number>)|(?<![\d,.])\d[\d,]{{0,12}}(?:\.\d{{1,2}})? ?(?:/-|(?:rs|rupees|inr|usd|dollars|aed|dirhams|k)\b))",
    # What people are told the money is for.
    "FOR": (
        r"(?:registration|application|enrol?lment|service|joining|onboarding|training|starter|joining kit|kit|certificat\w+|certification course|verification|background"
        r"|document\w*|processing|file|activation|account|admin\w*|security|caution|refundable|insurance|uniform|laptop|equipment|software|portal"
        r"|courier|delivery|shipping|interview|appointment|offer letter|placement|consultancy|clearance|medical|id card|badge|screening|installation"
        r"|slot|booking|induction|membership|set-?up|guidance|token)"
    ),
    "FEE": r"(?:fees?|charges?|deposits?)",
}

ASKED = r"(?:please|kindly|just|must|should|need to|needs to|have to|has to|required to|only|then|simply|first|now|and|to|by|you(?:'ll| will)?)"
UNLOCK = r"(?:unlock|activat\w+|releas\w+|withdraw\w*|continue|upgrade|reach|open)"
TASK = r"(?:tasks?|tiers?|levels?|batch(?:es)?|queues?|orders?|earnings?|commissions?|wallet|balance|payouts?|vip|bookings?|sets?|profit)"

# Order matters: words explained by one rule are not explained again by a later one.
RULES = [
    Rule(
        code="PAY_TO_UNLOCK",
        severity="strong",
        title="It asks you to add money to keep earning",
        explanation="Task scams show earnings on a screen, then ask for a recharge or deposit to unlock more tasks or withdraw. The money and the earnings are usually never paid out.",
        scam_type="task_scam",
        patterns=[
            pattern(r"\b(?:recharge|top[ -]?up)\b(?: (?:your|the|with|of|a|an|account|wallet|balance|only|just)){0,4} ?{AMOUNT}"),
            pattern(r"\brecharge (?:your|the) (?:\w+ )?(?:wallet|account|balance)\b|\brecharge to (?:continue|unlock|withdraw)\b|\bhigher recharge\b"),
            pattern(rf"\b(?:deposit|recharge|top[ -]?up|add|pay|transfer|put in|balance|payment) ?[^.!?\n]{{0,45}}?\b(?:to|will|and|that) {UNLOCK}\b[^.!?\n]{{0,45}}?\b{TASK}\b"),
            pattern(rf"\b(?:to|can) {UNLOCK}\b[^.!?\n]{{0,60}}?\b{TASK}\b[^.!?\n]{{0,60}}?\b(?:deposit\w*|recharge|top[ -]?up|pay|add|remit|send|transfer)\b(?:[^.!?\n]{{0,20}}?{{AMOUNT}})?"),
            pattern(rf"{{AMOUNT}}(?: [\w-]+){{0,3}} (?:to|will) {UNLOCK}\b[^.!?\n]{{0,45}}?\b{TASK}\b"),
            pattern(rf"\b{TASK} (?:requires?|needs?) [^.!?\n]{{0,20}}?{{AMOUNT}}(?: (?:deposit|top[ -]?up|recharge))?"),
            pattern(r"\bneed to (?:recharge|top[ -]?up)\b(?: \d[\d,]*)?"),
            pattern(r"\bnegative balance\b|\bbalance is negative\b|\b(?:lucky|combination|combo|merge) (?:merge )?orders?\b|\bvip (?:merchant )?tasks?\b|\bmerchant (?:tasks?|orders?)\b"),
        ],
    ),
    Rule(
        code="PAY_FIRST",
        severity="strong",
        title="It asks for money before you start",
        explanation="Real employers pay you. Being asked to pay to get or start a job is one of the clearest signs of a scam, even if the money is called refundable.",
        scam_type="upfront_fee",
        patterns=[
            # "registration and training fee of Rs 500", "Rs 500 joining fee"
            pattern(r"(?:{AMOUNT} )?(?:\b(?:one-?(?:time|off)|once-off|refundable|small|mandatory) )*\b{FOR}\b(?: (?:and |& |/ ?)?[\w-]+){0,3}? {FEE}\b(?:(?: of| is|:| -)? ?{AMOUNT})?"),
            # "pay Rs 500 for the background check", "deposit Rs 2,000 today"
            pattern(rf"(?:(?<=[.!?:,;\n-] )|(?<=\n)|(?<![\s\S])|\b{ASKED} )(?:pay|remit|deposit|transfer|send|submit)(?: (?:us|me|a|an|the|only|just|small|one-time|refundable|initial|amount|sum|of|fee|deposit|total)){{0,4}} {{AMOUNT}}(?! ?(?:per|each|every|an? (?:hour|day|week|month)|/|daily|hourly|weekly|monthly))"),
            # "purchase the starter pack of Rs 999"
            pattern(r"\b(?:purchase|buy) (?:the |a |your |our )?(?:[\w-]+ ){0,3}(?:pack|kit|equipment|laptop|materials?|software|uniform|course)\b(?:[^.!?\n]{0,60}?{AMOUNT})?"),
            # "a GHS 280 registration payment is required", "the deposit must be made first"
            pattern(r"(?:{AMOUNT} )?(?:(?:first|initial|assigned|small|refundable|registration|entry|starter) ){0,2}\b(?:payment|deposit|fee|charge)(?: of {AMOUNT})? (?:is|are|must be) (?:first |also )?(?:required|requested|needed|made first|paid (?:first|before))\b"),
            pattern(r"\bfees? ?(?:is |of |: ?|- ?)?{AMOUNT}"),
            pattern(r"{AMOUNT} (?:for|as) (?:the |your |a )?{FOR}\b(?: (?:kit|materials?|certificate|check|card|course|process)\b)?"),
            pattern(r"\b(?:after|once|when) (?:the |your )?(?:payment|deposit|fee)\b(?: (?:is|has been|are))?(?: (?:made|done|paid|confirmed|verified|received|recorded|cleared))?,? (?:you|your|i|we)\b(?: will|'ll)?"),
            # "walk in with resume and fee", "upload the payment receipt to receive your offer letter"
            pattern(r"\b(?:bring|with) (?:your )?(?:resume|cv|documents) and fees?\b"),
            pattern(r"\bpayment (?:receipt|proof|screenshot)\b[^.!?\n]{0,40}\b(?:offer|joining|appointment) (?:letter|instructions)"),
        ],
    ),
]


# Joining words between two halves of one request: "pay Rs 500" + "for the" + "training fee".
JOINING_WORDS = re.compile(r"[\s,]*(?:(?:as|for|of|the|a|an|your|and|mandatory|small|one-time|refundable)\s+)*")
LEADING_WORDS = re.compile(r"(?:(?:and|to|by|then|now|with|only|a|the)\s+)+")


def find_flags(message: str) -> list[RedFlag]:
    """Return every warning sign in the message, with the exact words that caused it."""
    text = plain(message)
    flags = []
    for rule in RULES:
        spans: list[tuple[int, int]] = []
        found = sorted(match.span() for wanted in rule.patterns for match in wanted.finditer(text))
        for start, end in found:
            if is_denied(text, start, end):
                continue
            if leading := LEADING_WORDS.match(text, start, end):
                start = leading.end()
            if spans and (start <= spans[-1][1] or JOINING_WORDS.fullmatch(text, spans[-1][1], start)):
                spans[-1] = (spans[-1][0], max(end, spans[-1][1]))
            else:
                spans.append((start, end))
        spans = [(start, end) for start, end in spans if not any(start < flag.end and flag.start < end for flag in flags)]
        for start, end in spans[:MAX_FLAGS_PER_RULE]:
            flags.append(
                RedFlag(
                    code=rule.code, severity=rule.severity, title=rule.title, evidence=message[start:end],
                    start=start, end=end, explanation=rule.explanation,
                )
            )
    return sorted(flags, key=lambda flag: flag.start)

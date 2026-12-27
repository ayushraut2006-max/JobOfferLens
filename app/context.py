"""Tell a request from a denial, a question or a warning, such as "no registration fee"."""

import re

SENTENCE_END = re.compile(r"[.!?](?=\s|$)|\n|;")

DENIAL = re.compile(
    r"\b(?:no|not|never|nor|neither|none|zero|without|cannot|(?:do|does|did|wo|would|ca|is|are|must|should)n't|dont|doesnt|wont|avoid|refuse)\b"
)
# "Don't delay, pay today" is still a request.
NOT_A_DENIAL = re.compile(r"\s+(?:only|just|a scam|a fraud|fake|delay|miss|worry|wait|forget|ignore|hesitate|be late|lose)\b")
# After one of these words the denial no longer applies: "no interview, but pay Rs 500".
ENDS_DENIAL = re.compile(r"\b(?:but|however|except|until|unless|instead|only|just|please|kindly|simply|once|after)\b| - ")
NEW_CLAUSE = re.compile(r"\b(?:it|it's|this|that|you|your|we|we'll|i|must|need|pay|deposit|send|share|transfer|recharge|remit|buy)\b")
MONEY_OR_ASKING = re.compile(r"\b(?:fees?|charg\w+|deposits?|pay\w*|costs?|money|ask\w*|request\w*|demand\w*|collect\w*|shar\w+|tak\w+)\b")

DENIED_AFTER = re.compile(
    r"^[^.!?;\n,]{0,25}?(?:(?:is|are|was|will be)? ?(?:not|never) (?:be )?(?:required|needed|necessary|charged|applicable|asked|collected|taken)"
    r"|[:=-]? ?(?:nil|zero|none|waived|free(?! ?(?:time|hours?|days?|moments?)))\b"
    r"|(?:paid|covered|borne|sponsored) by (?:the |our |your )?(?:company|employer|client|us)\b)"
    # Real government exams charge a small fee and exempt some groups.
    r"|^[^.!?;\n]{0,25}\bexempt"
)
# "We cover your visa fee"
THEY_PAY = re.compile(
    r"\b(?:we|company|employer)(?: will|'ll| shall| also| fully)* (?:cover|bear|sponsor|pay for|reimburse)s?\b[^,]{0,40}$"
    r"|\b(?:we(?: will|'ll| also)* pay|(?:company|employer)(?: (?:will|shall|also|fully))+ pay|(?:company|employer) pays)(?: the| your| any| all| full)*$|\b(?:can|may) claim(?: back)?(?: up ?to)?$"
    # "New staff get" + "Rs 700 for the uniform"
    r"|\b(?:you|staff|employees|we|company)(?: will| can| also)* (?:gets?|receives?|gives?|provides?|be paid)(?: you| up ?to)*$|\ballowance of$"
)
# "The company will" + "pay for your training". Without "will" it may be an order: "to join the company pay the fee".
THEY_WILL = re.compile(r"\b(?:we(?: will|'ll| shall| also| fully)*|(?:company|employer|client)(?: will| shall| also| fully)+)$")
PAY_A_COST = re.compile(r"(?:pay|bear|cover) (?:for|half|\d+ ?%|the|your|all|any|full)\b")
# Part of the job itself: "collecting security deposits from tenants"
JOB_DUTY = re.compile(r"\b(?:collect|process|record|handl|manag|refund|review|reconcil)\w* (?:the |all |and |any )?(?:(?!your |this )[\w-]+ )?$|\b(?:ask|help|guid|assist|remind|tell)\w* (?:our |the )?(?:customers?|clients?|guests?|visitors?)(?: to)? $")
QUESTION = re.compile(r"\b(?:is|are) there\b|\bdo (?:i|we) (?:need|have)\b|\b(?:should|must|why) (?:i|do i|we)\b|\bwhat (?:is|about)\b")
WARNING = re.compile(
    r"\b(?:beware|be careful|be aware|be cautious|anyone|someone|anybody|any (?:person|agent|caller|call|message|email)"
    r"|fraudsters?|scammers?|fake (?:agents?|recruiters?|calls?|emails?|messages?|offers?))\b"
    r".*\b(?:ask\w*|demand\w*|request\w*|collect\w*|claim\w*|seek\w*|for)\b"
)

# Money the candidate spent on the way to an interview: "your travel cost of Rs 1,840".
OWN_EXPENSE = (
    r"(?:(?:travel(?:l?ing)?|train|bus|flight|air|cab|taxi|auto|fuel|petrol|hotel|lodging|food|meals?|parking|conveyance|out[ -]of[ -]pocket|interview)(?: (?:and|or) [\w-]+)?"
    r" (?:costs?|expenses?|fares?|tickets?|bills?|claims?|reimbursements?|allowances?))"
)
# Only "we" can go without "will": "to join the company pay Rs 500" is an order.
THEY = r"\b(?:we(?: will|'ll| shall| have| also)*|(?:company|employer|hr|finance|accounts?)(?: team)?(?: will| shall| has| have| also)+)"
GIVEN_BACK = r"(?:approved|reimbursed|refunded|credited|(?:paid|transferred|sent) (?:in)?to you|paid by (?:us|the company))"
# The promise has to be about the expense itself, not about something else in the message.
EXPENSE_PAID_BACK = re.compile(
    rf"{THEY} (?:pay|paid|reimbursed?|refund(?:ed)?|cover(?:ed)?|credit(?:ed)?|approved?)(?: for)? (?:the |your |all )*{OWN_EXPENSE}\b"
    rf"|\b{OWN_EXPENSE}\b[^.!?\n]{{0,60}}?\b(?:is|are|was|were|has been|have been|will be|being) (?:now |already |fully )?{GIVEN_BACK}"
    rf"|{THEY} (?:approved?|reimbursed?|transfer(?:red)?|credit(?:ed)?|sent) [^.!?\n]{{0,25}}?\bfor (?:your |the )(?:interview )?(?:travel|conveyance)\b"
    rf"|\bfor (?:your |the )(?:interview )?(?:travel|conveyance) (?:is|was|has been|will be) (?:now |already )?{GIVEN_BACK}"
)
# Harmless uses of "pay" and "send": the employer paying, and the candidate sending proof.
NOT_ASKING = re.compile(
    rf"{THEY} (?:pay|paid|reimbursed?|refund(?:ed)?|cover(?:ed)?|credit(?:ed)?|transfer(?:red)?|sen[dt]|approved?)\b(?! (?:\w+ )?back\b)"
    rf"|\b(?:is|are|was|were|has been|have been|will be|being) (?:now |already |fully )?{GIVEN_BACK}"
    r"|\b(?:send|submit|share|upload|give|attach|forward)(?: us| me| hr)? (?:(?:your|the|all|original|a copy of|copies of|travel|train|bus|flight|cab|hotel) )*(?:tickets?|bills?|receipts?|invoices?|boarding pass(?:es)?)\b"
)
# Any of these left over means the message may still want money, so the warning stays.
STILL_ASKS = re.compile(
    r"\b(?:pay|paying|paid|payable|payment|g-?pay|phone ?pe|paytm|upi|deposit\w*|send|give|hand|clear|settle|arrange|transfer|remit|recharge|top[ -]?up|scan|buy|purchase|book|refund\w*"
    r"|fees?|charges?|registration|security|training|kit|visa|permit|advance|first|later|after (?:you )?(?:join|select|train)\w*)\b"
)


def is_repaid_expense(text: str, start: int, end: int) -> bool:
    """Say whether text[start:end] is a cost the employer is paying back to the candidate."""
    # The cost and the promise to pay it are often in neighbouring sentences. "Rs. 500" does not end one.
    before = " ".join(SENTENCE_END.split(text[max(0, start - 300) : start].replace("rs. ", "rs "))[-2:])
    after = " ".join(SENTENCE_END.split(text[end : end + 300].replace("rs. ", "rs "))[:2])
    nearby = f"{before}{text[start:end]}{after}".replace("rs. ", "rs ")
    return bool(EXPENSE_PAID_BACK.search(nearby)) and not STILL_ASKS.search(NOT_ASKING.sub(" ", nearby))


def sentence_around(text: str, start: int, end: int) -> tuple[str, str]:
    """Return the parts of the sentence before and after text[start:end]."""
    before = SENTENCE_END.split(text[max(0, start - 300) : start])[-1]
    after = text[end : end + 200]
    stop = SENTENCE_END.search(after)
    return before.strip(), after[: stop.end()] if stop else after


def is_denied(text: str, start: int, end: int) -> bool:
    """Say whether the words at text[start:end] are denied, asked about or warned against."""
    before, after = sentence_around(text, start, end)
    if after.rstrip().endswith("?") and QUESTION.search(before + text[start:end]):
        return True
    # The space stands for the one just before the evidence, which "before" has lost.
    if WARNING.search(before) or DENIED_AFTER.search(after) or THEY_PAY.search(before) or JOB_DUTY.search(before + " "):
        return True

    if PAY_A_COST.match(text, start) and THEY_WILL.search(before):
        return True

    denials = [found for found in DENIAL.finditer(before) if not NOT_A_DENIAL.match(before, found.end())]
    if not denials:
        return False
    last = denials[-1]
    between = before[last.end() :]
    if ENDS_DENIAL.search(between):
        return False
    # "You cannot join without paying" is a request.
    if last.group() == "without" and len(denials) > 1:
        return False
    first, comma, rest = between.partition(",")
    if not comma:
        return True
    # A list such as "no registration, training or kit fee" keeps the denial. A new clause ends it.
    if NEW_CLAUSE.search(rest) or NEW_CLAUSE.match(text, start):
        return False
    return bool(MONEY_OR_ASKING.search(first) or re.search(r"\bn?or\b", rest + text[start:end]))

"""The warning signs we look for, and how we find them in a message."""

import re
from typing import Literal, NamedTuple

from app.context import is_denied, is_repaid_expense
from app.schemas import RedFlag
from app.text import plain

# Enough to show a repeated request without filling the page with the same reason.
MAX_FLAGS_PER_RULE = 2
# These rules look for money the candidate pays, so money paid to the candidate is not a sign.
FEE_RULES = {"GOVERNMENT_JOB_FEE", "VISA_FEE", "PAY_FIRST"}


class Rule(NamedTuple):
    code: str
    severity: Literal["strong", "weak"]
    title: str
    explanation: str
    scam_type: str | None
    patterns: list[re.Pattern[str]]
    # The rule applies only when the message also mentions this.
    only_with: re.Pattern[str] | None = None


def pattern(words: str) -> re.Pattern[str]:
    """Build a pattern. Capitals in braces stand for the shared pieces below."""
    for name, piece in PIECES.items():
        words = words.replace("{" + name + "}", piece)
    return re.compile(words)


CURRENCY = r"(?:[a-z]{0,3}[\u20b9$\u20ac\u00a3\u20a6\u20b1\u20b5]|\b(?:rs|inr|usd|aed|sar|qar|pkr|bdt|npr|lkr|ksh|kes|ngn|ghs|zar|rm|php|sgd|aud|cad|nzd|gbp|eur|[rn](?=\d))\b\.?|\br(?=\d)|\bn(?=\d))"
UNIT = r"(?:rs|rupees|inr|usd|dollars|aed|dirhams|k|bucks|pesos?|euros?|rubles|riyals?|baht|yen|won|dinars|ringgit|ghs|php|pounds)"
PIECES = {
    "AMOUNT": rf"(?:{CURRENCY} ?(?:\d[\d,]{{0,12}}(?:\.\d{{1,2}})?k?\b(?: (?:lakhs?|lacs?|thousand)\b)?|<number>)|(?<![\d,.])\d[\d,]{{0,12}}(?:\.\d{{1,2}})? ?(?:/-|{UNIT}\b)|\b(?:(?:one|two|three|four|five|six|seven|eight|nine|ten|fifteen|twenty|thirty|forty|fifty) )?(?:hundred|thousand|lakh) {UNIT}\b)",
    # A pay figure, with or without a currency. Datasets hide some numbers behind a tag.
    "PAY": rf"(?:{CURRENCY} ?)?(?:<(?:phone_)?number>|\d[\d,]{{1,12}}(?:\.\d{{1,2}})?)(?: ?{UNIT}\b)?",
    # What people are told the money is for.
    "FOR": (
        r"(?:registration|application|enrol?lment|service|joining|onboarding|training|starter|joining kit|kit|certificat\w+|certification course|verification|background"
        r"|document\w*|processing|file|activation|account|admin\w*|security|caution|refundable|insurance|uniform|laptop|equipment|software|portal"
        r"|courier|delivery|shipping|interview|appointment|offer letter|placement|consultancy|clearance|medical|id card|badge|screening|installation"
        r"|slot|booking|induction|membership|set-?up|guidance|token|form|papers)"
    ),
    "CHAT": r"(?:wh?ats?[ -]?app|wasap|whats(?=:)|telegram|signal (?:app|on your)|kakaotalk|wechat|line id)",
    # Work described only by its hours or place, not by a role.
    "ANY_JOB": r"(?:(?:part|full)[ -]?(?:/ ?|and |or )?(?:part|full)?[ -]?time(?: ?/ ?full[ -]?time)?(?: (?:job|work|employment|staff|team|jobs))?|(?:an |the )?online (?:part[ -]?time )?(?:job|work)|work(?:ing)? (?:from|at) home)",
    "GIVE": r"(?:share|send|provide|give|tell|forward|submit|confirm|read out|reply with|need|want)",
    "BANK_LOGIN": r"(?:(?:net ?banking|internet banking|online banking|bank) (?:login|log-in|password|credentials|username|user ?id|details and password)|net ?banking details)",
    "SECRET": (
        r"(?:otps?|one[ -]?time (?:password|passcode|code|pin)s?|verification code|(?:\d|four|six)[ -]digit (?:code|pin|number)|(?:upi|atm|card|debit card|credit card|bank) pin|m-?pin|cvv"
        r"|(?:net ?banking|internet banking|online banking|bank|email|card) (?:login|password|credentials|username|user ?id)|net ?banking details"
        r"|your passwords?|seed phrase|recovery phrase|private key|wallet key)"
    ),
    "PAY_APP": r"(?:google ?pay|g-?pay|phone ?pe|paytm|zelle|venmo|cash ?app)",
    "SCREEN_APP": r"(?:any ?desk|team ?viewer|quick ?support|rust ?desk|air ?droid|screen[ -]?(?:share|sharing|mirroring))",
    # The words between a code and "send it to me". "Your OTP is 1234. Do not share it" is a real bank message.
    "UP_TO": r"(?:(?!\b(?:not|never|no|don't|dont|avoid|anyone)\b)[^!?\n]){0,60}?",
    "FUNDS": r"(?:payments?|cheques?|checks|funds|money|transfers|cash)",
    # Uses ID, so it has to come first.
    "SEND_ID": r"(?:share|send|submit|provide|upload|give|forward|e?-?mail|whatsapp|need|want|require)\b[^.!?\n()]{0,70}?\b{ID}",
    "ID": (
        r"(?:aadhaa?rs?(?: card| number)?|pan(?: card| number)|(?<=and )pan\b|pan(?=,| and| &)|passport (?:copy|number|details|scan|photo|first|front)|(?<=your )(?:passport(?! size)|pan)\b"
        r"|(?:copy|photo|picture|scan|image)s? of (?:your |the )?(?:passport|id|bank passbook)"
        r"|(?:bank )?account number|bank (?:account )?(?:details|number|name|passbook)|ifsc|voter id|ssn|social security (?:number|card)|bvn|national id|id (?:card|number|copy)"
        r"|driving licen[cs]e|cancelled cheque|selfie|tax number)"
    ),
    # Telling, or refusing to tell, who the employer is.
    "NAME_COMPANY": (
        r"(?:(?:tell|share|reveal|disclose|give|send|say|name|inform)\w*(?: (?:you|to you|with you))?(?: (?:about|of))? (?:the |our )?(?:(?:company|employer|client|firm)(?:'s)? (?:name|identity)\b|name of the (?:company|employer|client|firm)\b)"
        r"|(?:company|employer|client|firm)(?:'s)? (?:name|identity) (?:is |are |will be |can be |to be |cannot be |can't be )?(?:only )?(?:shared|told|given|revealed|disclosed|sent)\b)"
    ),
    "LINK_START": r"(?<![\w.-])(?:https?://)?",
    "PATH": r"\b(?:/(?:[\w./?=&%-]*[\w/])?)?",
    "SITE_WORD": r"(?:job|career|task|work|login|secure|verify|pay|hr|recruit|hiring|hire|offer|onboard|bonus|apply|portal|entry|review|earn|shift|stay|hotel|staff)",
    "FEE": r"(?:fees?|charges?|deposits?)",
}

ASKED = r"(?:please|kindly|just|must|should|need to|needs to|have to|has to|required to|only|then|simply|first|now|and|to|by|you(?:'ll| will)?)"
UNLOCK = r"(?:unlock|unfreeze|tak(?:e|ing) out|cash(?:ing)? out|activat\w+|releas\w+|withdraw\w*|continue|upgrade|reach|open)"
TRAVEL = r"(?:visa|work permit|permit|immigration|embassy|ticket|flight|emigration|sponsorship|lmia)"
TASK = r"(?:tasks?|tiers?|levels?|batch(?:es)?|queues?|orders?|earnings?|commissions?|wallet|balance|payouts?|vip|bookings?|sets?|profit)"

ASKS_FOR_PAYMENT = [
    # "registration and training fee of Rs 500", "Rs 500 joining fee"
    pattern(r"(?:(?<!we )(?<!we'll )(?<!we will )\b(?:pay|deposit|remit) (?:the |a |an |your |our )?)?(?:{AMOUNT} )?(?:\b(?:one-?(?:time|off)|once-off|refundable|small|mandatory) )*\b{FOR}\b(?: (?:and |& |/ ?)?[\w-]+){0,3}? {FEE}\b(?:(?: of| is|:| -)? ?{AMOUNT})?"),
    # "pay Rs 500 for the background check", "deposit Rs 2,000 today"
    pattern(rf"(?:(?<=[.!?:,;\n-] )|(?<=\n)|(?<![\s\S])|\b{ASKED} )(?:pay|remit|deposit|transfer|send|submit|{{PAY_APP}})(?: (?:us|me|a|an|the|only|just|small|one-time|refundable|initial|amount|sum|of|fee|deposit|total)){{0,4}} {{AMOUNT}}(?! ?(?:per|each|every|an? (?:hour|day|week|month)|/|daily|hourly|weekly|monthly))"),
    # "Pay starts at $12 an hour" is about wages.
    pattern(r"(?:(?<=[.!?:,;\n-] )|(?<=\n)|(?<![\s\S])|\b(?:please|kindly|just|must|should|need to|have to|you|you will|you can|when|by|staff|candidates?|members|everyone) )(?:pay|paying|depositing|arrange)(?! (?:you|them|him|her|his|their|staff|employees|workers)\b)(?: (?!(?:starts?|starting|is|rates?|ranges?|scale|from|up|between|at|begins?|varies|depends|will|can|grade|package)\b)[\w-]+){0,4}? {AMOUNT}(?! ?(?:per|each|every|an? (?:hour|day|week|month)|/|daily|hourly|weekly|monthly))"),
    pattern(r"\b(?:we|agency|company|agent|office|consultancy|team|hr)(?: will| also| only| just)* (?:charges?|takes?|collects?) {AMOUNT}"),
    pattern(r"{AMOUNT},? (?:(?:is|are) (?:pending|due|unpaid|collected|payable)|pay (?:after|before|when|once))\b"),
    pattern(r"\b(?:small|refundable|nominal|minor|token|minimum|clearance|release) (?:charge|sum|amount|deposit|fee|payment) of {AMOUNT}"),
    # "purchase the starter pack of Rs 999"
    pattern(r"\b(?:purchase|buy) (?:the |a |your |our )?(?:[\w-]+ ){0,3}(?:pack|kit|equipment|laptop|materials?|software|uniform|course)\b(?:[^.!?\n]{0,60}?{AMOUNT})?"),
    # "a GHS 280 registration payment is required", "the deposit must be made first"
    pattern(r"(?:{AMOUNT} )?(?:(?:first|initial|assigned|small|refundable|registration|entry|starter) ){0,2}\b(?:payment|deposit|fee|charge)(?: of {AMOUNT})? (?:is|are|must be) (?:first |also )?(?:required|requested|needed|made first|paid (?:first|before))\b"),
    pattern(r"\bfees? ?(?:is |of |: ?|- ?)?{AMOUNT}"),
    pattern(r"\b(?:joining|starter|training|welcome) (?:kit|pack) ?(?:is |of |: ?|- ?)?{AMOUNT}|\b(?:registration|joining|activation) is {AMOUNT}"),
    pattern(r"\b(?:requires?|needs?) (?:an? )?(?:[\w-]+ ){0,2}(?:deposit|fee|payment) of {AMOUNT}"),
    pattern(r"{AMOUNT} (?:for|as) (?:the |your |a )?(?:job )?{FOR}\b(?: (?:kit|materials?|certificate|check|card|course|process)\b)?"),
    pattern(r"\b(?:after|once|when) (?:the |your )?(?:payment|deposit|fee)\b(?: (?:is|has been|are))?(?: (?:made|done|paid|confirmed|verified|received|recorded|cleared))?,? (?:you|your|i|we)\b(?: will|'ll)?"),
    pattern(r"\bpay for (?:your |the |an? )(?:own )?(?:[\w-]+ )?{FOR}\b(?: (?:check|kit|course|materials?))?"),
    # "transfer the registration amount", "security amount Rs 3,000"
    pattern(r"(?:\b(?:pay|transfer|deposit|send|clear|submit) (?:(?:the|your|a|full) ){0,2})?\b{FOR} (?:amount|money|costs?|expenses?)(?: of| is|:| -)? ?{AMOUNT}|\b{FOR} (?:will )?costs? you {AMOUNT}|\b(?:pay|transfer|deposit|send|clear|submit) (?:(?:the|your|a|full) ){0,2}{FOR} (?:amount|money)\b"),
    pattern(r"\bcosts? (?:of|for) (?:the |your )?{FOR}\b[^.!?\n]{0,25}?{AMOUNT}|\bregistration ?[:-]? ?{AMOUNT}"),
    pattern(r"\b(?:only|just|pay|send|costs?|it is) {AMOUNT} to (?:register|join|enrol?l|apply|sign up|book|reserve)\b"),
    pattern(r"\badvance of {AMOUNT} (?:is (?:needed|required)|must be paid|has to be paid|to (?:hold|book|confirm|start|join|get|reserve|secure))\b"),
    pattern(r"\bpay \d{1,2} ?(?:%|percent)[^.!?\n]{0,25}?\b(?:in advance|now|upfront|first)\b"),
    pattern(r"\b(?:make|do|complete|clear|finish) (?:(?:the|a|an|your|initial|small|first|one[ -]time) ){0,3}payment (?:of {AMOUNT}|to (?:get|confirm|receive|join|start|book|activate|secure))"),
    pattern(r"{AMOUNT} (?:has to|must|needs to|should|is to) be (?:paid|deposited|transferred|sent)\b(?: (?:for|before|to) (?:the |your )?[\w-]+)?"),
    pattern(r"\b(?:buy|purchase) (?:an? |the |your |our )?(?:[\w-]+ ){0,3}(?:id|login|plan|membership|licen[cs]e|account|subscription)\b[^.!?\n]{0,20}?{AMOUNT}"),
    pattern(rf"(?:(?<=[.!?:,;\n-] )|(?<=\n)|(?<![\s\S])|\b{ASKED} )scan (?:the |this |our |my )?(?:qr|bar ?code|code)\b[^.!?\n]{{0,20}}?\b(?:pay|send|transfer|deposit)\b"),
    # Said of a named person, because "we give Rs 5,000" is the employer paying.
    pattern(r"\b(?:give|hand(?: over)?) {AMOUNT}(?: in cash)? to (?:the |our |my |an? )?(?:agent|officer|manager|hr|guard|coordinator|consultant|staff|executive)\b"),
    pattern(r"\b(?:only|just|pay|send|need) {AMOUNT} (?:in |as )?(?:an )?advance\b(?! (?:salary|pay|wages))"),
    pattern(r"(?:\bpay )?\bhalf (?:of )?(?:the |your )?(?:[\w-]+ )?(?:money|amount|payment|fee)? ?(?:now|today|first|in advance|upfront)\b[^.!?\n]{0,10}?\b(?:half|rest|remaining|balance)\b[^.!?\n]{0,15}?\b(?:after|later|when|once)\b"),
    # "walk in with resume and fee", "upload the payment receipt to receive your offer letter"
    pattern(r"\b(?:bring|with) (?:your )?(?:resume|cv|documents) and fees?\b"),
    pattern(r"\bpayment (?:receipt|proof|screenshot)\b[^.!?\n]{0,40}\b(?:offer|joining|appointment) (?:letter|instructions)"),
]

SIMPLE_WORK = re.compile(
    r"\b(?:simple|easy|basic typing|typing (?:work|jobs?)|copy[ -]paste|no (?:experience|skills?|target|qualification)|from (?:your|home|anywhere|any) ?(?:phone|mobile)?"
    r"|online tasks?|(?:rate|rating|review|like|liking|follow|watch|subscribe)\w* |part[ -]?time|part ?/ ?full|typing|minutes (?:a|per) day|hotel|clips?"
    r"|online|(?:at|on the) home|(?:mobile|cell|smart) ?phones?|easily|no time limit|any ?time|spare time)\b"
)
PAID_WORK = re.compile(r"\b(?:earn\w*|pay\w*|paid|commissions?|income|salary|bonus|make|get)\b|[\u20b9$\u20ac\u00a3\u20a6\u20b1]")
GOVERNMENT_JOB = re.compile(
    r"\b(?:(?:govt|government|sarkari|central|state|federal)\.? (?:[\w-]+ ){0,2}(?:jobs?|posts?|recruitment|vacanc(?:y|ies)|services?|department|schemes?)"
    r"|railways? (?:[\w-]+ ){0,4}(?:jobs?|posts?|recruitment|vacanc(?:y|ies))|ssc|upsc|psu|n-power|post office|indian (?:army|navy|air force|railways?))\b"
)

# Order matters: words explained by one rule are not explained again by a later one.
RULES = [
    Rule(
        code="SECRET_CODE",
        severity="strong",
        title="It asks for a secret code or bank login",
        explanation="No employer needs your OTP, PIN, CVV or bank password. Anyone who has them can take money from your account.",
        scam_type="identity_theft",
        patterns=[
            # Start at the nearest verb, so "send your Aadhaar, share the OTP" stays two requests.
            pattern(r"\b{GIVE}\b(?:(?!\b{GIVE}\b)[^.!?\n]){0,60}?\b{SECRET}\b"),
            pattern(r"\b{SECRET}\b{UP_TO}\b(?:share|send|give|tell|forward|read(?: out)?) (?:me |us )?(?:it|them|that|this)\b(?! (?:job|post|message|link|page))"),
            pattern(r"\b(?:tell|give|read|forward) (?:me|us) (?:the|that) (?:[\w-]+ )?code\b|\b(?:needs|wants|waiting for) (?:the |your |that |an )?{SECRET}\b"),
            pattern(r"\b{SECRET}\b{UP_TO}\b(?:share|send|give|tell|forward|read(?: out)?) (?:(?:it |this )?(?:to |with |for )?(?:me|us|hr|our|job)\b)(?: the (?:number|code))?"),
            pattern(r"\b(?:what(?:'s| is| was)|which) (?:the |your )?{SECRET}\b[^.!?\n]{0,40}\?"),
            pattern(r"\bcode\b{UP_TO}\b(?:read|tell|send|forward) (?:it|that|them) (?:out )?to (?:me|us|hr)\b"),
            pattern(r"\b(?:call|contact|message|ask)(?:ing|s)? (?:you )?for (?:the |your |an? )?{SECRET}\b"),
            # An employer's own site can ask for a sign-in code, but a chat never needs one.
            pattern(r"\b(?:enter|type|put|fill)\b[^.!?\n]{0,30}?\b{SECRET} (?:here|below|in (?:this|the) (?:chat|group))\b"),
            pattern(r"\b(?:enter|type|put|fill|use|write)\b[^.!?\n]{0,20}?\byour [^.!?\n]{0,30}?\b(?:(?:upi|atm|card|debit card|credit card|bank) pin|m-?pin|cvv)\b"),
            # Codes are often typed into an employer's own site, but a bank login never is.
            pattern(r"\b(?:enter|fill|verify|update|log ?in)\b[^.!?\n]{0,40}?\b{BANK_LOGIN}\b|\benter your password (?:and|to) verify\b"),
        ],
    ),
    Rule(
        code="SCREEN_SHARING",
        severity="strong",
        title="It asks you to install a screen-sharing app",
        explanation="These apps let a stranger see or control your phone, including your bank app and codes. No employer needs that to hire you.",
        scam_type="identity_theft",
        patterns=[
            # Support jobs install these apps for customers, not for the person applying.
            pattern(r"\b(?:install|download|open|get|keep|start|run|launch)\b (?:(?:the|an?|our|this|app|application|called) ){0,3}{SCREEN_APP}\b(?: app)?(?![^.!?\n]{0,40}\b(?:customers?|clients?|users?|employees)\b)"),
        ],
    ),
    Rule(
        code="MOVE_MONEY",
        severity="strong",
        title="It asks you to move money or parcels for someone else",
        explanation="Passing on money, cheques or parcels for strangers can make you part of a crime. Cheques often bounce later, and the bank can ask you to repay them.",
        scam_type="money_mule",
        patterns=[
            # Being paid into your own account is normal, so it must be someone else's money or be passed on.
            pattern(r"\b(?:receiv\w+|accept\w*|collect\w*) (?:[\w-]+ ){0,2}?(?:customer|client|company|business|buyer|third[ -]party)s?'? {FUNDS}\b[^.!?\n]{0,40}?\b(?:(?:in|into|to|through|via|at) your (?:own |personal |home )?(?:bank |home )?(?:account|address|bank|home)|at home)\b(?:[^.!?\n]{0,30}?\b(?:transfer|forward|send|deposit|pass|convert)\w*\b(?: (?:them|it|the|on|to|our|company|rest|balance|supplier|account)){1,5})?"),
            pattern(r"\b(?:receiv\w+|accept\w*|collect\w*)\b[^.!?\n]{0,40}?\b{FUNDS}\b[^.!?\n]{0,60}?\b(?:(?:in|into|to|through|via|at) your (?:own |personal |home )?(?:bank |home )?(?:account|address|bank|home)|at home)\b[^.!?\n]{0,30}?\b(?:transfer|forward|send|deposit|pass|convert)\w*\b(?: (?:them|it|the|on|to|our|company|rest|balance|supplier|account)){1,5}"),
            pattern(r"\breceiv\w+ (?:[\w-]+ ){0,4}cheques?\b(?:[^.!?\n]{0,60}?\b(?:deposit|forward|send|transfer)\w*(?: (?:them|it|the|each))?)?"),
            pattern(r"\bdeposit (?:[\w-]+ ){0,3}cheques?\b"),
            pattern(r"\b(?:forward|send|transfer|remit|wire)\w* (?:on )?(?:the |any |each |that )?(?:[\w-]+ )?(?:balance|remainder|rest|difference|remaining (?:\w+ )?(?:funds|money|amount|balance)|funds|cleared \w+) (?:\w+ )?(?:on )?to\b(?: (?:our|the|my|a|your)(?: [\w-]+){1,2})?"),
            pattern(r"\bopen (?:a |an )?(?:new )?(?:bank account|crypto wallet)\b[^.!?\n]{0,70}?\b(?:share|send|give|hand over)\b[^.!?\n]{0,20}?\b(?:login|details|access|passbook|card)\b"),
            pattern(r"\b(?:use|using|rent|need) your (?:own |personal )?(?:bank )?account (?:to|for)\b(?: [\w-]+){1,4}"),
            pattern(r"\b(?:let|allow) (?:us|me|our [\w-]+) (?:to )?use your (?:bank )?account\b|\b(?:give|rent|lend) (?:out |us )?your (?:bank )?account (?:on|for) rent\b"),
            pattern(r"\b(?:keep|take)(?:ing)? (?:(?:your|a|the) )?(?:\d{1,2} ?(?:%|percent)|{AMOUNT}|share|cut|part|commission|percentage)[^.!?\n]{0,50}?\b(?:send|transfer|forward|pass|deposit)\w* (?:on |me |us )?(?:the |any )?(?:rest|remaining|balance|remainder)\b"),
            pattern(r"\b(?:deposit|credit|transfer|send|put)\w* (?:the |some )?(?:money|funds|cash|amounts?) (?:in|into|to) your (?:bank )?account\b[^.!?\n]{0,30}?\b(?:withdraw[^.!?\n]{0,15}? and (?:give|hand|send|pass|deposit)|transfer|forward|send|hand)\b(?: (?:it|cash|them))?"),
            pattern(r"\bopen (?:new )?bank accounts? (?:for|in the name of) (?:us|our)\b"),
            pattern(r"\b(?:collect|accept|pick up) (?:[\w-]+ ){0,3}(?:parcels?|packages?) at (?:your )?(?:home|own|address)\b"),
            pattern(r"\b(?:parcels?|packages?)\b[^.!?\n]{0,60}?\b(?:post|send|ship|mail) (?:them|it) (?:again|abroad|overseas|onwards?)\b"),
            pattern(r"\bre-?ship(?:ping|s|ped)?\b(?: (?:it|them|parcels?|packages?|items|goods))?"),
            pattern(r"\breceiv\w+ (?:[\w-]+ ){0,3}(?:parcels?|packages?)\b[^.!?\n]{0,40}?\b(?:at (?:your|their) (?:home |own )?(?:address|home)|and (?:re)?(?:forward|send|ship))\b"),
            pattern(r"\b(?:buy|purchase|get|send) (?:[\w-]+ ){0,4}gift ?cards?\b"),
            pattern(r"\breceive (?:a |some )?(?:payment|transfer|funds|money) (?:for|on behalf of) (?:me|us|our)\b"),
        ],
    ),
    Rule(
        code="GOVERNMENT_JOB_FEE",
        severity="strong",
        title="It asks for money for a government job",
        explanation="Government jobs are never sold. Real exam fees are small and are paid only on the official website, not to a person or an agent.",
        scam_type="government_job",
        patterns=[*ASKS_FOR_PAYMENT, pattern(r"\btotal (?:cost|price|charges?|amount)(?: is|:)? ?{AMOUNT}"), pattern(r"\b(?:through|via|by|under) (?:a |the )?(?:special|vip|minister\w*|management|direct|back ?door) (?:quota|entry|reference|contacts?)\b")],
        only_with=GOVERNMENT_JOB,
    ),
    Rule(
        code="VISA_FEE",
        severity="strong",
        title="It asks you to pay for a visa or work permit",
        explanation="Genuine overseas employers do not collect visa or permit money through an agent's account. Visa fees are paid to the embassy or its official centre.",
        scam_type="overseas_job",
        patterns=[
            pattern(rf"(?:\b(?:pay|remit|deposit|send|transfer) )?(?:{{AMOUNT}} )?(?:the |a |your )?\b{TRAVEL}\b(?:[ ,/&-]+(?:and )?[\w-]+){{0,4}}? {{FEE}}\b(?:(?: of| is|:| -)? ?{{AMOUNT}})?"),
            pattern(rf"\b(?:pay|remit|deposit|send|transfer) (?:[\w-]+ ){{0,3}}?{{AMOUNT}}[^.!?\n]{{0,40}}?\b{TRAVEL}\b"),
            pattern(rf"\b{TRAVEL}\b[^.!?\n]{{0,40}}?,? (?:please |kindly |just |you must |you need to )(?:pay|remit|deposit|send|transfer) [^.!?\n]{{0,25}}?{{AMOUNT}}"),
            pattern(rf"\b{TRAVEL}\b[^.!?\n]{{0,25}}?\bcosts? (?:you )?(?:[\w-]+ ){{0,2}}?{{AMOUNT}}"),
            pattern(rf"{{AMOUNT}}(?: from (?:you|each|every)(?: [\w-]+)?)? for (?:[\w-]+ ){{0,2}}?{TRAVEL}\b"),
            pattern(rf"\bcosts? (?:of|for) (?:the |your |an? )?{TRAVEL}\b[^.!?\n]{{0,30}}?{{AMOUNT}}"),
            pattern(rf"\bpay\b(?: (?:[\w-]+|\d+%)){{0,3}}? (?:the |your )?{TRAVEL} (?:money|costs?|amount)\b"),
            pattern(rf"\bneeds? {{AMOUNT}} for (?:[\w-]+ ){{0,3}}?{TRAVEL}\b"),
        ],
    ),
    Rule(
        code="PAY_TO_UNLOCK",
        severity="strong",
        title="It asks you to add money to keep earning",
        explanation="Task scams show earnings on a screen, then ask for a recharge or deposit to unlock more tasks or withdraw. The money and the earnings are usually never paid out.",
        scam_type="task_scam",
        patterns=[
            pattern(r"\b(?:recharge|top[ -]?up)\b(?: (?:your|the|with|of|a|an|account|wallet|balance|only|just)){0,4} ?{AMOUNT}"),
            pattern(r"\brecharge (?:your|the) (?:\w+ )?(?:wallet|account|balance)\b|\brecharge to (?:continue|unlock|withdraw)\b|\bhigher recharge\b"),
            pattern(rf"\b(?:deposit|recharge|top[ -]?up|add|pay|transfer|put in|balance|payment) ?[^.!?\n]{{0,45}}?\b(?:to|will|and|that|can) {UNLOCK}\b[^.!?\n]{{0,45}}?\b{TASK}\b"),
            pattern(rf"\b(?:to|can|before) {UNLOCK}\b[^.!?\n]{{0,60}}?\b{TASK}\b[^.!?\n]{{0,60}}?\b(?:deposit\w*|recharge|top[ -]?up|pay|add|remit|send|transfer|put in)\b(?:[^.!?\n]{{0,20}}?{{AMOUNT}})?"),
            pattern(rf"{{AMOUNT}}(?: [\w-]+){{0,3}} (?:to|will) {UNLOCK}\b[^.!?\n]{{0,45}}?\b{TASK}\b"),
            pattern(rf"\b{TASK} (?:requires?|needs?) [^.!?\n]{{0,20}}?{{AMOUNT}}(?: (?:deposit|top[ -]?up|recharge))?"),
            pattern(rf"\b(?:add|put|deposit|transfer) {{AMOUNT}} (?:to|into|in) (?:your|the) (?:task |app |work )?(?:balance|wallet|account)\b(?: to {UNLOCK}(?: it)?)?"),
            pattern(rf"\b(?:add|put|deposit|invest)(?:ing)? {{AMOUNT}}(?! ?(?:per|for each|for every|/))[^.!?\n]{{0,30}}?\b{TASK}\b|\b{TASK}\b[^.!?\n]{{0,20}}?\bby (?:adding|depositing|paying) {{AMOUNT}}"),
            pattern(r"\b(?:pay|clear) (?:(?:the|an?|your) )?(?:release|clearance|withdrawal|settlement) (?:charges?|fees?|tax|amount)\b"),
            pattern(r"\b(?:need to|must|have to|please|kindly) (?:recharge|top[ -]?up)\b(?: \d[\d,]*)?"),
            pattern(r"\byour (?:[\w-]+ ){0,2}(?:balance|wallet|account) (?:is|has|shows)\b[^.!?\n]{0,15}?\b(?:short|negative|insufficient|minus|frozen|locked|blocked)\b(?: by {AMOUNT})?"),
            # "prepay Rs 1000 and you get Rs 1300 back"
            pattern(r"\b(?:pre-?pay|deposit|invest|send|put|put in) {AMOUNT}[^.!?\n]{0,30}?\b(?:get|receive|earn|take) (?:back )?{AMOUNT}(?: back)?"),
            pattern(r"\bnegative balance\b|\bbalance is negative\b|\b(?:lucky|combination|combo|merge) (?:merge )?orders?\b|\bvip (?:merchant )?tasks?\b|\bmerchant (?:tasks?|orders?)\b"),
        ],
    ),
    Rule(
        code="PAY_FIRST",
        severity="strong",
        title="It asks for money before you start",
        explanation="Real employers pay you. Being asked to pay to get or start a job is one of the clearest signs of a scam, even if the money is called refundable.",
        scam_type="upfront_fee",
        patterns=ASKS_FOR_PAYMENT,
    ),
    Rule(
        code="FREE_EMAIL",
        severity="weak",
        title="The recruiter uses a free email address",
        explanation="Company recruiters normally write from the company's own address. Some small businesses do use free email, so check on the company's website.",
        scam_type=None,
        patterns=[pattern(r"[\w.+-]{1,64}@(?:gmail|googlemail|yahoo|ymail|outlook|hotmail|live|rediffmail|aol|icloud|proton|protonmail)\.(?:[a-z]{2,3}\.)?[a-z]{2,3}\b")],
    ),
    Rule(
        code="CHAT_ONLY",
        severity="weak",
        title="It moves you to a chat app",
        explanation="Scammers prefer WhatsApp or Telegram because accounts are easy to open and leave. Ask for a company email address and call the company's listed number.",
        scam_type=None,
        patterns=[
            pattern(r"\b(?:contact|message|msg|text|reply|join|add|call|chat|reach|ping|write|send|share|connect|dm|via|through|by|on|to|at|or|/) ?(?:[\w'-]+ ){0,4}?(?:/ ?)?{CHAT}\b(?: (?:only|group|channel|number))?(?:(?: at| on|:)? ?\+?\d[\dx -]{7,14})?"),
            pattern(r"\b{CHAT}(?: (?:me|us|now|at|on|number|contact|understand))? ?:? ?(?:<url>|https?:|\+?\d[\dx -]{7,14}|<phone_number>|now\b)"),
            pattern(r"\b(?:wa\.me|t\.me|chat\.whatsapp\.com)/[\w+/-]+"),
        ],
    ),
    Rule(
        code="NO_INTERVIEW",
        severity="weak",
        title="It offers a job with no interview",
        explanation="Most employers speak to you before making an offer. An instant offer is often used to rush you into paying or sharing documents.",
        scam_type=None,
        patterns=[
            pattern(r"\bno (?:cv,? |resume,? |experience,? |test,? |exam,? )?(?:or |and )?(?:interviews?|exam(?! fees?))\b(?: (?:is |are )?(?:required|needed|necessary))?"),
            pattern(r"\binterviews? (?:is |are )?not (?:required|needed|necessary)\b|\bwithout (?:any |an )?(?:interview|exam)\b"),
            pattern(r"\bdirect(?:ly)? (?:selected|selection|joining|hiring|appointed)\b|\bback ?door (?:entry|job|joining)\b|\bselected without\b"),
        ],
    ),
    Rule(
        code="URGENCY",
        severity="weak",
        title="It rushes you",
        explanation="Pressure to act quickly leaves you no time to check. A real offer will still be there after you call the company.",
        scam_type=None,
        patterns=[
            pattern(r"\b(?:limited|few|last few|only \d+) (?:seats?|slots?|spots?|places?|openings?|positions?)(?: (?:left|remaining|only|available))?\b"),
            pattern(r"\b(?:within|in the next|in next) (?:the next )?\d+ ?(?:hours?|hrs?|minutes?|mins?)\b(?! of\b)|\b(?:before|by) (?:tonight|midnight|tomorrow morning|end of (?:the )?day)\b"),
            pattern(r"\b(?:offer|link|batch|slot|registration|window|group|intake)s? (?:will )?(?:closes?|expires?|ends?|fills?)\b(?: (?:tonight|today|soon|fast|in|at|on|by|tomorrow|this)\b)?"),
            pattern(r"\b(?:hurry(?: up)?|act (?:now|fast)|reply (?:fast|now|immediately)|register (?:now|fast)|today only|avoid cancellation|don't miss (?:this|out|it)|contact (?:\w+ ){0,3}immediately)\b"),
            pattern(r"\b(?:holding|hold|reserve|secure|lose|keep) your (?:place|spot|slot|seat)\b"),
        ],
    ),
    Rule(
        code="EASY_PAY",
        severity="weak",
        title="It promises good pay for very simple work",
        explanation="Offers of high daily pay for a few minutes on your phone are a common way to draw people in. Compare the pay with similar jobs.",
        scam_type=None,
        patterns=[
            pattern(r"\b(?:earn(?:ing)?s?|make|get|receive|pay(?:ing|s)?|salary|income|commission)\b[^.!?\n]{0,30}?{AMOUNT}(?: ?(?:-|to|and) ?{AMOUNT})?[^.!?\n]{0,12}?(?:\b(?:per|a|an|each|every|for each|for every) |/ ?)(?:day|week|task|review|video|rating|set|booking|batch|like)\b"),
            pattern(r"\b(?:earn(?:ing)?s?|make|get|pay(?:ing|s)?|salary|income)\b[^.!?\n]{0,30}?{AMOUNT}(?: ?(?:-|to|and) ?{AMOUNT})? (?:daily|weekly)\b"),
            pattern(r"\b(?:earn\w*|make|get|reach|receive|income|wages?|salary|pay|payment|daily|upto|up to)\b[^.!?\n]{0,30}?{PAY}(?: ?(?:-|to|and|~) ?{PAY})?(?! ?(?:times|hours?|hrs|minutes|calls))(?: ?[a-z]{1,8}){0,2}? ?(?:(?:in |for )?(?:per|a|each|every) ?day|/ ?day|daily|everyday)\b"),
            pattern(r"\bdaily (?:salary|income|wages?|pay|payment|earnings?)\b[^.!?\n]{0,15}?{PAY}(?: ?(?:-|to|and) ?{PAY})?|\bdaily (?:upto|up to) {PAY}"),
            pattern(r"\bdaily (?:pay|payment|income|earnings?|salary) (?:of |is |up to )*{AMOUNT}|\bearn (?:up ?to )?{AMOUNT}(?: ?- ?{AMOUNT})?(?!,?\d| ?(?:to|plus|an hour|per hour|per annum|per year|a year|/ ?h\w*)\b)(?: per month| monthly| ?/ ?month)?"),
        ],
        only_with=SIMPLE_WORK,
    ),
    Rule(
        code="CLICK_WORK",
        severity="weak",
        title="The work is liking, rating or clicking",
        explanation="Companies rarely pay strangers for likes, ratings or test bookings. This kind of work is often the first step of a task scam.",
        scam_type="task_scam",
        patterns=[
            pattern(r"\b(?:like|liking|follow|following|subscribe|subscribing|watch|watching)\b (?:to |and |& |the |a |our |few |some |set |of |on |short |selected |assigned |daily |like |follow |comment |\d+ ){0,6}(?:[\w-]+ ){0,1}?(?:videos?|clips|posts?|pages?|channels?|reels)\b"),
            pattern(r"\b(?:rate|rating|review|reviewing)\b (?:a |our |few |some |selected |assigned |listed |\d+ ){0,3}(?:[\w-]+ ){0,1}?(?:hotels?|products?|listings?|restaurants?|stays?|apps?|items|properties)\b"),
            pattern(r"\b(?:hotel|product|app|restaurant|booking|merchant)[ -](?:rating|review|booking|optimi[sz]ation|task)s? (?:tasks?|work|role|jobs?|program\w*|assistants?|group|assignment)\b"),
            pattern(r"\b(?:follow|like|liked|subscribe)\b[^.!?\n]{0,60}?\bscreenshots?\b|\bclick (?:on )?['\"]?like\b"),
            pattern(r"\b(?:virtual|simulated|fake|grab(?:bing)?) orders?\b|\b(?:sales|store|product) rank(?:ing)?\b"),
            pattern(r"\b(?:car|vehicle|truck|bike)s?\b[^.!?\n]{0,30}?\b(?:stickers?|decals?|logo)\b"),
            pattern(r"\b(?:sample|test) (?:hotel )?(?:bookings|reservations)\b"),
            pattern(r"\b(?:stickers?|decals?|logo)\b[^.!?\n]{0,40}?\b(?:your|any) (?:car|vehicle|truck|bike)s?\b|\b(?:drive|driving) (?:around )?with (?:our|a|the)\b[^.!?\n]{0,30}?\b(?:sticker|logo)"),
        ],
        only_with=PAID_WORK,
    ),
    Rule(
        code="ID_BEFORE_COMPANY",
        severity="strong",
        title="It wants your ID but hides the company",
        explanation="A real employer tells you who they are before asking for ID. Copies sent to an unknown person can be used for loans or accounts in your name.",
        scam_type="identity_theft",
        patterns=[
            pattern(r"\b(?:cannot|can't|can not|won't|will not|unable to|not able to|not allowed to) {NAME_COMPANY}[^.!?\n]{0,15}?\b(?:until|unless|before|without) [^.!?\n]{0,40}?\b{ID}\b(?:[^.!?\n()]{1,30}?\b{ID}\b){0,4}"),
            pattern(r"\b{SEND_ID}\b[^!?\n]{0,80}?\b(?:before|then|after(?:wards| that| this)?|once|until|only then) [^.!?\n]{0,30}?{NAME_COMPANY}"),
            pattern(r"\b{SEND_ID}\b[^!?\n]{0,40}?[.;,] ?(?:we|i|hr)(?: will|'ll| can| shall)? (?:only )?{NAME_COMPANY}[^.!?\n]{0,15}?\b(?:after|later|once|next|then)\b"),
            pattern(r"{NAME_COMPANY}[^.!?\n]{0,20}?\b(?:only )?(?:after|once|when|until|as soon as) [^.!?\n]{0,30}?\b(?:sends?|shares?|submit|provide|upload|get|receive|have|sending|sharing)\b[^.!?\n]{0,40}?\b{ID}\b(?:[^.!?\n()]{1,30}?\b{ID}\b){0,4}"),
        ],
    ),
    Rule(
        code="EARLY_ID",
        severity="weak",
        title="It asks for ID or bank details over a message",
        explanation="Employers collect these after you join, through an official process. In the wrong hands they can be used for loans or accounts in your name.",
        scam_type="identity_theft",
        patterns=[
            pattern(r"\b(?:share|send|submit|provide|give) (?:us |me )?your bank account\b"),
            pattern(r"\b(?:share|send|submit|provide|upload|give|forward|reply with|confirm|e?-?mail|whatsapp|fill|fill in|type|attach|drop|post|let (?:me|us) have)\b[^.!?\n()]{0,70}?\b{ID}\b(?:[^.!?\n()]{1,30}?\b{ID}\b){0,4}"),
            # "mail hr@example.com with your PAN card": the address is explained by its own rule.
            pattern(r"(?:(?<=\.com )|(?<=\.in )|(?<=\.org )|(?<=\.net )|(?<=\.co ))(?:with )?(?:(?:your|an?|the|scanned) )+{ID}\b(?:[^.!?\n()]{1,30}?\b{ID}\b){0,4}"),
            # Many jobs need a driving licence, so only a request to send one counts.
            pattern(r"\b(?:we|hr|i|office|team|staff)(?: will| also| is| are)? (?:needs?|requires?|wants?|waiting for) (?:(?:your|an?|the) )?(?!driving ){ID}\b(?:[^.!?\n()]{1,30}?\b{ID}\b){0,4}"),
            pattern(r"\b(?:documents?|details|papers|proofs?) (?:are )?(?:required|needed)\b[^.!?\n]{0,25}?: ?[^.!?\n]{0,30}?\b{ID}\b(?:[^.!?\n()]{1,30}?\b{ID}\b){0,4}"),
            pattern(r"\b(?:your )?(?!driving ){ID}\b(?:[^.!?\n()]{1,20}?\b{ID}\b){0,4} (?:(?:is|are) (?:required|needed) (?:to|for|now|today|before)|(?:must|has to|have to|should|needs? to) be (?:sent|shared|uploaded|submitted))\b"),
        ],
    ),
    Rule(
        code="ODD_LINK",
        severity="weak",
        title="It uses an unusual link or app",
        explanation="Short links hide where they go, and long names with dashes often copy real companies. Type the company's web address yourself instead.",
        scam_type=None,
        patterns=[
            pattern(r"{LINK_START}(?:www\.)?(?:bit\.ly|tinyurl\.com|goo\.gl|cutt\.ly|rb\.gy|is\.gd|t\.ly|ow\.ly|shorturl\.at|forms\.gle|docs\.google\.com/forms){PATH}"),
            pattern(r"{LINK_START}(?:[a-z0-9-]{1,40}\.){0,4}[a-z0-9-]{1,60}\.(?:xyz|icu|buzz|biz|vip|cc){PATH}"),
            # Adverts often miss a space, as in "gauges.Work closely", so these endings need one more sign.
            pattern(r"{LINK_START}(?=[a-z0-9.-]{0,80}(?:[-\d]|{SITE_WORD}))(?:[a-z0-9-]{1,40}\.){0,4}[a-z0-9-]{1,60}\.(?:top|club|shop|site|online|click|live|link|store){PATH}"),
            pattern(r"{LINK_START}(?:[a-z0-9-]{1,40}\.){0,4}(?=[a-z0-9]{1,40}-)(?=[a-z0-9-]{0,60}{SITE_WORD})[a-z0-9-]{1,60}\.(?:(?:com?|org|net)\.)?(?:com|net|org|info|co|in|io|app|my|ng|ph|za|uk|au|nz|ke|gh|ae|pk|ca|us|sg){PATH}"),
            # A genuine contact is a person, phone or email. Being told to "contact" a bare link is not usual.
            pattern(r"\b(?:contact|add|consult\w*|message|reach)\b(?: (?:me|us|him|her|here|the|manager|hr|on|at|by|via|more|now|my|link)){0,4} ?:? ?(?:<url>|https?://[\w./?=&%-]{3,120})"),
            pattern(r"\b(?:download|install)\b[^.!?\n]{0,40}?\b(?:app\b[^.!?\n]{0,20}?\blink|[\w.-]+\.apk)\b"),
        ],
    ),
    Rule(
        code="SUDDEN_OFFER",
        severity="weak",
        title="It says you are selected without saying how",
        explanation="If you did not apply or speak to anyone, a sudden selection is a common opening for a scam. If you did apply, confirm it with the company directly.",
        scam_type=None,
        patterns=[
            # A named role, as in "selected for the role of Analyst", is ordinary hiring wording.
            pattern(r"\b(?:(?:you (?:are|have been|were)|you've been|u are|on being|been) (?:selected|chosen|hired|approved|accepted)|(?:chose|selected|chosen) you)\b[^.!?\n]{0,20}?\b(?:for|to|as) [^.!?\n]{0,20}?(?:{ANY_JOB}|join our company|(?:a|the|this) (?:job|offer|(?:well[ -]paying|great|good|high[ -]paying) (?:job|opportunity)|job offer))\b"),
            # Nobody is hired by their phone number.
            pattern(r"\byour (?:(?:mobile|phone|cell|whats ?app|contact) )?number (?:was|is|has been|got|have been) (?:randomly |luckily )?(?:picked|selected|chosen|shortlisted|approved)\b(?! (?:for|to attend) (?:the |an? |our |your )?(?:[\w-]+ )?(?:interview|role|post|test)\b)(?:[^.!?\n]{0,50}?\b(?:job|position|offer) (?:is|has been) (?:now )?(?:confirmed|approved|ready|yours|reserved)\b)?"),
            pattern(r"\byour (?:job|position) (?:is|has been) (?:now |already )?(?:confirmed|approved|reserved)\b(?![^.!?\n]{0,40}?\b(?:as|for the|role|interview)\b)(?=[^\n]{0,40}?\b(?:reply|send|type|text|say) (?:with )?['\"]?(?:yes|ok|okay|1|confirm|interested)\b)"),
            pattern(r"\b(?:application|applicati0n|cv|resume|review)\b[^.!?\n]{0,40}?\b(?:has|have|was|been|is) (?:been )?(?:approved|passed)\b|\bpassed your (?:job |resume |cv )*application\b"),
        ],
    ),
    Rule(
        code="VAGUE_JOB",
        severity="weak",
        title="It does not say what the work is",
        explanation="Real job messages name the company, the role and the duties. Offers that only mention a phone, free time or working from home are often scams.",
        scam_type=None,
        patterns=[
            pattern(r"\b(?:hiring|recruiting|recruitment|looking for|need|recruit)\b (?:for )?(?:a |an |our |some |new |many |more |\d+ |online |the )*(?:{ANY_JOB}[ -]?)?(?:online )?(?:team|staff|personnel|employees|jobs|homeworkers|people|members)\b(?=[^\n]{0,120}?\b(?:home|online|phone|salary|wages?|daily|easy|simple|earn))"),
            pattern(r"\b(?:urgent(?:ly)? )?need(?:s|ed)? (?:for|of) (?:\d+ )?(?:workers?|staff|people)\b"),
            pattern(r"\bwork(?:ing)? (?:from|at|on|on the) home\b[^.!?\n]{0,15}?\b(?:salary|wages?|income)\b(?:[^.!?\n]{0,10}?{PAY})?|\b(?:salary|wages?|income)\b[^.!?\n]{0,10}?{PAY}[^.!?\n]{0,15}?\bwork(?:ing)? (?:from|at) home\b"),
            pattern(r"\bwork (?:with|by|through|using|on|via) (?:a |your )?(?:mobile|cell|smart)? ?(?:phone|smartphone)\b|\bavailable on your (?:smartphone|mobile phone|phone)\b"),
            pattern(r"\b(?:only|just|all you|you) need (?:is )?(?:a |an |to use a |your |the )?(?:internet|mobile|cell|smart)? ?(?:and a )?(?:phone|cellphone|smartphone|mobile)\b"),
            pattern(r"\bno time limit\b|\bnot disturb you|\bnot affect your current (?:job|work)|\bwithout leaving your (?:job|work)|\b(?:in|use) your (?:spare|free) time\b"),
            pattern(r"\bwant to (?:make|earn) (?:some |extra |more )?money\b|\b(?:make|earn) money (?:at|from) home\b"),
            pattern(r"\b(?:have|offer(?:ing)?) (?:you )?(?:a |an )?(?:good |easy |simple |online )?(?:part[ -]?time|online) (?:job|work)\b"),
        ],
    ),
    Rule(
        code="LETTER_LINK",
        severity="weak",
        title="It asks you to open a link for a letter or details",
        explanation="Links to an offer or interview letter are often used to collect your details or install a harmful app. Ask for the letter from the company's own email address.",
        scam_type=None,
        patterns=[
            # The address itself is left to the link rules, so an odd link counts as a sign of its own.
            pattern(r"\b(?:open|click|tap|press|follow|visit|use)(?: on)? (?:this|the|that|below|our)(?: below| given| attached)? link\b[^.!?\n]{0,40}?\b(?:letter|contract)\b"),
            pattern(r"\b(?:download|open|view|get|collect)\b[^.!?\n]{0,30}?\b(?:letter|contract)\b[^.!?\n]{0,40}?(?:\bclick|\blink\b|<url>|\[link\]|(?=[\s:,-]*https?:))"),
            pattern(r"\b(?:for|more|further|kindly) (?:more |the |further )*(?:info\w*|details?)\b[^.!?\n]{0,50}?(?:\bclick[ -]?(?:here|<url>|on)|\bopen the link|\bclick the link)"),
            pattern(r"\bclick (?:here|the link|on the link|this link|to)\b[^.!?\n]{0,40}?\b(?:contact|consult\w*|more info|details|letter|share your details|get)\b"),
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
        if rule.only_with and not rule.only_with.search(text):
            continue
        spans: list[tuple[int, int]] = []
        found = sorted(match.span() for wanted in rule.patterns for match in wanted.finditer(text))
        for start, end in found:
            if is_denied(text, start, end) or rule.code in FEE_RULES and is_repaid_expense(text, start, end):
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

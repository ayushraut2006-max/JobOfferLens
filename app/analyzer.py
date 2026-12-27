"""Check one message: can we read it, what warning signs does it have, and what should the user do."""

import re

from app import model
from app.input_checks import check_input, is_about_something_else
from app.links import LINK_CODES, add_link_flags, find_links, link_list
from app.rules import RULES, find_flags
from app.schemas import AnalysisResult, MlResult, RedFlag, RiskBand
from app.text import plain

SCAM_TYPE_OF_RULE = {rule.code: rule.scam_type for rule in RULES}

# The message speaks for an employer, so contact details that do not fit one matter more.
SPEAKS_FOR_EMPLOYER = re.compile(
    r"\bhr\b|\bhuman resources?\b|\btalent acquisition\b|\brecruiters?\b|\b(?:recruitment|hiring|onboarding) (?:team|department|manager|desk|office|executive)\b"
)
# Weak signs that ordinary hiring almost never shows. Small businesses do use WhatsApp, free email,
# daily pay and short deadlines, so those together stay at "verify first".
SCAM_SIGNS = {"SUDDEN_OFFER", "CLICK_WORK", "ODD_LINK", "LETTER_LINK"} | LINK_CODES
EASY_PAY_FOR_A_VAGUE_JOB = {"EASY_PAY", "VAGUE_JOB"}
UNUSUAL_CONTACT = {"FREE_EMAIL", "CHAT_ONLY", "ODD_LINK"}

NOT_CHECKED = "We only read the text. We did not check the sender, the company or whether the job exists."
LINKS_NOT_OPENED = "We did not open any link."
RAISED_BY_MODEL = "No single phrase is a clear warning sign. Only our text model gave this warning, and it can be wrong."
NO_JOB_WORD = "This message does not mention a job, so we cannot tell how it fits a job offer."
# What we say when the message could not be checked.
OUT_OF_SCOPE: dict[RiskBand, tuple[str, str]] = {
    "UNSUPPORTED_LANGUAGE": (
        "We only check English messages, so this one was not checked for warning signs.",
        "Ask someone you trust who reads this language, and do not pay or share codes until you are sure.",
    ),
    "TOO_SHORT": (
        "There is too little text to look for warning signs.",
        "Paste the whole message, including any payment or contact details.",
    ),
    "NOT_JOB_RELATED": (
        "This does not look like a job message, so we did not look for warning signs. It could still be a scam.",
        "If it is about a job, paste the part that describes the work or the offer.",
    ),
}

# The most urgent advice comes first, and each rule leads to one piece of advice.
NEXT_STEPS = [
    ({"SECRET_CODE"}, "Do not share any OTP, PIN, CVV or password. If you already did, call your bank now."),
    ({"SCREEN_SHARING"}, "Do not install a screen-sharing app. If you already did, remove it and call your bank now."),
    ({"MOVE_MONEY"}, "Do not receive or pass on money, cheques or parcels for anyone. If you already did, call your bank now."),
    ({"PAY_FIRST", "PAY_TO_UNLOCK", "GOVERNMENT_JOB_FEE", "VISA_FEE"}, "Do not pay anything. If you already paid, call your bank now and keep the payment details."),
    ({"EARLY_ID", "ID_BEFORE_COMPANY"}, "Do not send ID or bank details until you have confirmed the employer yourself."),
    ({"ODD_LINK", "LETTER_LINK"} | LINK_CODES, "Do not open the link or install the app. Type the company's web address yourself."),
    ({"GOVERNMENT_JOB_FEE"}, "Look for this vacancy on the department's official website."),
    ({"VISA_FEE"}, "Ask the embassy or its official visa centre what the real process and fee are."),
    ({"FREE_EMAIL", "CHAT_ONLY", "NO_INTERVIEW", "URGENCY", "SUDDEN_OFFER", "VAGUE_JOB"}, "Find the company's phone number or careers page yourself, and ask if this job is real."),
    ({"EASY_PAY", "CLICK_WORK"}, "Stop if you are ever asked to add money, even if small payments arrived first."),
]
FIND_THE_JOB = "Look for this job on the company's own website before you reply."
KEEP_THE_MESSAGE = "Keep a screenshot of the message in case you need to report it."
IF_IT_CAME_WITH_A_JOB = "Treat this as high risk if it came with a job offer."
IF_THINGS_CHANGE = "Check again if they later ask for money, codes, ID or a quick decision."


# The model only adds a warning when the rules find nothing. The limit sits just above the highest score of the
# ordinary messages in tests/ that the rules leave alone, because a false alarm about a real job also does harm.
MODEL_LIMIT = 0.95


def several_weak_signs_add_up(codes: set[str]) -> bool:
    return len(codes) >= 2 and bool(codes & SCAM_SIGNS or EASY_PAY_FOR_A_VAGUE_JOB <= codes)


def scam_types(message: str, flags: list[RedFlag]) -> list[str]:
    codes = {flag.code for flag in flags}
    types = [SCAM_TYPE_OF_RULE[code] for code in SCAM_TYPE_OF_RULE if code in codes and SCAM_TYPE_OF_RULE[code]]
    if codes & LINK_CODES or codes & UNUSUAL_CONTACT and SPEAKS_FOR_EMPLOYER.search(plain(message)):
        types.append("recruiter_impersonation")
    return list(dict.fromkeys(types))


def analyze(message: str) -> AnalysisResult:
    """Check one message. Nothing is stored, and nothing is sent anywhere."""
    skipped = check_input(message)
    links, flags = [], []
    if skipped in (None, "NOT_JOB_RELATED"):
        links = find_links(message)
        flags = add_link_flags(message, links, find_flags(message))
    codes = {flag.code for flag in flags}
    has_strong_sign = any(flag.severity == "strong" for flag in flags)
    # Scams often come in pieces, and "Pay Rs 500, we will refund it later" may be the only part someone pastes.
    no_job_word = skipped == "NOT_JOB_RELATED" and has_strong_sign and not is_about_something_else(message)
    if skipped and not no_job_word:
        uncertainty, next_step = OUT_OF_SCOPE[skipped]
        return AnalysisResult(risk_band=skipped, uncertainty=[uncertainty], next_steps=[next_step])

    if no_job_word:
        band = "SUSPICIOUS_VERIFY"
    elif has_strong_sign or several_weak_signs_add_up(codes):
        band = "HIGH_RISK"
    else:
        band = "SUSPICIOUS_VERIFY" if flags else "NO_CLEAR_SCAM_SIGNALS"

    score = model.score(message)
    raised = band == "NO_CLEAR_SCAM_SIGNALS" and score is not None and score >= MODEL_LIMIT
    if raised:
        band = "SUSPICIOUS_VERIFY"

    uncertainty = [NOT_CHECKED]
    if raised:
        uncertainty.append(RAISED_BY_MODEL)
    if no_job_word:
        uncertainty.append(NO_JOB_WORD)
    if links or codes & {"ODD_LINK", "LETTER_LINK"}:
        uncertainty.append(LINKS_NOT_OPENED)
    if band == "HIGH_RISK" and not has_strong_sign:
        uncertainty.append("No single sign here is strong. The risk is high because several appear together.")
    if band != "HIGH_RISK" and not no_job_word:
        uncertainty.append("Some scams begin with an ordinary message and ask for money later.")

    next_steps = [advice for wanted, advice in NEXT_STEPS if codes & wanted] or [FIND_THE_JOB]
    if no_job_word:
        next_steps.append(IF_IT_CAME_WITH_A_JOB)
    next_steps.append(KEEP_THE_MESSAGE if has_strong_sign or band == "HIGH_RISK" else IF_THINGS_CHANGE)
    return AnalysisResult(
        risk_band=band,
        scam_types=scam_types(message, flags),
        red_flags=flags,
        links=link_list(links),
        uncertainty=uncertainty,
        next_steps=next_steps,
        ml=MlResult(used=score is not None, score=None if score is None else round(score, 2), raised_band=raised),
    )

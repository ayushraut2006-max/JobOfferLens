"""Local demo of the result card, for use before the rules engine is connected.

It only recognises phrases from our own sample messages. It is not a scam check and is never deployed.
Run it with: python -m uvicorn tests.demo_app:app --reload
"""

from app import analyzer
from app.main import app
from app.schemas import AnalysisResult, RedFlag

PHRASES = [
    ("refundable kit deposit of Rs 1,500", "strong", "It asks for money before you start",
     "Genuine employers do not require candidates to pay to get or start a job."),
    ("Recharge your wallet", "strong", "It asks you to add money first",
     "Task scams ask for a recharge before you can withdraw your earnings."),
    ("share the OTP", "strong", "It asks for a secret code",
     "No employer needs your OTP. It can give someone access to your account."),
    ("WhatsApp", "weak", "Chat app only, no official channel",
     "No official careers page or company email is shown."),
    ("No interview", "weak", "A job with no interview",
     "Most genuine employers speak to you before making an offer."),
]


def demo_analyze(message: str) -> AnalysisResult:
    flags = []
    for number, (phrase, severity, title, explanation) in enumerate(PHRASES, start=1):
        start = message.find(phrase)
        if start >= 0:
            flags.append(RedFlag(
                code=f"DEMO_{number}", severity=severity, title=title, evidence=phrase,
                start=start, end=start + len(phrase), explanation=explanation,
            ))
    if any(flag.severity == "strong" for flag in flags):
        band = "HIGH_RISK"
    else:
        band = "SUSPICIOUS_VERIFY" if flags else "NO_CLEAR_SCAM_SIGNALS"
    return AnalysisResult(
        risk_band=band,
        red_flags=flags,
        uncertainty=["Demo result: the real rules are not connected yet.",
                     "We could not check the sender, the company or whether the job exists."],
        next_steps=["Do not pay any joining, kit or deposit fee.",
                    "Never share OTPs, PINs or bank logins.",
                    "Find the company's website yourself and look for this job there."],
    )


analyzer.analyze = demo_analyze

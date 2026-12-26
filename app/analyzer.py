"""The one place where the rules connect to the API."""

from app.schemas import AnalysisResult


class ChecksNotReadyError(Exception):
    """The rules engine has not been connected yet."""


def analyze(message: str) -> AnalysisResult:
    """Check one message. Replace this body with a call to the rules engine.

    Until then it refuses to answer, because main is deployed to the public site
    and an invented result could mislead someone.
    """
    raise ChecksNotReadyError

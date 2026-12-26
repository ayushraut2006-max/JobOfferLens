"""The fixed format of an analysis. The rules fill it in and the page reads it."""

from typing import Literal

from pydantic import BaseModel, ConfigDict

RiskBand = Literal[
    "HIGH_RISK",
    "SUSPICIOUS_VERIFY",
    "NO_CLEAR_SCAM_SIGNALS",
    "NOT_JOB_RELATED",
    "UNSUPPORTED_LANGUAGE",
    "TOO_SHORT",
]


class PrivateModel(BaseModel):
    """Keeps message text out of validation errors, so it cannot reach the logs."""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


class RedFlag(PrivateModel):
    code: str
    severity: Literal["strong", "weak"]
    title: str
    evidence: str
    # Python string positions, end exclusive: message[start:end] == evidence.
    start: int
    end: int
    explanation: str


class Link(PrivateModel):
    text: str
    site: str


class MlResult(PrivateModel):
    used: bool = False
    score: float | None = None
    raised_band: bool = False


class AnalysisResult(PrivateModel):
    risk_band: RiskBand
    scam_types: list[str] = []
    red_flags: list[RedFlag] = []
    links: list[Link] = []
    uncertainty: list[str] = []
    next_steps: list[str] = []
    ml: MlResult = MlResult()

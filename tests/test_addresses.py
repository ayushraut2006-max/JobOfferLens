"""Runs the page's own JavaScript, so it needs Node. Without Node these tests are skipped."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "app" / "static" / "addresses.js"
NODE = shutil.which("node")

COPIED = {
    "https://amazon-jobs-india.xyz/pay": "amazon-jobs-india[.]xyz/pay",
    "HTTP://amazon.com.job-apply.xyz/a.html": "amazon[.]com[.]job-apply[.]xyz/a[.]html",
    "bit.ly/3xYz": "bit[.]ly/3xYz",
    "http://10.20.30.40/offer": "10[.]20[.]30[.]40/offer",
    "amaz0n-careers.com (real website: amaz0n-careers.com)": "amaz0n-careers[.]com (real website: amaz0n-careers[.]com)",
    "letter: https://offer.example": "letter: offer[.]example",
    "Pay Rs.500 today. Salary 4.5 lakh.": "Pay Rs.500 today. Salary 4.5 lakh.",
}


@pytest.mark.skipif(NODE is None, reason="Node is not installed")
def test_addresses_in_copied_text_cannot_be_tapped():
    code = SCRIPT.read_text(encoding="utf-8") + f"\nconsole.log(JSON.stringify({json.dumps(list(COPIED))}.map(makeUntappable)));"
    done = subprocess.run(
        [NODE, "--input-type=module", "-"], input=code, capture_output=True, encoding="utf-8", timeout=30, check=True
    )
    assert json.loads(done.stdout) == list(COPIED.values())

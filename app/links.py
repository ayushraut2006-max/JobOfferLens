"""Find links in a message and read the real website from the address. Nothing is ever opened."""

import re
from dataclasses import dataclass

from app.context import is_denied
from app.schemas import Link, RedFlag
from app.text import plain

LINK = re.compile(
    # Not the end of an email address, and not the middle of a longer word.
    r"(?<![\w@.+-])(?P<scheme>https?://)?"
    # Browsers ignore everything before the @ in "https://google.com@other-site.com".
    r"(?P<before_at>(?(scheme)[^\s/@?#]{1,100}@|(?!)))?"
    r"(?P<host>(?:[^\W_](?:[\w-]{0,61}[^\W_])?\.){1,8}(?:xn--[a-z0-9-]{2,40}|[^\W\d_]{2,24})|(?:\d{1,3}\.){3}\d{1,3})"
    # What follows must not be an email address: "asha.rao@example.com".
    r"(?![\w@-]|\.\w)(?P<port>:\d{1,5})?(?P<path>[/?#][^\s<>\"']{0,2000})?",
    re.IGNORECASE,
)
# Without https:// or www, an address is only believed if its ending is a common one.
ENDINGS = frozenset("com org net edu gov jobs careers biz xyz icu buzz vip dev ai io".split())
# These endings are also words or are often typed after a missing space, as in "apply now.In Pune".
UNSURE_ENDINGS = frozenset(
    "in co me ly gl gle gd gy info app work works online site shop store live link click top club me us uk ae au ca sg my ng ph za pk nz ke gh cc tech website space world today".split()
)
SHORT_LINK_ENDINGS = frozenset("me ly gl gle gd gy".split())
POINTS_TO_SITE = re.compile(r"\b(?:visit|website|site|link|portal|url|web|open|apply (?:at|on)|register (?:at|on)|log ?in (?:at|on|to))\W{0,3}(?:is )?$")
# Names that look like addresses in job adverts.
NOT_SITES = frozenset({"asp.net", "vb.net", "ado.net", "js.net", "socket.io", "draw.io"})

# "company.co.in" is one name, and so is "someone.github.io": anyone can make a page there.
SECOND_LEVEL = frozenset("co com org net gov ac edu nic res gen firm ind".split())
SHARED_HOSTS = frozenset(
    "github.io blogspot.com wixsite.com weebly.com wordpress.com netlify.app vercel.app web.app herokuapp.com pages.dev onrender.com godaddysites.com".split()
)

# Well-known names that job scams borrow. The short ones count only as a whole word.
LONG_NAMES = ("accenture", "amazon", "capgemini", "cognizant", "deloitte", "facebook", "flipkart", "google", "infosys",
              "instagram", "linkedin", "microsoft", "naukri", "netflix", "paypal", "paytm", "telegram", "tiktok",
              "whatsapp", "wipro", "youtube")
SHORT_NAMES = ("hdfc", "ibm", "icici", "indeed", "sbi", "tcs")
NAMES = LONG_NAMES + SHORT_NAMES
# Words that turn a well-known name into a new, unrelated address: "amazonjobs-india.com".
ADDED_WORD = r"(?:jobs?|careers?|hr|hiring|works?|recruit\w*|offers?|onboard\w*|pay|online|india|tasks?|shop|daily|earn\w*|login|verify|support|team|apply|portal|part|home|official)"
# Real sites that would otherwise look borrowed.
REAL_SITES = frozenset(
    "amazon-adsystem.com amazon.science amazonpay.in facebookcareers.com flipkartcareers.com googleapis.com indeed-flex.com linkedin.cn microsoftonline.com paytmpay.com youtube-nocookie.com".split()
)
NAME_OWNERS_USE = frozenset("com org net jobs careers edu gov dev".split())
OFTEN_ABUSED = frozenset("cc tk ml ga cf gq".split())

SWAPS = str.maketrans("013457$", "oleasts")

TITLES = {
    "HIDDEN_SITE": ("A link hides its real website",
                    "The start of this address is there to mislead, or it does not name a normal website. Type the company's address yourself instead."),
    "SWAPPED_LETTERS": ("A link misspells a well-known name",
                        "Letters are swapped for ones that look alike. Type the company's address yourself instead."),
    "BORROWED_NAME": ("A link uses a well-known name on another website",
                      "Anyone can put a famous name in an address. Look for the job on the company's own website instead."),
}
LINK_CODES = frozenset(TITLES)
# One link is one warning sign, so ours replaces the general one about the same words.
GENERAL_LINK_CODES = frozenset({"ODD_LINK", "LETTER_LINK"})
MAX_FLAGS = 5


@dataclass(frozen=True)
class FoundLink:
    text: str
    start: int
    end: int
    host: str
    hides_site: bool

    @property
    def site(self) -> str:
        return real_site(self.host)


def real_site(host: str) -> str:
    """Return the part of the address that someone had to register: "job-apply.xyz" for "amazon.com.job-apply.xyz"."""
    labels = host.split(".")
    if labels[-1].isdigit():
        return host
    keep = 3 if len(labels[-1]) == 2 and len(labels) > 2 and labels[-2] in SECOND_LEVEL else 2
    if ".".join(labels[-2:]) in SHARED_HOSTS:
        keep = 3
    return ".".join(labels[-keep:])


def is_address(match: re.Match, text: str) -> bool:
    """Tell an address from a missing space, as in "good pay.Work from home"."""
    host = match["host"].lower()
    labels = host.split(".")
    if labels[-1].isdigit():
        # "1.2.3.4" alone could be a version number.
        return bool(match["scheme"]) and all(int(label) < 256 for label in labels)
    if match["scheme"] or labels[0] == "www":
        return True
    # Short links such as "t.me/name", but not degrees such as "B.Com/M.Com".
    if labels[-1] in SHORT_LINK_ENDINGS and (match["path"] or "").startswith("/"):
        return True
    if host in NOT_SITES or all(len(label) == 1 for label in labels[:-1]):
        return False
    # A new sentence starts with a capital: "Apply now.In Pune".
    ending = match["host"].rsplit(".", 1)[1]
    if ending[0].isupper() and not match["host"].isupper():
        return False
    if labels[-1] in ENDINGS:
        return True
    if labels[-1] not in UNSURE_ENDINGS:
        return False
    return bool(
        (match["path"] or "").startswith("/")
        or re.search(r"[-\d]", host)
        or labels[-2] in SECOND_LEVEL
        or any(name in host for name in LONG_NAMES)
        or POINTS_TO_SITE.search(text[max(0, match.start() - 25) : match.start()])
    )


def find_links(message: str) -> list[FoundLink]:
    text = plain(message)
    links = []
    for match in LINK.finditer(message):
        if not is_address(match, text):
            continue
        address = match[0].rstrip(".,;:!?)]}*'\u2019\u201d")
        links.append(
            FoundLink(
                text=address,
                start=match.start(),
                end=match.start() + len(address),
                host=match["host"].lower(),
                hides_site=bool(match["before_at"]) or match["host"][-1].isdigit(),
            )
        )
    return links


def uses_name(label: str, name: str) -> bool:
    if name in label.split("-"):
        return True
    return name in LONG_NAMES and bool(
        re.search(rf"(?:^|-){name}-?{ADDED_WORD}(?:-|$|\d|{ADDED_WORD})|(?:^|-){ADDED_WORD}{name}(?:-|$)", label)
    )


def fix_i_and_l(label: str, name: str) -> str:
    """Write the name properly where i and l are swapped: "lnfosys-jobs" becomes "infosys-jobs"."""
    start = label.replace("i", "l").find(name.replace("i", "l"))
    return label if start < 0 else label[:start] + name + label[start + len(name) :]


def lookalike_code(link: FoundLink) -> str | None:
    """Return what is misleading about an address, judging only how it is written."""
    if link.hides_site or "xn--" in link.host or not link.host.isascii():
        return "HIDDEN_SITE"
    if link.site in REAL_SITES:
        return None
    name_label, _, ending = link.site.partition(".")

    swapped = name_label.translate(SWAPS)
    for spelling in {swapped, name_label.replace("1", "i"), swapped.replace("rn", "m"), swapped.replace("vv", "w")}:
        if spelling != name_label and any(uses_name(spelling, name) and name not in name_label for name in NAMES):
            return "SWAPPED_LETTERS"
        # Only for long names: "lbm" may well be another company, not a copy of "ibm".
        if any(name not in name_label and uses_name(fix_i_and_l(spelling, name), name) for name in LONG_NAMES):
            return "SWAPPED_LETTERS"

    # The name alone, on an ending that companies use, is most likely their own site.
    last = ending.rsplit(".", 1)[-1]
    is_own_site = name_label in NAMES and (last in NAME_OWNERS_USE or len(last) == 2 and last not in OFTEN_ABUSED)
    if is_own_site:
        return None
    if any(uses_name(name_label, name) for name in NAMES):
        return "BORROWED_NAME"
    # "amazon.com.job-apply.xyz". Hiring systems use "amazon.their-site.com", so a name alone is fine here.
    in_front = link.host.removesuffix(link.site)
    if re.search(rf"(?:^|\.)(?:{'|'.join(NAMES)})\.(?:com|in|co|org|net|jobs)\.", in_front):
        return "BORROWED_NAME"
    return None


def link_list(links: list[FoundLink]) -> list[Link]:
    """List each website once, with the first address that leads to it."""
    first = {}
    for link in links:
        first.setdefault(link.site, Link(text=link.text, site=link.site))
    return list(first.values())


def add_link_flags(message: str, links: list[FoundLink], flags: list[RedFlag]) -> list[RedFlag]:
    """Add a warning for each misleading address, in place of a general one about the same link."""
    text = plain(message)
    ours = []
    for link in links:
        code = lookalike_code(link)
        if code is None or is_denied(text, link.start, link.end) or len(ours) == MAX_FLAGS:
            continue
        title, explanation = TITLES[code]
        ours.append(
            RedFlag(code=code, severity="weak", title=title, evidence=link.text, start=link.start, end=link.end, explanation=explanation)
        )
    kept = [
        flag for flag in flags
        if flag.code not in GENERAL_LINK_CODES or not any(flag.start < link.end and link.start < flag.end for link in ours)
    ]
    return sorted(kept + ours, key=lambda flag: flag.start)

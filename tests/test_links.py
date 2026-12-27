import pytest

from app.analyzer import analyze
from app.links import find_links, link_list, lookalike_code


def codes(message):
    return {flag.code for flag in analyze(message).red_flags}


@pytest.mark.parametrize(
    "address, site",
    [
        ("https://careers.example.com/jobs?id=4", "example.com"),
        ("www.example.co.in/apply", "example.co.in"),
        ("http://amazon.com.job-apply.xyz/login", "job-apply.xyz"),
        ("https://google.com@job-apply.xyz/form", "job-apply.xyz"),
        ("https://someone.github.io/offer", "someone.github.io"),
        ("http://192.168.4.20/offer", "192.168.4.20"),
        ("HTTPS://Example.COM", "example.com"),
        ("t.me/hrjobs", "t.me"),
        ("bit.ly/3xYz", "bit.ly"),
    ],
)
def test_the_real_website_is_read_from_the_address(address, site):
    message = f"\U0001f600 Apply for the job at {address}."
    [link] = find_links(message)
    assert (link.text, link.site) == (address, site)
    assert message[link.start : link.end] == address


@pytest.mark.parametrize(
    "text",
    [
        "Send your CV to asha.rao@example.com or hr.team@gmail.com for the job",
        "Write to jobs@amazon.com about the role",
        "Good pay.Work from home.Apply now.In Pune",
        "Graduates with B.Com/M.Com can apply.me and my team will call",
        "The job needs JS.NET, ASP.NET, Node.js and a B.Com or M.Com degree",
        "Interview at 10.30 a.m. on 12.01.2027, salary 4.5 lakh, version 1.2.3.4",
        "Attach resume.pdf to your application",
        "The role is open.Contact the manager, e.g. by phone",
    ],
)
def test_emails_and_ordinary_text_are_not_links(text):
    assert find_links(text) == []


@pytest.mark.parametrize(
    "address, code",
    [
        ("amazon-jobs-india.com", "BORROWED_NAME"),
        ("https://amazonjobs.in/apply", "BORROWED_NAME"),
        ("https://amazon.xyz", "BORROWED_NAME"),
        ("http://infosys.com.offer-desk.net/letter", "BORROWED_NAME"),
        ("tcs-hiring.com", "BORROWED_NAME"),
        ("amaz0n-careers.com", "SWAPPED_LETTERS"),
        ("https://paypa1.com", "SWAPPED_LETTERS"),
        ("https://rnicrosoft.com/jobs", "SWAPPED_LETTERS"),
        ("lnfosys.com", "SWAPPED_LETTERS"),
        ("fiipkart.com", "SWAPPED_LETTERS"),
        ("https://Iinkedin-jobs.com/apply", "SWAPPED_LETTERS"),
        ("https://microsoft.com@offer-desk.net", "HIDDEN_SITE"),
        ("http://10.20.30.40/offer", "HIDDEN_SITE"),
        ("https://xn--mazon-3ve.com/jobs", "HIDDEN_SITE"),
        ("https://\u0430mazon.com/jobs", "HIDDEN_SITE"),
    ],
)
def test_misleading_addresses_are_flagged(address, code):
    message = f"We are hiring for an office job. Apply at {address} today."
    [flag] = [flag for flag in analyze(message).red_flags if flag.code == code]
    assert message[flag.start : flag.end] == flag.evidence == address


@pytest.mark.parametrize(
    "address",
    [
        "https://www.amazon.jobs/en/jobs/123", "https://www.amazon.in/careers", "https://careers.google.com/jobs",
        "https://www.google.co.in", "https://www.flipkartcareers.com", "https://www.linkedin.com/jobs/view/42",
        "https://amazon.myworkdayjobs.com/roles", "https://in.indeed.com/viewjob", "https://www.naukri.com/job-1",
        "https://www.tcs.com/careers", "https://ibm.com/careers", "https://www.infosys.com/careers",
        "https://forms.office.com/r/abc", "https://indeed-flex.com/jobs", "https://t.me/hrjobs", "https://amazonia-travel.com/jobs", "https://3dprinthub.com/careers",
        "https://www.careers4u.org",
        "https://login.microsoftonline.com/common", "https://www.facebookcareers.com/jobs", "https://www.amazon.science/careers",
        "https://s.amazon-adsystem.com/x", "https://www.youtube-nocookie.com/embed/1", "https://www.lbm.com", "https://hillpro.in", "https://web.whatsapp.com", "https://www.hdfcbank.com/careers",
    ],
)
def test_ordinary_addresses_are_not_flagged(address):
    [link] = find_links(f"Apply for the job at {address}")
    assert lookalike_code(link) is None


def test_one_link_is_one_warning_sign():
    result = analyze("We are hiring an office assistant. Apply at http://amazon-job-offer.xyz today.")
    assert [flag.code for flag in result.red_flags] == ["BORROWED_NAME"]
    assert result.risk_band == "SUSPICIOUS_VERIFY"
    assert "recruiter_impersonation" in result.scam_types


def test_links_are_listed_and_we_say_they_were_not_opened():
    result = analyze("Our office is hiring a clerk. Apply for the job at https://careers.example.com/clerk by Friday.")
    assert [link.model_dump() for link in result.links] == [
        {"text": "https://careers.example.com/clerk", "site": "example.com"}
    ]
    assert result.risk_band == "NO_CLEAR_SCAM_SIGNALS"
    assert "We did not open any link." in result.uncertainty


def test_a_warning_about_a_fake_site_is_not_flagged():
    message = "Our job adverts are only on our website. Beware of fake agents asking for money at amaz0n-careers.com."
    assert not codes(message) & {"SWAPPED_LETTERS"}


def test_each_website_is_listed_once():
    assert len(link_list(find_links("https://a.example.com/1 https://b.example.com/2 https://other.org"))) == 2


@pytest.mark.parametrize("text", ["a." * 5000, "https://" * 1200, "a-" * 5000, "www." * 2500, "http://" + "a@" * 4900])
def test_long_odd_text_stays_fast(text):
    import time

    started = time.perf_counter()
    find_links(text)
    assert time.perf_counter() - started < 1

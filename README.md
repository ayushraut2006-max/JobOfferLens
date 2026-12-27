# JobOfferLens

**Paste a job message and see which words suggest a recruitment scam, why they matter and what to do next.**

Live site: **https://jobofferlens.vercel.app**

- **Problem:** HLT-SEC-41, Recruitment scam risk screening (AI/ML & Cybersecurity)
- **Event:** HyperLearningTech Winter Hackathon '26
- **Team:** AllStars

![The start page, with a box for the job message and five samples to try](docs/screenshots/laptop-1-start.png)

## The problem

Fake recruiters ask job seekers for money, OTPs or ID documents. Their messages can look like real ones, and people often
have to decide quickly, on a phone, without anyone to ask. A tool that only says "scam" or "not a scam" does not help much:
it does not explain why, and it can be wrong.

## Our solution

JobOfferLens reads the message and shows its evidence. It marks the exact words that raised concern, explains each one, says
what it could not check and suggests safe next steps. It never says that a message is safe, and it never accuses a person or
a company.

## Features

- **Clear result:** High risk, Verify first, or No clear scam signals. It also says when a message is too short, not in English
  or not about a job.
- **Marked words:** each warning sign is linked to the words that caused it.
- **Links:** shows the real website behind an address, and warns about misleading ones. It never opens a link.
- **Help:** what to do if you already paid (call 1930, tell your bank, report it online), a checklist and polite replies to copy.
- **Share:** copy a summary, or save the result as a PDF.
- **Practice page:** tap the risky words in sample messages and learn why they matter.
- **Evidence page:** our data, scores, mistakes and limits.
- **Works on phones and laptops.**

| Result on a laptop | Result on a phone |
|---|---|
| <img src="docs/screenshots/laptop-2-high-risk.png" width="620" alt="A High risk result: two phrases are marked, each with a line to its reason"> | <img src="docs/screenshots/phone-2-high-risk.png" width="200" alt="The same result on a phone, showing one warning sign at a time"> |

## How a check works

1. **Can we read it?** The message must be in English, long enough and about a job.
2. **Rules look for warning signs,** such as a fee or a request for an OTP. They skip phrases like "no registration fee".
3. **The signs decide the result.** One strong sign gives High risk, and so do some pairs of weaker signs. Other weaker signs
   give Verify first.
4. **A small text model gives a second look.** If the rules find nothing, it can add a "Verify first" warning. It can never
   lower a warning or give High risk.

## Results

We froze the rules and the model, then ran the final test once. It has 151 messages that their datasets mark as real: 120 scams
and 31 genuine ones. We never used them to write rules or train the model.

| | Scams it warned about | Genuine messages it wrongly warned about |
|---|---|---|
| **The tool: rules and text model** | **54 of 120 (45%)** | **0 of 31** |
| Rules only | 41 of 120 | 0 of 31 |
| Text model only | 36 of 120 | 0 of 31 |

- 18 of the 54 scams got High risk. The other 36 got Verify first.
- Recall is 45%, precision is 100% and F1 is 62%.
- **It misses more than half of these scams.** Many of them were fake interview invitations that read like real ones.
- 31 genuine messages is a small number. The true share of false warnings could be as high as about 11%.

A second, easier test has 25 messages from a dataset that does not say if they are real. The tool warned about 17 of 17 scams
and 0 of 8 genuine messages. Some training messages came from the same dataset, so the first test is the one to trust.

![The scores on the Evidence page](docs/screenshots/laptop-6-scores.png)

## Messages it gets wrong

| Message | Should be | Our tool said | Why |
|---|---|---|---|
| "You are invited for a job interview/assessment on Sat 20/09/14,10am at [ADDRESS]." | Scam | No clear scam signals | A real invitation looks the same. The company has to be checked. |
| "Hi, I'm from. We are hiring social media boosters. Salary paid in USDT/Crypto." | Scam | No clear scam signals | We have no rule for a salary paid in cryptocurrency. |
| "There is no registration fee for this job. Please bring your resume to the interview." | Ordinary | Verify first | A false warning from the text model. We wrote this message ourselves, so it is not in the scores. |

The [Evidence page](https://jobofferlens.vercel.app/evidence) shows more missed scams.

## Known limitations

- "No clear scam signals" does not mean that a job is real.
- It reads only the text. It does not check the sender, the company, pictures or what is behind a link.
- It knows only 27 well-known names, so a fake address that copies another company can go unnoticed.
- We found no real short messages from genuine recruiters to learn from.
- It checks only English messages.

## Run it on your computer

You need Python 3.13 and Git.

**Windows (PowerShell)**

```powershell
git clone https://github.com/ayushraut2006-max/JobOfferLens.git
cd JobOfferLens
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app
```

**macOS or Linux**

```bash
git clone https://github.com/ayushraut2006-max/JobOfferLens.git
cd JobOfferLens
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m uvicorn app.main:app
```

Then open http://127.0.0.1:8000. To run the tests, use the same Python with `-m pytest`.

You do not need the datasets or an API key. To rebuild the data, see [`ml/data/README.md`](ml/data/README.md).

## API

`POST /api/analyze` takes one message of up to 10,000 characters:

```json
{"message": "Pay Rs 500 registration fee to join this job today"}
```

The reply has these parts:

| Part | What it holds |
|---|---|
| `risk_band` | The result, such as `HIGH_RISK` |
| `scam_types` | Possible types, such as `upfront_fee` |
| `red_flags` | Each warning sign: `code`, `severity`, `title`, `evidence`, `start`, `end` and `explanation` |
| `links` | Each address and the website it really leads to |
| `uncertainty` | What we could not check |
| `next_steps` | What to do next |
| `ml` | Whether the text model was used, its score and whether it raised the result |

`GET /api/health` shows whether the service is running.

## Tech stack

| Part | Tool |
|---|---|
| Web service | Python 3.13, FastAPI, Uvicorn, Pydantic |
| Pages | HTML, CSS and JavaScript, with no framework or build step |
| Rules | Our own Python code |
| Text model | TF-IDF and logistic regression, trained with scikit-learn. The site needs only the saved numbers. |
| Tests | pytest |
| Hosting | Vercel |
| Font | Anek Latin (SIL Open Font License) |

**Where things are:** `app/` has the web service, rules and pages. `ml/` has the data preparation, training and final test.
`tests/` has the tests.

## Privacy and security

- Messages are not stored, logged or sent to another service.
- There are no accounts, no database and no tracking.
- The pages load only our own files, and other sites cannot show them inside their own.

## Data and licences

We used 6,586 English job messages from five public datasets. The messages are not in this repository, because some contain
email addresses and phone numbers.

| Dataset | Creator | Licence |
|---|---|---|
| [JobKavach](https://www.kaggle.com/datasets/jsrujanvishwakarma/jobkavach-india-job-scams) | J Srujan Vishwakarma | CC BY 4.0 |
| [NaukriShield Job Offers](https://www.kaggle.com/datasets/adhipatyasaxena/naukrishield-job-offers) | Adhipatya Saxena | CC BY-SA 4.0 |
| [Indian Social Media Fraud & Scam Detection](https://www.kaggle.com/datasets/nikhilchauhan02/indian-social-media-fraud-and-scam-detection-dataset) | Nikhil Chauhan | CC BY 4.0 |
| [Scam Shield](https://huggingface.co/datasets/rasheq/scam-shield-sms) | Mohamed Rasheq and the original authors | CC BY 4.0 |
| [AfriScam](https://huggingface.co/datasets/Afrieval/AfriScam) | Tosin Amuda, Chanice Wanjiku Irungu | CC BY 4.0 |

Many of the training messages are synthetic or written as examples. [`ml/data/README.md`](ml/data/README.md) has the original
authors, the counts, what we changed and what we removed.

## How we used AI

| Tool | What we used it for |
|---|---|
| Consensus | Research |
| Google Stitch | Design |
| Claude Code | Coding, including the tests and the text on the pages and in this README |
| Gemini | Small tasks |

We decided what to build, reviewed the changes and tested the site. Some training and test messages were also written with AI
help, and none of those are in the final scores.

The website itself does not use an outside AI service. Every check runs on our own rules and our own small model.

## Team AllStars

- **Ayush Raut:** data, rules, text model and final test
- **Ayush Gawande:** web service, pages and Evidence page

# JobOfferLens: project brief

We are building a web tool for HLT-SEC-41, Recruitment scam risk screening, from scratch in a
24-hour hackathon. A user pastes an English job message and gets a risk band, the exact words that
raised concern, possible scam types, what could not be verified, and next steps. Bands: HIGH_RISK,
SUSPICIOUS_VERIFY, NO_CLEAR_SCAM_SIGNALS, NOT_JOB_RELATED, UNSUPPORTED_LANGUAGE, TOO_SHORT.
Never call a message safe or legitimate, and never accuse a real person or company. English only.
No external calls while analysing and no stored messages. Use FastAPI with plain HTML/CSS/JS unless
you have a strong reason not to. We will host on Vercel. Two of us are working on this, so commit in
small, meaningful steps and stop after each step.

The product is called JobOfferLens. The repo, .venv and requirements files already exist. Never copy
or read code from the practice folder. Never tune rules or the model on evaluation rows. ML is
optional and may only raise a warning, never lower one.

The API returns: risk_band, scam_types, red_flags (code, severity, title, exact evidence, start, end,
explanation), links (text, site), uncertainty, next_steps and ml (used, score, raised_band). links
stays an empty list until we build link display. Keep this format fixed, because two of us build
against it.

- severity is "strong" or "weak". raised_band is true or false.
- start and end say where the evidence sits in the original message, so the page marks the right words
  when the same phrase appears twice.
- Count start and end as Python string positions, with end exclusive: message[start:end] is exactly the
  evidence. The page converts them for JavaScript.

- scam_types uses only these codes: upfront_fee, task_scam, identity_theft, money_mule, government_job,
  overseas_job, recruiter_impersonation. The page shows them as "possible" types.
- One strong signal gives HIGH_RISK. Two different weak signals also do, if one is a sudden selection,
  paid clicks, an odd link or a letter link, or if easy pay comes with a vague job. Other weak signals
  give SUSPICIOUS_VERIFY.
- A strong signal in a message with no job word gives SUSPICIOUS_VERIFY, because the job offer may have come in
  an earlier message. Messages about bills, parcels and other everyday payments stay NOT_JOB_RELATED.

The site has three pages: Screener (check a message), Practice (tap the risky words in sample messages
and learn why they matter) and Evidence & limitations (data, results and mistakes).

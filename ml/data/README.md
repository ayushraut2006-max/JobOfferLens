# Data

JobOfferLens uses English job messages from five public datasets. The messages stay out of this repository, because some
contain email addresses and phone numbers. [`manifest.json`](manifest.json) records every file hash, count and removal.

## Sources and credits

| Dataset | Creator | Licence | What we use |
|---|---|---|---|
| [JobKavach](https://www.kaggle.com/datasets/jsrujanvishwakarma/jobkavach-india-job-scams) | J Srujan Vishwakarma | CC BY 4.0 | Training: template messages, and real job adverts from EMSCAD |
| [NaukriShield Job Offers](https://www.kaggle.com/datasets/adhipatyasaxena/naukrishield-job-offers) | Adhipatya Saxena | CC BY-SA 4.0 | Training, and its held-out rows for evaluation |
| [Indian Social Media Fraud & Scam Detection](https://www.kaggle.com/datasets/nikhilchauhan02/indian-social-media-fraud-and-scam-detection-dataset) | Nikhil Chauhan | CC BY 4.0 | Rows marked real, for evaluation |
| [Scam Shield](https://huggingface.co/datasets/rasheq/scam-shield-sms) | Mohamed Rasheq | CC BY 4.0 | Training, and its validation and test rows for evaluation |
| [AfriScam](https://huggingface.co/datasets/Afrieval/AfriScam) | Tosin Amuda, Chanice Wanjiku Irungu | CC BY 4.0 | Real messages, for evaluation |

Scam Shield asks for credit to its original authors. Its job messages come from:

- Agarwal, Papasavva, Suarez-Tangil, Vasek. *Fishing for Smishing*, ACM IMC 2025 (CC BY 4.0). Nearly all the real ones.
- Nahapetyan and others. *On SMS Phishing Tactics and Infrastructure*, IEEE S&P 2024 (MIT).
- Mishra, Soni. *SMS Phishing Dataset for Machine Learning and Pattern Recognition*, Mendeley Data 2022 (CC BY 4.0).
- Nazario. *Phishing corpus* (CC BY 4.0).

Changes we made: selected the job messages, removed some rows as described below, and turned labels into 1 (scam) or 0.

## Splits

| File | Rows | Scam | Genuine | Used for |
|---|---|---|---|---|
| `train.csv` | 6,345 | 3,085 | 3,260 | Writing rules and training the optional model |
| `dev.csv` | 65 | 65 | 0 | Checking whether a change helps. Real scam messages only |
| `eval_real.csv` | 151 | 120 | 31 | Final scores |
| `eval_naukrishield.csv` | 25 | 17 | 8 | Final scores, reported separately |

Evaluation rows are never used to write rules, train the model or choose a threshold.

## Messages we wrote

- [`ordinary_messages.txt`](ordinary_messages.txt): 159 ordinary hiring messages, written with AI help and used only to train the model. Nearly
  all genuine rows above are adverts or templates from one dataset, so without these the model warned about normal HR messages.
- [`tests/unseen_ordinary_messages.txt`](../../tests/unseen_ordinary_messages.txt): 120 more, written by an AI helper that had not seen our
  rules, tests or model. They check for false alarms and are never used for training.

None of them is a real message, and they are not part of the final scores.

## What we removed

- Rows without a clear scam or genuine label, and messages that are not about jobs.
- 614 rows in Hinglish, another language or another script.
- 161 NaukriShield rows that are prompts for an AI, not messages.
- 53 exact copies.
- 377 training rows that are near-copies of an evaluation row, and 1 near-copy of a development row. Two messages are
  near-copies when they share at least half of the shorter one's word pairs, ignoring numbers and links.

## Known limits

- Only 31 evaluation messages are genuine, so the false-alarm rate is uncertain. Thirty come from one dataset that marks
  them as real, but they read like templates, and most list company career or help pages as their source.
- Training has no real genuine short messages. Its genuine rows are templates, written examples or long job adverts.
- NaukriShield does not say whether its messages are real or written.

## Rebuild

Download the files listed in `manifest.json` into `ml/data/raw/<dataset>/`, then run:

```powershell
python -m pip install -r requirements-data.txt
python -m ml.prepare_data
```

The script stops if a download is not the file we checked. `git diff ml/data/manifest.json` shows whether the result changed.

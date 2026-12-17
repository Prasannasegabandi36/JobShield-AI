# JobShield AI

Review a job offer, internship letter or recruiter follow-up before responding. The app highlights the phrases behind each warning, explains the points and suggests checks you can perform independently. It works without an API key.

**Example** — An invitation to a technical interview says no fee is required. The first check shows 0 points. A follow-up asks for a registration payment and an OTP. The fee adds 40 points and the OTP request adds 65. The total is capped at 100. Each category counts once even when the recruiter repeats the request.

## Try it in one minute

1. Select **Try example** and choose **Interview invitation**. Click **Analyze risk**.
2. Switch to **Paste text**. Paste the first message below. Uncheck **This is only part of a message or document** for this full example, then analyze it.
3. Expand **Add a follow-up from the same recruiter**. Paste the second message and analyze again. Compare the scores and download the review.
4. Select **Reset** before checking another employer. Use **Session history** to clear the summary list separately.

> You have been shortlisted for a technical interview for our AI internship. No registration fees are required.

> Pay a registration fee of ₹999 today and send your OTP to confirm joining.

## Checking a fragment

Pasted messages start in excerpt mode. For a screenshot or incomplete file, tick **This is only part of a message or document**. Check the input preview before analysis. A fragment without matches gets **Insufficient information**. A weak match gets **Check context**. Stronger warnings apply only to the visible text. Include the full sentence and what came before it, especially around words like “never” or “no”. Changing the input clears the old result.

For real-world testing, use a redacted copy and record only anonymous case IDs in the optional test log. Mark the outcome unknown until independently verified. Separate full offers from excerpts when reviewing misses. A partial quote can reverse the original meaning. For example, “share your OTP” triggers a warning even when the complete message reads “never share your OTP”.

## Deploy a new copy

1. Extract the ZIP. Create a new GitHub repository, for example `jobshield-ai`. Upload the **contents** so that `app.py`, `documents.py`, `screening.py`, `requirements.txt` and `packages.txt` sit together at the repository root. Include the README and tests. Keep private letters and API keys out of Git.
2. In [Streamlit Community Cloud](https://share.streamlit.io/), create an app from the new repository. Choose the branch containing the files, typically `main`, and set the entry point to `app.py`. Select Python 3.12 if available. Deploy.
3. Wait for dependencies to install. Test the three built-in examples before trying a redacted document. The Linux packages install Tesseract with English language data.
4. Optional AI ordering uses a Groq API key. Set `GROQ_API_KEY` in Streamlit’s private app secrets as a quoted TOML string. Never paste a real key in the source or README. Enable the AI checkbox for a review with at least two matched categories. If the option is absent, the app has no configured key.

The app has no dependency on any prior repository, stored data or hosted demo. A new deployment has its own URL. For a personal demo, restrict access to trusted reviewers.

## Run locally on Windows

Use Python 3.12. Open PowerShell in the extracted folder.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Install the Tesseract OCR executable with English data and put its installation directory on PATH for scans and screenshots. Restart the terminal and check `tesseract --list-langs` for `eng`. The Python dependencies alone do not install this executable.

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

For OCR, use `brew install tesseract` on macOS or install the packages in `packages.txt` on Debian/Ubuntu.

## Input and privacy

- Use English text, UTF-8 TXT/MD, DOCX, PDF, PNG, JPEG or WebP. Maximum 20 MB per file, 15 PDF pages and 60,000 characters including follow-up. Images are limited to 20 megapixels.
- PDFium reads embedded PDF text. Tesseract checks pages with fewer than 12 English words. Enable **Read every page with OCR** if text inside images is missing. Check the preview for incorrect amounts, names or missing pages. Remove blank pages. Export image-only Word documents as PDF.
- Uploaded documents and pasted text are processed on the Streamlit host. Redact names, identity numbers and secrets before uploading. The editor shows the original text. Pattern masking is incomplete. Inspect downloaded reports before sharing.
- The app keeps only the latest 20 summary rows in session history. Extracted text may remain in session memory until reset or disconnect. Reset clears working inputs. Clear history separately. The app does not write offers to disk.
- With AI enabled, category IDs and fixed guidance are sent to Groq for ordering. The original offer, evidence excerpts and history are excluded. Category names may reveal the kind of request. Leave AI off for a fully local analysis on your own machine.

## How the score works

`documents.py` extracts text. `screening.py` checks English patterns, including limited handling of negative wording. `app.py` displays evidence and the same rating used in the report.

| Indicator | Points |
| --- | ---: |
| OTP, PIN or password request | 65 |
| Device access | 65 |
| Possible hiring fee | 40 |
| Instruction aimed at the analyzer | 25 |
| Identity or bank documents | 20 |
| Selection without interview | 20 |
| Deadline pressure | 15 |
| Messaging channel or shortened link | 12 |

Low covers 0–29, Medium 30–64 and High 65–100. A short or unrelated message without matches can produce **Insufficient information**. Points are heuristic design choices. They cannot estimate fraud probability. A zero means no matching signs. Always confirm the role and recruiter independently.

Guidance retrieval uses TF-IDF over the matched guidance entries, prioritized by severity. Optional Groq model `openai/gpt-oss-20b` can reorder up to five entries. Only valid permutations are accepted. The app keeps urgent actions first and displays up to three tips. AI failure leaves the rule score unchanged. This is a rule-based project with optional AI ranking. No classifier was trained.

## Tests and limitations

Run from the extracted root using the environment above. On Windows replace `python` with `.\.venv\Scripts\python.exe`.

```bash
python tests.py
python excerpt_test.py
python smoke_test.py
python -m pip install reportlab
python upload_test.py
```

The upload test needs English Tesseract and the DejaVu Sans font. It creates fictional documents in memory. The smoke test checks Low, Medium and High examples, a follow-up and reset. These are regression tests. Measuring accuracy requires an independent labeled test set. Include benign warnings, indirect payment requests, recruiter impersonation and noisy scans. Report false positives and missed scams separately.

The app cannot check live company records, verify signatures, open recruiter links, monitor an inbox or detect every scam. Legitimate hiring can involve deadlines or document requests. Negation, language mixing and OCR mistakes can change results. A scam without familiar phrases may receive zero. Do not deploy this demo as an unattended public document service without access controls, upload isolation and resource limits.

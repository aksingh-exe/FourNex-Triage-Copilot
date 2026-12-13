# FourNex — Hospital-to-Village Triage Copilot (MVP)

A local demonstration prototype for CODERED'26. It accepts a synthetic case, checks explicit danger-sign flags first, returns one of three triage actions, stores the case in SQLite, and shows a dashboard.

## Important safety boundary
- This is a hackathon demonstration only, **not a medical device and not for real patient care**.
- Use synthetic/demo cases only. Do not enter identifiable or real patient information.
- The rule triggers in this MVP are illustrative demo logic, not validated clinical thresholds or a substitute for WHO IMCI / Indian national guidelines.
- A qualified clinician must define and validate every clinical rule before any real-world use.
- A red-flag selection always forces `ESCALATE` in this prototype. The AI explanation layer cannot override that result.
- Image upload is preview-only; the image is not uploaded, stored, or medically interpreted.
- The "AI explanation" is clearly marked as demo-generated. Agnes AI integration is not enabled because the actual Agnes API endpoint, authentication, and request/response schema were not provided.

## 1. Requirements
- Python 3.10 or newer
- Internet connection only to install packages (the app itself runs locally)

## 2. Run on macOS
Open Terminal and run:

```bash
cd ~/Downloads/fournex_triage_mvp
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn app:app --reload
```

Open http://127.0.0.1:8000

To stop the server, press `Control + C` in Terminal.

## 3. Demo walkthrough
1. Click **Load demo case** to fill a synthetic case.
2. Click **Run triage**.
3. Show the three-way decision, the reasons, and the safety-rule status.
4. Try the **red-flag test**: load the demo case, select a danger sign, and run triage. The result must be `ESCALATE`.
5. Open **Dashboard** to show saved cases and the distribution of decisions.
6. Try **Voice input** in a supported browser. If browser speech recognition is unavailable, type the symptoms.
7. Select a photo to preview it. It stays in the browser and is not sent to the backend.

## 4. Project structure
```text
fournex_triage_mvp/
  app.py
  requirements.txt
  README.md
  static/
    index.html
```

## 5. Agnes AI integration
The current version deliberately uses a deterministic, transparent demo explanation so it can run without an undocumented API. Once your team receives Agnes API documentation, implement the provider call in `build_demo_explanation()` in `app.py`. Keep the rule-engine result authoritative:
- evaluate safety rules first;
- pass the structured case and rule result to the model;
- allow the model to explain, but never downgrade `ESCALATE`;
- validate the model's structured response before displaying it.

Do not put API keys in frontend JavaScript. Store them as server-side environment variables.

## 6. Before presenting
- Use only synthetic cases.
- Explain that this is decision support, not diagnosis.
- Say the rules are illustrative and require clinical validation.
- Do not claim measured accuracy or zero missed emergencies unless you have actually evaluated the system on an expert-labelled test set.

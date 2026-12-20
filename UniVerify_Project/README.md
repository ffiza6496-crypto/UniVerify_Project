# UniVerify — University Fake News & Rumor Verification System

A beginner-friendly Python prototype for checking university rumors against a local database of approved notices.

## Features
- Student enters a rumor/message.
- System searches for the closest matching notice in SQLite.
- Results: `POSSIBLE MATCH — CHECK SOURCE`, `UNVERIFIED`, or `OUTDATED`.
- Admin panel to add and delete notices.
- Check history.
- Database is created automatically as `univerify.db`.

## Important limitation
This is a semester-project prototype, not a production fact-checking service. It does not connect to the university website, WhatsApp, or an official API. The matching score is a simple text similarity estimate, not proof that a message is authentic. The sample notices are placeholders and must be replaced with real notices approved by your teacher/university.

## Setup on Windows 10
1. Install Python 3.10 or newer from https://www.python.org/downloads/
2. Extract this ZIP folder.
3. Open the extracted `UniVerify_Project` folder in VS Code.
4. In VS Code, choose **Terminal > New Terminal**.
5. Run:

   ```bash
   python -m venv .venv
   .venv\\Scripts\\activate
   python -m pip install -r requirements.txt
   streamlit run app.py
   ```

6. A browser tab should open with the app. If not, copy the local URL shown in the terminal (usually `http://localhost:8501`).

## Admin password
The demo password is `change-this-password`. Change it before adding real data.

PowerShell (for the current terminal session):
```powershell
$env:UNIVERIFY_ADMIN_PASSWORD="choose-a-private-password"
streamlit run app.py
```

Then enter that password in the Admin Panel.

## Suggested demo
1. Open **Official Notices** and explain that sample data is labelled DEMO DATA.
2. In **Check a Rumor**, paste a message similar to one of the sample notices.
3. Show the closest match and similarity score.
4. Paste an unrelated rumor and show `UNVERIFIED`.
5. Explain that the system flags messages for checking; it does not declare every unmatched message fake.

## Next development stage
- Replace demo notices with verified university notices.
- Add screenshot upload and OCR.
- Add stronger semantic matching (Sentence-BERT).
- Add secure administrator accounts and audit logs.
- Add WhatsApp integration only after the core verifier is tested.

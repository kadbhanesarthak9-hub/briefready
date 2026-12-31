# BriefReady

BriefReady helps turn a vague client request into a structured review so you can spot what is clear, what needs clarification, and what is missing before starting work.

## What It Does

- **Analyse client requests (`POST /analyse`):** Paste a client message and send it to Google's Gemini API to extract points labeled `Confirmed`, `Unclear`, or `Missing`, each with a `category`, `text`, `quote`, and clarifying `question`.
- **Quote verification:** Checks that every quote on `Confirmed` and `Unclear` points is an exact substring of the original request. Invalid quotes are removed, and `Confirmed` points without a valid quote are downgraded to `Unclear`.
- **Missing checklist:** Ensures all 8 core project categories (`pages`, `features`, `content`, `design`, `deadline`, `budget`, `responsibilities`, `acceptance criteria`) are covered, adding `Missing` items for any uncovered category.
- **Click-to-highlight:** Clicking a point with a verified quote highlights that exact phrase in the original request.
- **Offline sample mode:** Clicking **Try sample** loads and displays built-in sample data locally without calling the API.

## How to Run

1. Create a `.env` file in the project root:
   ```env
   GEMINI_API_KEY=your_api_key_here
   GEMINI_MODEL=gemini-3.1-flash-lite
   ```
   (`GEMINI_MODEL` is optional and defaults to `gemini-3.1-flash-lite`.)

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Start the Flask server:
   ```bash
   python app.py
   ```

4. Open `http://127.0.0.1:5000` in your browser.

## Tools Used

- **Backend:** Python, Flask, Pydantic, python-dotenv
- **AI:** Google Gemini API (`google-genai` SDK)
- **Frontend:** HTML, CSS, vanilla JavaScript
- **Development assistance:** AI tools (Claude and Antigravity) helped write the code.

## Known Limitations

- **No editing or export yet:** Results are currently read-only in the browser (no inline brief editing, saving, or export).
- **No accounts or storage:** There is no login, user authentication, or database; requests are not stored or logged by the app.
- **Gemini free-tier privacy & limits:** Pasted text is sent to Google's Gemini API. On the free tier, Google may use submitted text to improve its products, and rate limits (`429`) can occur. Do not paste personal or confidential details.
- **Exact substring matching:** Quote verification is case-sensitive and exact; minor paraphrasing by the model causes the quote to be stripped.

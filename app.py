import json
import os
from typing import List, Literal

from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory
from google import genai
from google.genai import errors as genai_errors
from pydantic import BaseModel, Field

load_dotenv()

app = Flask(__name__, static_folder=None)

VALID_LABELS = ("Confirmed", "Unclear", "Missing")
VALID_CATEGORIES = (
    "pages",
    "features",
    "content",
    "design",
    "deadline",
    "budget",
    "responsibilities",
    "acceptance criteria",
    "other",
)

CategoryType = Literal[
    "pages",
    "features",
    "content",
    "design",
    "deadline",
    "budget",
    "responsibilities",
    "acceptance criteria",
    "other",
]

# Fixed checklist of categories that every project brief should cover.
MISSING_CHECKLIST = [
    {
        "category": "pages",
        "text": "Pages: which pages or screens are needed?",
        "question": "Which specific pages or screens should be included?",
    },
    {
        "category": "features",
        "text": "Features: what core functionality is required?",
        "question": "What specific features and user actions are required?",
    },
    {
        "category": "content",
        "text": "Content: who provides text, images, and assets?",
        "question": "Who will provide the written copy, photos, and other content?",
    },
    {
        "category": "design",
        "text": "Design: what visual style or brand guidelines apply?",
        "question": "Do you have brand guidelines, colors, or reference sites for the design?",
    },
    {
        "category": "deadline",
        "text": "Deadline: when does the project need to launch?",
        "question": "What is your target launch date or deadline?",
    },
    {
        "category": "budget",
        "text": "Budget: what is the budget range?",
        "question": "What budget range do you have in mind for this project?",
    },
    {
        "category": "responsibilities",
        "text": "Responsibilities: who handles hosting, domain, and ongoing updates?",
        "question": "Who is responsible for hosting, domain setup, and post-launch updates?",
    },
    {
        "category": "acceptance criteria",
        "text": "Acceptance criteria: how will completion be approved?",
        "question": "What needs to be true for you to consider the project complete and approved?",
    },
]

SYSTEM_INSTRUCTION = """You are BriefReady, an assistant that turns a vague client request into a structured project brief review.
Rules:
1. Never invent, assume, or extrapolate details that are not in the client's request.
2. Classify each extracted point with one label: "Confirmed", "Unclear", or "Missing".
   - Confirmed: explicitly and clearly stated in the request.
   - Unclear: mentioned in the request, but vague or ambiguous (e.g. "modern", "quickly", "simple").
   - Missing: important project detail not mentioned at all in the request.
3. Assign every point one category from: "pages", "features", "content", "design", "deadline", "budget", "responsibilities", "acceptance criteria", "other".
4. For Confirmed and Unclear points, `quote` MUST be an exact, character-for-character substring copied from the client's request. For Missing points, `quote` MUST be "".
5. For Confirmed points, `question` should be "". For Unclear and Missing points, `question` should be a short, polite clarifying question for the client.
6. Keep `text` concise and clear."""


class BriefPoint(BaseModel):
    label: Literal["Confirmed", "Unclear", "Missing"]
    category: CategoryType = Field(description="Category of the requirement.")
    text: str = Field(description="Short summary of the point.")
    quote: str = Field(description="Exact substring from the request, or empty string if missing.")
    question: str = Field(description="Clarifying question for Unclear/Missing points, or empty string.")


class BriefAnalysis(BaseModel):
    points: List[BriefPoint]


def verify_quotes(points: list[dict], request_text: str) -> list[dict]:
    """Verify quotes on Confirmed and Unclear points; remove invalid quotes and downgrade Confirmed."""
    verified = []
    for raw_point in points:
        label = raw_point.get("label", "Unclear")
        if label not in VALID_LABELS:
            label = "Unclear"

        category = raw_point.get("category", "other")
        if category not in VALID_CATEGORIES:
            category = "other"

        text = str(raw_point.get("text", "")).strip()
        quote = str(raw_point.get("quote", ""))
        question = str(raw_point.get("question", "")).strip()

        if not text:
            continue

        if label == "Missing":
            quote = ""
        elif not quote or quote not in request_text:
            quote = ""
            if label == "Confirmed":
                label = "Unclear"
                if not question:
                    question = "Could you clarify this requirement?"

        verified.append({
            "label": label,
            "category": category,
            "text": text,
            "quote": quote,
            "question": question,
        })
    return verified


def add_missing_checklist(points: list[dict]) -> list[dict]:
    """Append Missing points from the fixed checklist for any uncovered category."""
    covered_categories = {p["category"] for p in points}

    result = list(points)
    for item in MISSING_CHECKLIST:
        if item["category"] not in covered_categories:
            result.append({
                "label": "Missing",
                "category": item["category"],
                "text": item["text"],
                "quote": "",
                "question": item["question"],
            })
    return result


def analyse_with_gemini(request_text: str) -> list[dict]:
    """Send the client request to Gemini and return verified, checklist-complete points."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not set in .env.")

    model = os.getenv("GEMINI_MODEL", "").strip() or "gemini-3.1-flash-lite"

    client = genai.Client(api_key=api_key)
    interaction = client.interactions.create(
        model=model,
        system_instruction=SYSTEM_INSTRUCTION,
        input=f"Client request:\n{request_text}",
        store=False,
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": BriefAnalysis.model_json_schema(),
        },
    )

    output_text = interaction.output_text
    if not output_text:
        raise RuntimeError("Gemini returned an empty response.")

    parsed = BriefAnalysis.model_validate_json(output_text)
    raw_points = [point.model_dump() for point in parsed.points]
    verified_points = verify_quotes(raw_points, request_text)
    return add_missing_checklist(verified_points)


@app.get("/")
def serve_index():
    """Serve the main BriefReady page."""
    return send_from_directory(".", "index.html")


@app.get("/style.css")
def serve_css():
    """Serve the stylesheet."""
    return send_from_directory(".", "style.css")


@app.get("/script.js")
def serve_js():
    """Serve the frontend script."""
    return send_from_directory(".", "script.js")


@app.post("/analyse")
def analyse_endpoint():
    """Analyse a pasted client request and return structured brief points."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Invalid JSON request body."}), 400

    client_text = str(payload.get("text", "")).strip()
    if not client_text:
        return jsonify({"error": "Please paste a client request first."}), 400

    try:
        points = analyse_with_gemini(client_text)
        return jsonify({"points": points})
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 500
    except genai_errors.APIError as exc:
        if getattr(exc, "code", None) == 429 or "429" in str(exc):
            return jsonify({"error": "Free limit reached, try again later"}), 429
        return jsonify({"error": "AI analysis failed. Please check your API key, model, and network connection."}), 502
    except (json.JSONDecodeError, RuntimeError) as exc:
        return jsonify({"error": f"Could not parse AI response: {exc}"}), 502
    except Exception as exc:
        if "429" in str(exc):
            return jsonify({"error": "Free limit reached, try again later"}), 429
        return jsonify({"error": "AI analysis failed. Please check your API key, model, and network connection."}), 502


if __name__ == "__main__":
    app.run(debug=False)

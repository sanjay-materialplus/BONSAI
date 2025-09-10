# api/routes/text_analysis_routes.py

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List, Literal, Optional, Dict, Any
import openai
import logging
import json

router = APIRouter()

class TextAnalysisRequest(BaseModel):
    text: str = Field(..., description="The text to analyze (OCR output).")
    tasks: List[Literal["ner", "pos", "brand_ner", "language_detection"]] = Field(
        ..., description="List of analysis tasks to perform"
    )
    model_name: Optional[str] = Field("gpt-4o", description="Model to use for analysis")

class TextAnalysisResponse(BaseModel):
    results: Dict[str, Any]

def extract_first_json(s: str) -> str | None:
    """
    Attempt to extract the first balanced JSON object substring from s.
    Returns substring including braces, or None if not found.
    """
    start = s.find("{")
    if start == -1:
        return None
    depth = 0
    for i in range(start, len(s)):
        if s[i] == "{":
            depth += 1
        elif s[i] == "}":
            depth -= 1
            if depth == 0:
                return s[start:i+1]
    return None

@router.post("/text-analysis", response_model=TextAnalysisResponse)
async def text_analysis(request: TextAnalysisRequest):
    text = request.text.strip()
    tasks = request.tasks
    model_name = request.model_name

    if not text:
        raise HTTPException(status_code=400, detail="Text is empty.")
    if not tasks:
        raise HTTPException(status_code=400, detail="No tasks selected.")

    engine = model_name if model_name in ["gpt-4o"] else None
    if not engine:
        raise HTTPException(status_code=400, detail="Invalid model selected")

    # System prompt: explicitly forbid fences
    system_message = {
        "role": "system",
        "content": (
            "You are an AI assistant specialized in text analysis. "
            "When asked, respond with valid JSON only, no explanation, and do NOT wrap the JSON in markdown or code fences."
        )
    }

    # Build user prompt
    analyses = []
    if "ner" in tasks:
        analyses.append(
            '- "ner": list all named entities in the text with their types, '
            'and include their character start/end indices.'
        )
    if "pos" in tasks:
        analyses.append(
            '- "pos": list each token with its part-of-speech tag, '
            'and include character start/end indices.'
        )
    if "brand_ner" in tasks:
        analyses.append(
            '- "brand_ner": list all brand or product names mentioned, '
            'label each with category if possible, including character indices.'
        )
    if "language_detection" in tasks:
        analyses.append(
            '- "language_detection": detect the language(s) of the text, '
            'provide all three "language" (ISO code, e.g., "en"), '
        '"language_full" (full name, e.g., "English"), '
        'and "confidence" (a number between 0 and 1). '
        'If uncertain, still return these fields, with code "unknown" or confidence low.'
        )
    analyses_instructions = "\n".join(analyses)

    user_content = f"""
Here is the text to analyze (preserve spelling and punctuation exactly):
\"\"\"
{text}
\"\"\"
Please perform the following analyses and return a JSON object with only the requested keys, and do NOT wrap the JSON in markdown or code fences—return exactly the JSON object:
{analyses_instructions}

Example structure if all tasks selected:
{{
  "ner": [ {{ "entity": "...", "type": "...", "start": 0, "end": 5 }} ],
  "pos": [ {{ "token": "...", "tag": "NN", "start": 0, "end": 5 }} ],
  "brand_ner": [ {{ "brand": "...", "category": "...", "start": 0, "end": 5 }} ],
  "language_detection": {{ "language": "en", "confidence": 0.98 }}
}}
If a task was not requested, omit that key entirely.
Return valid JSON only, without any surrounding backticks or markdown.
""".strip()

    messages = [
        system_message,
        {"role": "user", "content": user_content}
    ]

    try:
        response = openai.ChatCompletion.create(
            engine=engine,
            messages=messages,
            max_tokens=1500,
            temperature=0.0,
        )
    except Exception as e:
        logging.error(f"OpenAI API error in text_analysis: {e}")
        raise HTTPException(status_code=500, detail="Error calling OpenAI API")

    result_text = response.choices[0].message.content.strip()

    # Helper to strip code fences
    def strip_code_fences(s: str) -> str:
        if s.startswith("```"):
            lines = s.splitlines()
            # Drop first line if fence
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            # Drop last line if fence
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            s = "\n".join(lines).strip()
        return s

    cleaned = strip_code_fences(result_text)

    # Attempt to parse JSON
    json_content: Dict[str, Any]
    try:
        json_content = json.loads(cleaned)
    except json.JSONDecodeError:
        # Try to extract a JSON substring
        candidate = extract_first_json(cleaned)
        if candidate:
            try:
                json_content = json.loads(candidate)
            except Exception as e2:
                logging.warning(f"Extracted JSON but failed to load: {e2}; returning raw.")
                json_content = {"raw": cleaned}
        else:
            logging.warning("No JSON object found in model output; returning raw.")
            json_content = {"raw": cleaned}
    except Exception as e:
        logging.error(f"Unexpected error parsing JSON: {e}")
        json_content = {"raw": cleaned}

    return TextAnalysisResponse(results=json_content)

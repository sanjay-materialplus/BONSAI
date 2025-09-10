from fastapi import APIRouter, UploadFile, File, Form, HTTPException
import logging
import openai
import cv2
import numpy as np
from config import OpenAIConfig
from pydantic import BaseModel
from utils.image_utils import convert_image_to_base64
from utils.cost_utils import calculate_cost
from utils.json_utils import parse_to_json

# Ensure OpenAI is configured as soon as this module is imported
OpenAIConfig.configure_openai()

router = APIRouter()

class ImageResponse(BaseModel):
    OCR: str
    json_content: dict
    usage: dict

@router.post("/OCR-image", response_model=ImageResponse)
async def ocr_image(
    file: UploadFile = File(...),
    model_name: str = Form(...),
):
    try:
        # 1) Read and base64‐encode the image
        image_bytes = await file.read()
        np_img = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_COLOR)
        base64_image = convert_image_to_base64(np_img)

        # 2) Build an OCR‐specific prompt
        prompt = {
            "role": "user",
            "content": [
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}
                },
                {
                    "type": "text",
                    "text": (
                        "Perform OCR on the provided image. "
                        "Extract all text (including punctuation, line breaks, etc.) "
                        "and return (1) a plain‐text description of exactly what you see, "

                        "(for example, a single \"text\" field or an array of lines)."
                    )
                }
            ]
        }

        messages = [
            {"role": "system", "content": "You are an AI assistant that helps with OCR tasks."},
            prompt
        ]

        # 3) Validate model name
        engine = model_name if model_name in ["gpt-4o"] else None
        if not engine:
            raise HTTPException(status_code=400, detail="Invalid model selected")

        # 4) Call GPT‐4o
        response = openai.ChatCompletion.create(
            engine=engine,
            messages=messages,
            max_tokens=500
        )

        # 5) Extract result, parse JSON, compute usage/cost
        if response and response.choices:
            result_text = response.choices[0].message.content
            json_content = parse_to_json(result_text)

            # Compute usage/ cost exactly as before
            usage = response.get("usage", {})
            prompt_tokens = usage.get("prompt_tokens", 0)
            completion_tokens = usage.get("completion_tokens", 0)
            total_tokens = usage.get("total_tokens", 0)
            cost = calculate_cost(prompt_tokens, completion_tokens, model_name)

            # Put all usage details back into the `usage` dict
            usage.update({
                "input_tokens": prompt_tokens,
                "output_tokens": completion_tokens,
                "total_tokens": total_tokens,
                "cost": cost
            })

            return ImageResponse(
                OCR=result_text,
                json_content=json_content,
                usage=usage
            )

        else:
            raise HTTPException(status_code=500, detail="Empty response from OpenAI")

    except Exception as e:
        logging.error(f"Error in ocr_image: {e}")
        raise HTTPException(status_code=500, detail=str(e))

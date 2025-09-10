from fastapi import FastAPI, UploadFile, File
from fastapi.responses import JSONResponse
import pandas as pd
import io
import json
from customer_segment import auto_segmentation

app = FastAPI()

@app.post("/segment")
async def segment(file: UploadFile = File(...)):
    """
    Endpoint expects a CSV file.
    Returns JSON with:
      - "segments": each segment has a 5-ID sample
      - "all_ids": dictionary of full ID lists for each segment
    """
    try:
        contents = await file.read()
        print("🔹 Raw CSV (first 200 chars):", contents.decode("utf-8")[:200])
        df = pd.read_csv(io.StringIO(contents.decode("utf-8")), delimiter=",")
        print(f"🔹 CSV shape: {df.shape}")
        if not df.empty:
            print("🔹 First row:", df.iloc[0].to_dict())
    except Exception as e:
        return JSONResponse(status_code=400, content={"error": f"CSV parsing failed: {e}"})

    try:
        insights_json = auto_segmentation(df)  # returns a JSON string
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": f"Segmentation failed: {e}"})

    # Return as JSON
    return JSONResponse(content=json.loads(insights_json))

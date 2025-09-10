from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import JSONResponse
import pandas as pd
import io
import json
import os

# Import the custom function from plot_generation.py
from plot_generation import run_user_plot_code

app = FastAPI()

@app.post("/execute")
async def execute_plot(
    code: str = Form(...),  # ✅ Accept 'code' from form-data
    file: UploadFile = File(...)  # ✅ Accept 'file' as a binary upload
):
    """
    API expects:
    - 'code': Python script (string) sent as form-data
    - 'file': CSV file sent as binary form-data
    """

    # 🔹 Save CSV file to a temporary location
    temp_csv_path = "/tmp/dataset.csv"
    try:
        with open(temp_csv_path, "wb") as f:
            f.write(await file.read())  # Save file from UploadFile to disk
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error saving CSV file: {e}")

    # 🔹 Debugging: Print received code
    print("🔹 Received Code:")
    print(code)

    # Ensure 'dataset.csv' is replaced with the actual saved file path
    cleaned_code = code.strip().replace("dataset.csv", temp_csv_path)

    # 4. Run the user-provided code
    try:
        base64_image = run_user_plot_code(cleaned_code, pd.read_csv(temp_csv_path))
        return JSONResponse(content={"image_base64": base64_image})
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

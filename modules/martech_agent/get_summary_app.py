# app.py
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import JSONResponse
import pandas as pd
from get_summary import run_user_summary_code

app = FastAPI()

@app.post("/execute_summary")
async def execute_summary(
    code: str = Form(...),  # Accept 'code' from form-data
    file: UploadFile = File(...)  # Accept 'file' as a binary upload
):
    """
    API expects:
    - 'code': Python script (string) sent as form-data.
      The code must define 'info_output' and 'describe_output' variables.
    - 'file': CSV file sent as binary form-data.
    """
    temp_csv_path = "/tmp/dataset.csv"
    try:
        with open(temp_csv_path, "wb") as f:
            f.write(await file.read())
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error saving CSV file: {e}")

    print("🔹 Received Code:")
    print(code)
    
    cleaned_code = code.strip().replace("dataset.csv", temp_csv_path)
    
    try:
        df = pd.read_csv(temp_csv_path)
        result = run_user_summary_code(cleaned_code, df)
        return JSONResponse(content=result)
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

# if __name__ == '__main__':
#     import uvicorn
#     uvicorn.run(app, host="0.0.0.0", port=8000)

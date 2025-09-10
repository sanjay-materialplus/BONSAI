import pandas as pd
import base64
from io import BytesIO
import re

def run_user_plot_code(code: str, df: pd.DataFrame) -> str:
    """
    Executes user-provided code with a given DataFrame (df).
    The code must define a variable 'image_base64' which contains the encoded image.
    
    This function handles inputs that include textual descriptions and/or markdown
    code blocks with or without language specifiers.
    
    Returns:
        str: Base64-encoded image
    """
    
    # 🔹 Debugging: Print received code before processing
    print("🔹 Received Code:")
    print(code)
    
    # Regex to capture code inside triple backticks, with an optional language specifier
    pattern = re.compile(r"```(?:\w+)?\s*(.*?)\s*```", re.DOTALL)
    match = pattern.search(code)
    if match:
        extracted_code = match.group(1)
    else:
        extracted_code = code.strip()
    
    print("🔹 Extracted Code:")
    print(extracted_code)
    
    # Replace the CSV loading call with the provided DataFrame
    cleaned_code = extracted_code.replace("pd.read_csv('dataset.csv')", "df")
    
    print("🔹 Final Code to Execute:")
    print(cleaned_code)
    
    # Execution Context: Provide the DataFrame under the name 'df'
    exec_context = {'df': df}
    
    try:
        exec(cleaned_code, {}, exec_context)
    except Exception as e:
        raise ValueError(f"Code execution failed: {e}")
    
    # Ensure the 'image_base64' variable exists after execution
    if 'image_base64' not in exec_context:
        raise ValueError(
            "No 'image_base64' variable found after executing user code. "
            "Ensure your code properly defines 'image_base64' before finishing."
        )
    
    return exec_context['image_base64']

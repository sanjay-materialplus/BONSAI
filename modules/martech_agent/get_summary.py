# summary_executor.py
import pandas as pd
import io

def run_user_summary_code(code: str, df: pd.DataFrame) -> dict:
    """
    Executes user-provided code with a given DataFrame (df).
    The code must define variables 'info_output' and 'describe_output'
    which contain the outputs of df.info() and df.describe() respectively.
    Returns a dictionary with keys 'info' and 'describe'.
    """
    print("🔹 Received Code:")
    print(code)
    
    cleaned_code = code.strip()
    if cleaned_code.startswith("```") and cleaned_code.endswith("```"):
        cleaned_code = cleaned_code[3:-3].strip()
    
    cleaned_code = cleaned_code.replace("pd.read_csv('dataset.csv')", "df")
    
    print("🔹 Cleaned Code:")
    print(cleaned_code)
    
    exec_context = {'df': df, 'io': io}
    try:
        exec(cleaned_code, {}, exec_context)
    except Exception as e:
        raise ValueError(f"Code execution failed: {e}")
    print("🔹 Execution Context:", exec_context)
    print("🔹 Execution Context:", exec_context["summary"]["describe"])
    # if 'info_output' not in exec_context or 'describe_output' not in exec_context:
    #     raise ValueError(
    #         "Required variables 'info_output' and 'describe_output' not found after code execution. "
    #         "Ensure your code defines both variables."
    #     )
    
    return {
        # "info": exec_context['info_output'],
        "describe": exec_context["summary"]["describe"]
    }

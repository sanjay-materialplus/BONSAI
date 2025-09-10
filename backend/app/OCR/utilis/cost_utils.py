def calculate_cost(prompt_tokens, completion_tokens, model_name):
    if model_name == "gpt-4o":
        input_cost_rate = 0.0028  # example rate, change as needed
        output_cost_rate = 0.0110
    else:
        raise ValueError("Invalid model name")
    
    input_cost = (prompt_tokens / 1000) * input_cost_rate
    output_cost = (completion_tokens / 1000) * output_cost_rate
    return input_cost + output_cost
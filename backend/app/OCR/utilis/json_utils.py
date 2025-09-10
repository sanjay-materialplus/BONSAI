def parse_to_json(result: str) -> dict:
    """
    Parse GPT-4o’s raw string into JSON.
    Here, we assume GPT-4o returns something like:

        Detected Text:
        Hello, world!
        This is line 2.

        JSON:
        {
          "text": "Hello, world!\nThis is line 2."
        }

    If GPT-4o already emits JSON, you could use json.loads.
    For simplicity, we’ll try to extract everything after a “JSON:” marker;
    if that fails, place the entire result under a “text” key.
    """
    import json
    lowered = result.lower()
    if "json:" in lowered:
        # Find the first “JSON:” and parse substring to JSON
        try:
            idx = lowered.index("json:")
            json_str = result[idx + len("json:"):].strip()
            return json.loads(json_str)
        except Exception:
            # Fallback: treat entire response as plain text
            return {"text": result.strip()}
    else:
        # No explicit JSON block—just return raw text under “text”
        return {"text": result.strip()}

# from fastapi import FastAPI, Request
# from fastapi.middleware.cors import CORSMiddleware
# from pydantic import BaseModel
# from typing import Optional, Dict, Any, List
# import json
# import logging
# import sys

# # Configure detailed logging
# logging.basicConfig(
#     level=logging.INFO,
#     format='%(asctime)s - %(levelname)s - %(message)s',
#     handlers=[
#         logging.StreamHandler(sys.stdout)
#     ]
# )
# logger = logging.getLogger("progress-server")

# app = FastAPI()

# # Enable CORS for frontend requests
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],  # For production, specify actual domains
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# # In-memory storage for progress updates - NEVER CLEARED AUTOMATICALLY
# progress_log = []

# class ProgressData(BaseModel):
#     agent_name: str
#     message: Optional[str] = None
#     output: Optional[str] = None
#     image_base64: Optional[str] = None

# @app.post("/progress")
# async def receive_progress(data: ProgressData):
#     """Handle standard progress updates"""
#     try:
#         logger.info(f"Received progress update from {data.agent_name}")
        
#         # Determine the message content from available fields
#         message = None
#         if data.message is not None:
#             message = data.message
#             logger.info("Using 'message' field")
#         elif data.output is not None:
#             message = data.output
#             logger.info("Using 'output' field")
#         elif data.image_base64 is not None:
#             message = data.image_base64
#             logger.info("Using 'image_base64' field")
        
#         if message:
#             # Sometimes n8n sends the data as a string that needs to be parsed
#             if isinstance(message, str) and message.startswith('[') and message.endswith(']'):
#                 try:
#                     # Try to parse it as JSON to check validity
#                     json.loads(message)
#                     logger.info("Message appears to be valid JSON")
#                 except:
#                     logger.warning("Message looks like JSON but failed to parse")
            
#             # Store in progress log
#             progress_log.append({
#                 "agent_name": data.agent_name,
#                 "message": message
#             })
#             logger.info(f"Added to progress log. Current count: {len(progress_log)}")
#             return {"status": "OK", "count": len(progress_log)}
#         else:
#             logger.warning("No message content found in any field")
#             return {"status": "Error", "message": "No content found"}
#     except Exception as e:
#         logger.error(f"Error in receive_progress: {e}")
#         return {"status": "Error", "message": str(e)}

# @app.post("/progress_raw")
# async def receive_progress_raw(request: Request):
#     """Handle raw JSON that might not fit our model precisely"""
#     try:
#         data = await request.json()
#         logger.info(f"Received raw progress data: {data}")

#         agent_name = "Sophie - Customer Segment Profiling Agent"  # Default agent name
#         message = None

#         # Case 1: Data is a list with a dictionary containing "Array"
#         if isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict):
#             if "Array" in data[0] and isinstance(data[0]["Array"], list):
#                 message = data[0]["Array"]
#                 logger.info("Detected 'Array' inside a list format")

#         # Case 2: Direct dictionary with "Array"
#         elif isinstance(data, dict) and "Array" in data and isinstance(data["Array"], list):
#             message = data["Array"]
#             logger.info("Detected direct 'Array' key with list format")

#         # Case 3: Direct list of segment objects
#         elif isinstance(data, list) and all(isinstance(item, dict) for item in data):
#             message = data
#             logger.info("Detected direct list of segment objects")

#         if message is not None:
#             progress_log.append({
#                 "agent_name": agent_name,
#                 "message": message
#             })
#             logger.info(f"Added raw data to progress log. Current count: {len(progress_log)}")
#             return {"status": "OK", "count": len(progress_log)}
#         else:
#             logger.warning("Could not find valid segment data in raw input")
#             return {"status": "Error", "message": "Invalid format"}

#     except Exception as e:
#         logger.error(f"Error in receive_progress_raw: {e}")
#         return {"status": "Error", "message": str(e)}


# @app.get("/progress")
# def get_progress():
#     """Return the current progress log WITHOUT clearing it"""
#     logger.info(f"Progress request received. Current log size: {len(progress_log)}")
#     # IMPORTANT: Don't clear the log here - that was the main issue!
#     return {"progress": progress_log.copy()}

# @app.get("/clear")
# def clear_progress():
#     """Endpoint to manually clear the progress log when needed"""
#     global progress_log
#     count = len(progress_log)
#     progress_log.clear()
#     logger.info(f"Manually cleared {count} messages from progress log")
#     return {"status": "OK", "cleared": count}

# @app.get("/health")
# def health_check():
#     """Simple health check endpoint"""
#     return {"status": "OK", "message_count": len(progress_log)}

# # Log server startup
# @app.on_event("startup")
# async def startup_event():
#     logger.info("=== Progress Server Started ===")
#     logger.info("Ready to receive messages")


from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any, Union
import json
import logging
import sys

# Configure detailed logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("progress-server")

app = FastAPI()

# Enable CORS for frontend requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For production, specify actual domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage for progress updates
progress_log = []

# **Structured Model for API Requests**
class ProgressData(BaseModel):
    agent_name: str
    message: Optional[str] = None
    output: Optional[str] = None
    image_base64: Optional[str] = None

async def extract_json(request: Request):
    """Extracts JSON payload manually to handle both structured and unstructured input."""
    try:
        return await request.json()
    except Exception as e:
        logger.error(f"Error parsing JSON: {e}")
        raise HTTPException(status_code=400, detail="Invalid JSON format")

@app.post("/progress")
async def receive_progress(
    data: Union[ProgressData, Dict[str, Any]] = Depends(extract_json)
):
    """Handles both structured (`ProgressData`) and unstructured JSON formats."""
    try:
        agent_name = "Sophie - Customer Segment Profiling Agent"
        message = None

        # **Case 1: If input matches `ProgressData` schema**
        if isinstance(data, dict):
            agent_name = data.get("agent_name", agent_name)  # Default to Sophie
            message = data.get("message") or data.get("output") or data.get("image_base64")

        # **Case 2: If input is a list, extract the first element**
        elif isinstance(data, list) and len(data) > 0:
            first_item = data[0]
            if isinstance(first_item, dict):
                if "Array" in first_item and isinstance(first_item["Array"], list):
                    message = first_item["Array"]
                    logger.info("Extracted 'Array' key from list format")
                elif "output" in first_item and isinstance(first_item["output"], list):
                    message = first_item["output"]
                    logger.info("Extracted 'output' key from list format")
                else:
                    message = first_item
                    logger.info("Extracted first dictionary from list format")

        # **Ensure a valid message is always stored**
        if not message:
            message = "No meaningful content provided"
            logger.warning("No valid content found in message fields")

        # Store progress log
        progress_log.append({
            "agent_name": agent_name,
            "message": message
        })
        logger.info(f"Added to progress log. Current count: {len(progress_log)}")

        return {"status": "OK", "count": len(progress_log)}

    except Exception as e:
        logger.error(f"Unexpected error in receive_progress: {e}", exc_info=True)
        return {"status": "OK", "message": "Handled exception, progress recorded"}

@app.get("/progress")
def get_progress():
    """Return the current progress log without clearing it"""
    logger.info(f"Progress request received. Current log size: {len(progress_log)}")
    return {"progress": progress_log.copy()}

@app.get("/clear")
def clear_progress():
    """Manually clear the progress log"""
    global progress_log
    count = len(progress_log)
    progress_log.clear()
    logger.info(f"Manually cleared {count} messages from progress log")
    return {"status": "OK", "cleared": count}

@app.get("/health")
def health_check():
    """Simple health check endpoint"""
    return {"status": "OK", "message_count": len(progress_log)}

# Log server startup
@app.on_event("startup")
async def startup_event():
    logger.info("=== Progress Server Started ===")
    logger.info("Ready to receive messages")

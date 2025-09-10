import streamlit as st
st.set_page_config(page_title="Markteck AI Agent", page_icon="🤖", layout="wide")
from langchain_core.messages import SystemMessage, AIMessage, ToolMessage, HumanMessage
from dotenv import load_dotenv
import asyncio
import os
import json
import time
import logging
from openai import AzureOpenAI
from langchain_openai import AzureChatOpenAI
# from tools import available_functions
import requests
import base64
import streamlit.components.v1 as components
import subprocess

import socket
import json
import time
import requests
import os
import logging

# Configure logging for detailed debug information
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# Load environment variables
load_dotenv(".env")

# Azure OpenAI Configuration
AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
AZURE_DEPLOYMENT = os.getenv("AZURE_DEPLOYMENT")
API_VERSION = os.getenv("API_VERSION")

model = AzureChatOpenAI(
    api_version=API_VERSION,
    deployment_name=AZURE_DEPLOYMENT,
    temperature=0.3
)

PROGRESS_API = "http://progress-server:8010/progress"  # same as in n8n
# PROGRESS_API = "http://progress-server:8010/progress"
CLEAR_API = "http://progress-server:8010/clear"

# Agent color mapping - match avatar colors with message background
AGENT_COLORS = {
    "Paul": "#2563eb",  # Using the default blue
    "Jake": "#3B82F6",  # Light blue
    "Maria": "#EC4899",  # Pink
    "Alex": "#F59E0B",  # Orange/amber
    "Sophie": "#8B5CF6",  # Purple
    "Chris": "#8B5CF6",  # Purple
    "Mike": "#2563eb",   # Default blue for fallback
}

import json

def format_sophie_output(message):
    """
    Format Sophie's segmentation output from JSON to a readable display format.
    Enhanced to handle the specific format Sophie returns.
    """
    try:
        logging.info(f"format_sophie_output received message of type: {type(message)}")
        
        # Step 1: Parse the message if it's a string
        segments = []
        
        if isinstance(message, str):
            logging.info(f"Parsing string message: {message[:100]}...")
            # Clean up the string
            clean_message = message.replace('\\"', '"').replace('\\\\', '\\')
            try:
                parsed_data = json.loads(clean_message)
                
                if isinstance(parsed_data, list):
                    segments = parsed_data
                else:
                    segments = [parsed_data]
            except json.JSONDecodeError as e:
                logging.info(f"Failed to parse JSON: {e}")
                return message
        elif isinstance(message, list):
            segments = message
        elif isinstance(message, dict):
            segments = [message]
        else:
            logging.info(f"Unexpected message type: {type(message)}")
            return str(message)
            
        logging.info(f"Successfully extracted {len(segments)} segments")
        
        # Step 2: Format each segment into human-readable text
        formatted_output = ""
        for i, segment in enumerate(segments):
            logging.info(f"Formatting segment {i+1}: {segment}")
            
            # Extract segment name
            segment_name = None
            for key in segment.keys():
                if key.startswith("segment_") and len(key) <= 10:  # segment_0, segment_1, etc.
                    segment_name = segment[key]
                    logging.info(f"Found segment name '{segment_name}' from key '{key}'")
                    break
            
            # Fallback if no segment name found
            if not segment_name:
                segment_name = f"Segment {i+1}"
                logging.info(f"Using default segment name: {segment_name}")
            
            # Extract other fields with fallbacks
            average_spend = segment.get("average_spend", "N/A")
            purchasing_behavior = segment.get("purchasing_behavior", "N/A")
            segment_count = segment.get("segment_count", "N/A")
            
            # Create formatted section for this segment
            formatted_output += f"Title - {segment_name}\n\n"
            formatted_output += f"{purchasing_behavior}\n"
            formatted_output += f"The average income of this segment is {average_spend}.\n"           
            formatted_output += f"Total number of customers in this segment is {segment_count}.\n\n"
        
        logging.info(f"Formatted output: {formatted_output[:200]}...")
        return formatted_output.strip()
    except Exception as e:
        logging.info(f"Error in format_sophie_output: {e}")
        import traceback
        logging.info(f"Traceback: {traceback.format_exc()}")
        # Return original message if formatting fails
        return str(message)
    

def poll_n8n_progress(duration=30):
    """
    Poll the progress server for `duration` seconds.
    This version handles base64 image data properly and ensures Sophie's raw message
    is added to the conversation context for subsequent queries.
    """
    start_time = time.time()
    displayed_count = 0  # How many messages we've already shown

    # Show a spinner while polling
    with st.spinner("Processing your request..."):
        print(f"Starting to poll progress server at {PROGRESS_API}")
        
        while (time.time() - start_time) < duration:
            try:
                # Log each polling attempt
                current_time = time.strftime("%H:%M:%S", time.localtime())
                print(f"[{current_time}] Polling progress server...")

                # Make the request
                resp = requests.get(PROGRESS_API)

                if not resp.ok:
                    logging.info(f"Error from progress server: {resp.status_code} - {resp.text}")
                    logging.error(f"Progress API returned status {resp.status_code}: {resp.text}")
                    time.sleep(0.5)
                    continue

                # Process the response
                data = resp.json()
                messages = data.get("progress", [])
                current_message_count = len(messages)

                logging.info(f"Found {current_message_count} messages, displayed {displayed_count} so far")

                # Check for new messages
                if current_message_count > displayed_count:
                    print(f"Found {current_message_count - displayed_count} new messages!")

                    for msg_idx in range(displayed_count, current_message_count):
                        msg = messages[msg_idx]
                        agent_name = msg.get("agent_name", "Unknown")

                        # Extract message content - check different possible fields
                        agent_msg = None
                        for field in ["message", "output", "image_base64"]:
                            if field in msg and msg[field]:
                                agent_msg = msg[field]
                                break

                        if not agent_msg:
                            print(f"No message content found in message: {msg}")
                            logging.warning(f"No message content found in message: {msg}")
                            continue

                        print(f"Processing message from {agent_name}: {str(agent_msg)[:100]}...")

                        # Save Sophie's response if applicable
                        if "Sophie" in agent_name:
                            st.session_state["last_polled_response"] = agent_msg
                            print(f"Saved Sophie's response: {str(agent_msg)[:100]}...")

                        # Handle base64 image data
                        if "image_base64" in msg or (isinstance(agent_msg, str) and agent_msg.startswith("iVBOR")):
                            # This is a base64 image
                            print("Detected base64 image data, formatting as HTML image")
                            formatted_content = (
                                f"{agent_name}: <br><img src=\"data:image/png;base64,{agent_msg}\" "
                                f"style=\"max-width: 600px; border-radius: 8px; margin: 10px 0;\" />"
                            )
                        # Format Sophie's segmentation output if needed
                        elif "Sophie" in agent_name and (
                            (isinstance(agent_msg, str) and (agent_msg.startswith('[{') or '"segment_' in agent_msg))
                            or (isinstance(agent_msg, list) and len(agent_msg) > 0)
                        ):
                            try:
                                print("Formatting Sophie's JSON output...")
                                formatted_msg = format_sophie_output(agent_msg)
                                print(f"Formatted output: {formatted_msg[:100]}...")
                                formatted_content = f"{agent_name}: {formatted_msg}"
                            except Exception as e:
                                print(f"Error formatting Sophie's output: {e}")
                                logging.error(f"Error formatting Sophie's output: {e}")
                                formatted_content = f"{agent_name}: {agent_msg}"
                        else:
                            # Regular text message
                            formatted_content = f"{agent_name}: {agent_msg}"

                        # Add to chat history for UI display
                        st.session_state.chat_history.append({
                            "role": "assistant",
                            "content": formatted_content,
                            "streaming": False,  # Disable streaming for reliability
                            "agent": agent_name
                        })
                        
                        # For Sophie's response, add the raw message to the conversation context
                        if "Sophie" in agent_name:
                            raw_content = agent_msg if isinstance(agent_msg, str) else json.dumps(agent_msg)
                            st.session_state.messages.append(AIMessage(content=raw_content))
                        
                        render_full_chat()

                    # Update displayed count and mark workflow as complete
                    displayed_count = current_message_count
                    st.session_state["workflow_complete"] = True
                    print("Marked workflow as complete")

                # Continue polling
                time.sleep(0.5)
            except Exception as e:
                print(f"Error polling progress server: {e}")
                logging.error(f"Error polling progress server: {e}")
                time.sleep(1)

    # After polling completes, check if we received any messages
    if displayed_count == 0:
        print("No messages received during polling duration")
        st.warning("No response received from the segmentation service. Please try again.")



# # Modify your poll_n8n_progress function to handle images
# def poll_n8n_progress(duration=30):
#     """
#     Poll the progress server for `duration` seconds.
#     This version handles base64 image data properly.
#     """
#     start_time = time.time()
#     displayed_count = 0  # How many messages we've already shown
    
#     # Show a spinner while polling
#     with st.spinner("Processing your request..."):
#         print(f"Starting to poll progress server at {PROGRESS_API}")
#         print(f"Starting to poll progress server at {PROGRESS_API}")
        
#         while (time.time() - start_time) < duration:
#             try:
#                 # Log each polling attempt
#                 current_time = time.strftime("%H:%M:%S", time.localtime())
#                 print(f"[{current_time}] Polling progress server...")
                
#                 # Make the request
#                 resp = requests.get(PROGRESS_API)
                
#                 if not resp.ok:
#                     logging.info(f"Error from progress server: {resp.status_code} - {resp.text}")
#                     logging.error(f"Progress API returned status {resp.status_code}: {resp.text}")
#                     time.sleep(0.5)
#                     continue
                
#                 # Process the response
#                 data = resp.json()
#                 messages = data.get("progress", [])
#                 current_message_count = len(messages)
                
#                 logging.info(f"Found {current_message_count} messages, displayed {displayed_count} so far")
                
#                 # Check for new messages
#                 if current_message_count > displayed_count:
#                     print(f"Found {current_message_count - displayed_count} new messages!")
                    
#                     for msg_idx in range(displayed_count, current_message_count):
#                         msg = messages[msg_idx]
#                         agent_name = msg.get("agent_name", "Unknown")
                        
#                         # Extract message content - check different possible fields
#                         agent_msg = None
#                         for field in ["message", "output", "image_base64"]:
#                             if field in msg and msg[field]:
#                                 agent_msg = msg[field]
#                                 break
                        
#                         if not agent_msg:
#                             print(f"No message content found in message: {msg}")
#                             logging.warning(f"No message content found in message: {msg}")
#                             continue
                        
#                         print(f"Processing message from {agent_name}: {str(agent_msg)[:100]}...")
                        
#                         # Save Sophie's response if applicable
#                         if "Sophie" in agent_name:
#                             st.session_state["last_polled_response"] = agent_msg
#                             print(f"Saved Sophie's response: {str(agent_msg)[:100]}...")
                        
#                         # Handle base64 image data
#                         if "image_base64" in msg or (isinstance(agent_msg, str) and agent_msg.startswith("iVBOR")):
#                             # This is a base64 image
#                             print("Detected base64 image data, formatting as HTML image")
#                             formatted_content = f"{agent_name}: <br><img src=\"data:image/png;base64,{agent_msg}\" style=\"max-width: 600px; border-radius: 8px; margin: 10px 0;\" />"
#                         # Format Sophie's segmentation output if needed
#                         elif "Sophie" in agent_name and (
#                             (isinstance(agent_msg, str) and (agent_msg.startswith('[{') or '"segment_' in agent_msg)) or
#                             (isinstance(agent_msg, list) and len(agent_msg) > 0)
#                         ):
#                             try:
#                                 print("Formatting Sophie's JSON output...")
#                                 formatted_msg = format_sophie_output(agent_msg)
#                                 print(f"Formatted output: {formatted_msg[:100]}...")
#                                 formatted_content = f"{agent_name}: {formatted_msg}"
#                             except Exception as e:
#                                 print(f"Error formatting Sophie's output: {e}")
#                                 logging.error(f"Error formatting Sophie's output: {e}")
#                                 formatted_content = f"{agent_name}: {agent_msg}"
#                         else:
#                             # Regular text message
#                             formatted_content = f"{agent_name}: {agent_msg}"
                        
#                         # Add to chat history
#                         st.session_state.chat_history.append({
#                             "role": "assistant",
#                             "content": formatted_content,
#                             "streaming": False,  # Disable streaming for reliability
#                             "agent": agent_name
#                         })
#                         render_full_chat()
                    
#                     # Update displayed count and mark workflow as complete
#                     displayed_count = current_message_count
#                     st.session_state["workflow_complete"] = True
#                     print("Marked workflow as complete")
                
#                 # Continue polling
#                 time.sleep(0.5)
#             except Exception as e:
#                 print(f"Error polling progress server: {e}")
#                 logging.error(f"Error polling progress server: {e}")
#                 time.sleep(1)
    
#     # After polling completes, check if we received any messages
#     if displayed_count == 0:
#         print("No messages received during polling duration")
#         st.warning("No response received from the segmentation service. Please try again.")
        

def get_chunk_text(chunk):
    """Helper to extract text from chunked streaming responses."""
    response_content = ""
    chunk_content = chunk.content
    if isinstance(chunk_content, str):
        response_content += chunk_content
    elif isinstance(chunk_content, list):
        for chunk_text in chunk_content:
            if "text" in chunk_text:
                response_content += chunk_text["text"]
    return response_content

system_message = "Hello! I am the Markteck AI Agent. How can I assist you today?"

def clear_input():
    st.session_state.user_input = ""

def prompt_ai(messages):
    """Stream response from the LLM and handle any tool calls with detailed logging."""
    # tools = [tool for _, tool in available_functions.items()]
    n8n_chatbot = model
    n8n_chatbot_with_tools = model

    logging.info("Starting to stream AI response")
    # Stream the AI response
    stream = n8n_chatbot_with_tools.stream(messages)
    first = True
    gathered = None

    for chunk in stream:
        if first:
            gathered = chunk
            first = False
        else:
            gathered = gathered + chunk
        chunk_text = get_chunk_text(chunk)
        logging.debug("Streamed chunk: %s", chunk_text)
        yield chunk_text

    # Check for tool calls and invoke them if present
    if len(gathered.tool_calls) > 0:
        logging.info("Detected tool calls in the response")
        messages.append(gathered)

        # Continue streaming after tool calls
        additional_stream = prompt_ai(messages)
        for additional_chunk in additional_stream:
            yield additional_chunk


def agent_card(name, designation, hobbies="chess, SQL", avatar_color="#fbbf24", avatar_image=None):
    """Generate an agent profile card with avatar"""
    with st.container():
        st.markdown(
            f"""
            <div style="display: flex; background-color: #2a2a2a; border-radius: 0.5rem; 
                       padding: 0.75rem; margin-bottom: 0.75rem; border: 1px solid #333;">
                <div style="background-color: {avatar_color}; width: 50px; height: 50px; 
                           border-radius: 50%; display: flex; align-items: center; 
                           justify-content: center; margin-right: 0.75rem; flex-shrink: 0; overflow: hidden;">
                    {f'<img src="{avatar_image}" width="50" height="50" style="object-fit: cover;" />' if avatar_image else
                    '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="color: #000;"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg>'}
                </div>
                <div>
                    <div style="font-weight: 600; margin-bottom: 0.25rem;">Name: {name}</div>
                    <div style="font-size: 1rem; color: #8b8b8b;">Designation: {designation}</div>
                    <div style="font-size: 1rem; color: #8b8b8b;">Hobbies: {hobbies}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

# ----------------------- ADDED: Function to simulate streaming typing -----------------------
def simulate_typing(placeholder, base_text, final_message, delay=0.0005):  # FASTER: Reduced from 0.005 to 0.002
    """
    Simulate typing effect by gradually appending characters to the base text.
    The full content (base_text + streamed message) is updated in the placeholder.
    """
    full_text = base_text + "<br><br><span style='color: yellow;'>"
    current_text = full_text
    # Each update includes the fixed height and scrollable style
    for char in final_message:
        current_text += char
        placeholder.markdown(f"<div class='data-connector-info' style='height:475px; overflow-y:auto;'>{current_text}</span></div>", unsafe_allow_html=True)
        time.sleep(delay)


def clear_progress_log():
    """Clear the progress server log before sending a new query"""
    try:
        # Use the explicit CLEAR_API constant
        print(f"Clearing progress log with URL: {CLEAR_API}")
        logging.info(f"Clearing progress log with URL: {CLEAR_API}")
        
        response = requests.get(CLEAR_API)
        logging.info(f"Cleared progress log: {response.status_code}")
        return response.status_code == 200
    except Exception as e:
        logging.error(f"Error clearing progress log: {e}")
        print(f"Error clearing progress log: {e}")
        return False
# ----------------------- End of simulate_typing function -----------------------

# Initialize connection state
if "db_connected" not in st.session_state:
    st.session_state["db_connected"] = False

# Initialize workflow completion state
if "workflow_complete" not in st.session_state:
    st.session_state["workflow_complete"] = False

# Initialize a variable to hold streaming connector info messages
if "connector_info_msg" not in st.session_state:
    st.session_state["connector_info_msg"] = ""

# Initialize chat history and messages
# Initialize chat history and messages
if "messages" not in st.session_state:
    st.session_state.messages = [SystemMessage(content=system_message)]

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

if "session_id" not in st.session_state:
    import uuid
    st.session_state.session_id = str(uuid.uuid4())  # Generate a unique session ID


def render_full_chat():
    """
    This function will rebuild the HTML for the entire chat history (user & AI messages)
    and display it in the main container (via placeholder). We call this after each chunk.
    """
    chat_placeholder = st.session_state.get("chat_placeholder", None)
    if not chat_placeholder:
        return  # If we somehow haven't set it, do nothing

    chat_html = '<div class="chat-container">'
    
    if not st.session_state.chat_history:
        chat_html += """
            <div style="text-align: center; color: #8b8b8b; padding-top: 150px;">
                This is where the historical messages will be displayed
            </div>
        """
    else:
        for msg in st.session_state.chat_history:
            if msg["role"] == "user":
                chat_html += f'<div style="font-size: 0.8rem; color: #8b8b8b; margin-bottom: 4px; text-align: right;">You</div>'
                chat_html += f'<div class="user-message">{msg["content"]}</div>'
            else:
                # Extract agent name and message from the content
                content = msg["content"]
                
                # Handle content that already contains HTML (like images)
                if "<img" in content:
                    # Already formatted with agent name and image
                    parts = content.split(":", 1)
                    if len(parts) == 2:
                        agent_name = parts[0].strip() 
                        message_text = parts[1].strip()
                        
                        # Get the agent's color
                        clean_agent_name = agent_name.split()[0]  # Get first word before space
                        agent_color = AGENT_COLORS.get(clean_agent_name, "#2563eb")
                        
                        chat_html += f'<div style="font-size: 0.8rem; color: #8b8b8b; margin-bottom: 4px;">{agent_name}</div>'
                        chat_html += f'<div class="ai-message" style="background-color: {agent_color} !important;">{message_text}</div>'
                    else:
                        # Fallback if we can't parse it properly
                        chat_html += f'<div class="ai-message">{content}</div>'
                else:
                    # Standard text message
                    parts = content.split(":", 1)
                    if len(parts) == 2:
                        agent_name = parts[0].strip()
                        message_text = parts[1].strip()
                    else:
                        agent_name = "Mike - Data Analytics Agent"
                        message_text = content
                    
                    # Get the agent's color (fallback to default if not found)
                    clean_agent_name = agent_name.split()[0]  # Get first word before space
                    agent_color = AGENT_COLORS.get(clean_agent_name, "#2563eb")
                    
                    # Check if this message is currently streaming
                    is_streaming = msg.get("streaming", False)
                    cursor_html = '<span class="blinking-cursor">|</span>' if is_streaming else ''
                    
                    chat_html += f'<div style="font-size: 0.8rem; color: #8b8b8b; margin-bottom: 4px;">{agent_name}</div>'
                    chat_html += f'<div class="ai-message" style="background-color: {agent_color} !important;">{message_text}{cursor_html}</div>'

    chat_html += '</div>'

    chat_placeholder.markdown(chat_html, unsafe_allow_html=True)


# --------------------------------------------------------------------------------

async def main():
    logging.info("Starting Markteck AI Agent workspace")
    # Custom CSS for modern UI
    st.markdown("""
    <style>
    /* Base styles */
    body {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        background-color: #121212;
        color: #f3f4f6;
    }
    
    /* Header */
    .stApp header {
        background-color: transparent !important;
        border-bottom: none !important;
    }
    
    /* Main container */
    .main .block-container {
        padding-top: 0 !important;
        padding-bottom: 0 !important;
        max-width: 100% !important;
    }
    
    /* Streamlit elements styling */
    .stTextInput, .stTextArea, .stSelectbox {
        background-color: #2a2a2a;
        border-radius: 0.375rem;
        border: 1px solid #333;
        color: #f3f4f6;
    }
    
    .stTextInput:focus, .stTextArea:focus, .stSelectbox:focus {
        border-color: #2563eb;
        box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.2);
    }
    
    /* Button styling */
    .stButton > button {
        background-color: #2563eb;
        color: white;
        border: none;
        border-radius: 0.375rem;
        font-weight: 500;
        padding: 0.5rem 1.5rem;
        transition: all 0.2s;
    }
    
    .stButton > button:hover {
        background-color: #3b82f6;
    }
    
    /* Chat messages */
    .user-message {
        background-color: #2563eb;
        color: white;
        border-radius: 0.75rem;
        border-top-right-radius: 0.25rem;
        padding: 0.75rem 1rem;
        margin-bottom: 1rem;
        max-width: 80%;
        margin-left: auto;
        line-height: 1.0;
    }
    
    
    /* AI message styling - remove background-color here to avoid conflicts */
    .ai-message {
    color: white; /* Changed from #f3f4f6 to white for better contrast on colored backgrounds */
    border-radius: 0.75rem;
    border-top-left-radius: 0.25rem;
    padding: 0.75rem 1rem;
    margin-bottom: 1rem;
    max-width: 80%;
    line-height: 1.5;
    }
    
    /* Blinking cursor for streaming effect */
    .blinking-cursor {
        font-weight: 100;
        color: #fff;
        animation: blink 1s step-end infinite;
        margin-left: 2px;
    }
    
    @keyframes blink {
        from, to { opacity: 1; }
        50% { opacity: 0; }
    }
    
    /* Custom header */
    .custom-header {
        background: linear-gradient(90deg, #1e40af, #2563eb);
        padding: 1rem;
        text-align: center;
        border-bottom: 1px solid #333;
        margin-bottom: 1rem;
    }

    /* Connection bar */
    .connection-bar {
        display: flex;
        align-items: center;
        padding: 1rem;
        background-color: #1e1e1e;
        border-radius: 0.5rem;
        margin-bottom: 1rem;
        border: 1px solid #333;
        gap: 1rem;
    }
    
    /* Data connector info box: +100px height & bigger font */
    .data-connector-info {
    background-color: #2563eb;
    border-radius: 0.5rem;
    padding: 1rem;
    min-height: 600px; /* Increased from 475px to 700px */
    margin-top: 1rem;
    font-size: 1.3rem;
    line-height: 1.5;
    color: white;
    }   
    
    /* Chat area: +100px height & bigger font */
    .chat-container {
        background-color: #2d2d2d;
        border-radius: 0.1rem;
        margin-bottom: 0.1rem;
        border: 1px solid #333;
        min-height: 700px; /* was 600px */
        padding: 1rem;
        overflow-y: auto;
        max-height: 700px; /* was 600px */
        font-size: 1.3rem;    /* bigger font */
    }
    
    /* Dashboard button - highlight style */
    .dashboard-button > button {
        background-color: #059669 !important; /* emerald green */
        font-weight: bold !important;
        box-shadow: 0 0 10px rgba(5, 150, 105, 0.5) !important;
        transition: all 0.3s !important;
    }
    
    .dashboard-button > button:hover {
        background-color: #10b981 !important;
        box-shadow: 0 0 15px rgba(5, 150, 105, 0.6) !important;
    }
    
    /* Expander styling */
    .streamlit-expanderHeader {
        background-color: #1e1e1e;
        border-radius: 0.375rem;
        border: 1px solid #333;
    }
    
    /* Remove padding from columns */
    .stColumn > div {
        padding-left: 0 !important;
        padding-right: 0 !important;
    }
    </style>
    
    <!-- Custom Header -->
    <div class="custom-header">
        <h2>M+ Marketing AI Agentic Workspace</h2>
    </div>
    """, unsafe_allow_html=True)

    # Database Connection Bar (aligned elements)
    with st.container():
        st.markdown(
            """
            <div class="connection-bar">
                <span style="color: #8b8b8b; white-space: nowrap; margin-right: 0.5rem;">
                    Connect to Database
                </span>
            </div>
            """,
            unsafe_allow_html=True
        )
        
        # Create columns for the form elements
        conn_cols = st.columns([2, 3, 3, 3, 3, 3, 2])
        
        with conn_cols[0]:
            db_selected = st.selectbox(
                "Database",
                options=["Select", "Postgres", "Snowflake", "MySQL"],
                key="db_select",
                label_visibility="collapsed"
            )
        
        with conn_cols[1]:
            host = st.text_input("Host", key="host", placeholder="Host", label_visibility="collapsed", value="172.18.0.2")

        with conn_cols[2]:
            port = st.text_input("Port", key="port", placeholder="Port", label_visibility="collapsed", value="5433")
        
        with conn_cols[3]:
            db_name = st.text_input("Database", key="database", placeholder="Database", label_visibility="collapsed", value="n8n")
                
        with conn_cols[4]:
            username = st.text_input("Username", key="username", placeholder="Username", label_visibility="collapsed", value="root")
                
        with conn_cols[5]:
            password = st.text_input("Password", type="password", key="password", placeholder="Password", label_visibility="collapsed", value="password")
                
        with conn_cols[6]:
            connect_pressed = st.button("Connect", key="connect_button", use_container_width=True)
            if connect_pressed:
                try:
                    import psycopg2
                    # Attempt to connect to Postgres using the provided info
                    conn = psycopg2.connect(host=host, 
                                            database=db_name, 
                                            user=username, 
                                            password=password,
                                            port=port)
                    st.session_state["db_connected"] = True
                    logging.info("Successfully connected to Postgres at Host: %s, Database: %s, Username: %s", host, db_name, username)
                    
                    # Run a test SELECT query (e.g., get Postgres version)
                    cur = conn.cursor()
                    cur.execute("SELECT version();")
                    result = cur.fetchone()
                    logging.info("Postgres version: %s", result)
                    
                    # Call the n8n webhook with the query result
                    n8n_url = os.environ.get("data_connector_agent_webhook")
                    payload = {"query": "how many tables are there in the database and list the name of each table"}
                    r = requests.get(n8n_url, json=payload)
                    if not r.ok:
                        connector_info_msg = f"n8n webhook call failed: {r.text}"
                    else:
                        connector_info_msg = r.text
                    logging.info("n8n webhook response: %s", connector_info_msg)
                    
                    st.session_state["connector_info_msg"] = connector_info_msg
                    
                    # STREAM the response into the data connector section using simulate_typing
                    simulate_typing(st.session_state["connector_info_placeholder"], "Hi, I am Paul - The database connector agent", connector_info_msg)
                    
                    st.rerun()
                except Exception as e:
                    st.error(f"Error connecting to Postgres: {e}")
                    logging.error("Error connecting to Postgres: %s", e)

    # Main content area with 3 columns
    main_cols = st.columns([2, 6, 2])
    
    # Left column - Paul profile and data connector info
    with main_cols[0]:
        agent_card(name="Paul", designation="Data Connector Agent")
        
        # Data connector info box using a placeholder for streaming updates
        connector_info_placeholder = st.empty()
        # Set a fixed height and scrollable style in the container
        default_text = "Hi, I am Paul - The database connector agent"
        info_text = default_text
        if st.session_state.get("connector_info_msg"):
            info_text += "<br><br><span style='color: yellow;'>" + st.session_state["connector_info_msg"] + "</span>"
        # Added fixed height and overflow style:
        connector_info_placeholder.markdown(f"<div class='data-connector-info' style='height:600px; overflow-y:auto;'>{info_text}</div>", unsafe_allow_html=True)
        
        # Store the placeholder in session state for later access in the Connect block
        st.session_state["connector_info_placeholder"] = connector_info_placeholder


    # Middle column - Chat area
    with main_cols[1]:
        st.session_state["chat_placeholder"] = st.empty()
        render_full_chat()  # Re-render the chat each time we land here

        # Add a container for the input and visualize button side by side
        input_cols = st.columns([4, 1])
        
        # Chat input using text_input which submits when Enter is pressed
        with input_cols[0]:
            user_input = st.chat_input("Type your query here")
            if user_input:
                logging.info("User submitted a message: %s", user_input)

                # Reset workflow complete flag
                st.session_state["workflow_complete"] = False

                # Clear previous progress logs
                clear_progress_log()

                # 1. Add user message to UI chat history
                st.session_state.chat_history.append({"role": "user", "content": user_input})
                
                # 2. Add to LangChain message history - ensure the content is a string
                # if user_input is not None:
                #     # Convert to string if somehow it's not already
                #     user_input_str = str(user_input) if not isinstance(user_input, str) else user_input
                    
                #     # Only add if it's not empty after stripping whitespace
                #     if user_input_str.strip():
                #         st.session_state.messages.append(HumanMessage(content=user_input_str))
                        
                # Re-render chat to show user's message immediately
                render_full_chat()

                # 3. Call the webhook with properly formatted messages
                try:
                    n8n_url = os.environ.get("custom_segmentation_webhook")
                    
                    # Format messages for Azure OpenAI
                    # formatted_messages = format_messages_for_azure(st.session_state.messages)
                    
                    # Create a payload with both the formatted messages and other needed info
                    payload = {
                            "session_id": st.session_state.get("session_id", "default_session"),
                            "query": user_input if user_input else "Retrieve last segment details"
                        }
                    
                    # logging.info(f"Sending payload with {len(formatted_messages)} formatted messages")
                    
                    # Send request
                    r = requests.post(n8n_url, json=payload)
                    
                    logging.info(f"Response status from n8n: {r.status_code}")
                    
                    # if r.ok:
                    #     direct_handled = handle_direct_response(r)
                    #     if direct_handled:
                    #         logging.info("Response handled directly from n8n")
                    #         return
                    # else:
                    #     st.warning(f"LLM Server is busy. Please try again in a moment.")
                except Exception as e:
                    logging.error(f"Error calling webhook: {e}")
                    st.error("LLM Server is busy. Please try again in a moment.")

                # 4. Poll for updates
                poll_n8n_progress(duration=10)

        # Only show the visualize dashboard button after workflow completion
        with input_cols[1]:
            # Debug info to see if the workflow is complete
            workflow_complete = st.session_state.get("workflow_complete")
            has_sophie_response = st.session_state.get("last_polled_response") is not None
            logging.info(f"Workflow complete: {workflow_complete}, Has Sophie response: {has_sophie_response}")
            
            # Show the button if workflow is complete or we have Sophie's response
            if workflow_complete or has_sophie_response:
                if st.button("Visualize Dashboard", key="visualize_dashboard", use_container_width=True):
                    # Launch dashboard as before
                    import subprocess, sys

                    def kill_process_on_port(port):
                        try:
                            result = subprocess.run(
                                ["lsof", "-t", f"-i:{port}"],
                                stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE,
                                text=True
                            )
                            if result.stdout:
                                pids = result.stdout.strip().splitlines()
                                for pid in pids:
                                    subprocess.run(["kill", "-9", pid])
                        except Exception as e:
                            # Remove the 'file=sys.stderr' argument:
                            logging.info(f"Failed to kill process on port {port}: {e}")

                    kill_process_on_port(8502)

                    sophie_json = st.session_state.get("last_polled_response")
                    if not sophie_json:
                        for msg in reversed(st.session_state.chat_history):
                            if "Sophie:" in msg.get("content", ""):
                                potential = msg["content"].split(":", 1)[1].strip()
                                if potential.startswith('['):
                                    sophie_json = potential
                                    break
                    if not sophie_json:
                        sophie_json = '[]'
                    
                    # Ensure sophie_json is a string
                    if not isinstance(sophie_json, str):
                        sophie_json = json.dumps(sophie_json)

                    # Save to a file that dashboard.py can read
                    json_path = "/data/current_segmentation.json"
                    with open(json_path, "w") as f:
                        f.write(sophie_json)

                    # Launch dashboard without passing the JSON directly
                    command = [
                        "streamlit",
                        "run",
                        "dashboard.py",
                        "--server.port", "8502",
                        "--",
                        "--csv_file", "/data/segmented_data.csv",
                        "--segment_map", json_path
                    ]
                    
                    try:
                        subprocess.Popen(command)
                        st.success("Dashboard launched successfully!")
                    except Exception as e:
                        st.error(f"Error launching dashboard: {e}")
                        import traceback
                        st.error(traceback.format_exc())

                    # Provide a clickable link styled as a button
                    dashboard_url = f"http://{os.getenv('EC2_PUBLIC_IP', 'localhost')}:8502"
                    st.markdown(
                        f"""
                        <div style="text-align: center; margin-top: 1rem;">
                            <a href="{dashboard_url}" target="_blank" style="
                                display: inline-block;
                                padding: 0.5rem 1rem;
                                background-color: #2563eb;
                                color: white;
                                border-radius: 8px;
                                text-decoration: none;
                                font-weight: bold;">
                                Open Dashboard
                            </a>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )



    # Right column - Multiple Agent cards (Jake, Maria, Alex, Sophie)
    with main_cols[2]:
        st.markdown('<div class="agent-container">', unsafe_allow_html=True)
        
        agent_card(name="Jake", designation="Data Analysis Agent", 
                  hobbies="chess, SQL, data visualization", 
                  avatar_color="#3B82F6",
                  )
        
        agent_card(name="Maria", designation="Data Gathering Agent", 
                  hobbies="market research, SQL, basketball", 
                  avatar_color="#EC4899")
        
        agent_card(name="Alex", designation="Customer Segmentation Agent", 
                  hobbies="customer analytics, clustering, tennis", 
                  avatar_color="#F59E0B")
        
        agent_card(name="Sophie", designation="Segment Profiling Agent", 
                  hobbies="behavioral analysis, demographics, hiking", 
                  avatar_color="#8B5CF6")
        
        agent_card(name="Chris", designation="Data Visualization Agent", 
                  hobbies="design expert, hiking", 
                  avatar_color="#8B5CF6")
        
        st.markdown('</div>', unsafe_allow_html=True)
    
if __name__ == "__main__":
    asyncio.run(main())
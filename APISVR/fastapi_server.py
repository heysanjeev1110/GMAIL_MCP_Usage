import asyncio
import logging
import sys
import os
from typing import Optional
from datetime import datetime

from fastapi.middleware.cors import CORSMiddleware

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from contextlib import asynccontextmanager

from mcp import ClientSession, StdioServerParameters, types
from mcp.client.stdio import stdio_client


# NOTE: This uses the default content specified by the user.
DEFAULT_RECIPIENT = "heysanjeev1110@gmail.com"
DEFAULT_SUBJECT = "Default Email Alert" # Updated Subject
DEFAULT_MESSAGE = """Hey Sanjeev,

It seems you have received a default email from heysanjeev1110@gmail.com, who might be dozing off or may be insane. Pls check with the mail sender and understand the reason for this default email from his end.

Regards,
Default email sender"""



# Setup logging
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    handlers=[
                        logging.FileHandler(f'fastapi_mcp_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
                        logging.StreamHandler(sys.stdout)
                    ])
logger = logging.getLogger(__name__)

# --- Pydantic Models for API Request Body ---
class EmailRequest(BaseModel):
    recipient_id: str
    subject: Optional[str] = ""
    message: Optional[str] = ""

class MathRequest(BaseModel):
    query: str

# --- Configuration (Move to environment variables for production) ---
GMAIL_SERVER_COMMAND = "python"
# NOTE: The paths for creds and token must be accessible by the FastAPI server
GMAIL_SERVER_ARGS = [
    "gmail_server.py", 
    "--creds-file-path", "client_secret_03102025.json",
    "--token-path", "token.json"
]
MAX_ITERATIONS_MATH = 3
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") # Ensure .env is loaded or key is set

# --- FastAPI Lifespan (For future state/resource management) ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: e.g., Initialize Gemini client if needed
    # from google import genai
    # app.state.gemini_client = genai.Client(api_key=GEMINI_API_KEY) 
    logger.info("FastAPI server starting up.")
    yield
    # Shutdown: e.g., Clean up resources
    logger.info("FastAPI server shutting down.")

# Create FastAPI app instance
app = FastAPI(lifespan=lifespan)

# --- CORS Configuration ---
# For Chrome extensions, we need to allow all origins since extensions don't have predictable origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],                # Allow all origins for Chrome extension compatibility
    allow_credentials=False,            # Set to False when using "*" origins
    allow_methods=["*"],                # Allow all methods (GET, POST, etc.)
    allow_headers=["*"],                # Allow all headers
)

# --- Core MCP Logic Functions (Refactored from AgenticMCPUse.py) ---

async def call_mcp_tool(tool_name: str, arguments: dict) -> str:
    """Generic function to connect to MCP server and call a tool."""
    
    server_params = StdioServerParameters(
        command=GMAIL_SERVER_COMMAND,
        args=GMAIL_SERVER_ARGS
    )
    
    logger.info(f"Attempting to connect to MCP server for tool: {tool_name}")
    
    try:
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                logger.info(f"Initialized session. Calling tool '{tool_name}'...")

                result = await session.call_tool(tool_name, arguments=arguments)
                
                if result.content and hasattr(result.content[0], 'text'):
                    response_text = result.content[0].text
                else:
                    response_text = "Tool call succeeded, but no text content returned."
                
                logger.info(f"Tool call result: {response_text}")
                return response_text
                
    except Exception as e:
        logger.error(f"Error in MCP tool call '{tool_name}': {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"MCP Server/Tool Error: {str(e)}")

async def send_email_mcp_logic(recipient: str, subject: str, message: str) -> str:
    """Logic for the standard send-email endpoint."""
    
    email_args = {
        "recipient_id": recipient,
        "subject": subject,
        "message": message
    }
    
    logger.info(f"Sending email to {recipient} with subject: {subject[:50]}...")
    
    # The MCP implementation handles subject/message extraction
    return await call_mcp_tool("send-email", arguments=email_args)

# NOTE: This uses the default content from the original AgenticMCPUse.py
DEFAULT_RECIPIENT = "heysanjeev1110@gmail.com"
DEFAULT_SUBJECT = "Default Test Email from MCP Server"
DEFAULT_MESSAGE = """Hello!

This is a test email sent by Sanjeev using a custom Gmail MCP server implementation.

The email was successfully sent through the Model Context Protocol framework, which provides a standardized interface for AI assistants to interact with Gmail.

Features demonstrated:
- MCP server-client architecture
- Authenticated Gmail API access
- Secure email transmission
- Tool-based function calls

Best regards,

Your Sanjeev Gmail MCP Client"""


# --- API Endpoints ---

@app.post("/send_email_mcp")
async def send_email_endpoint(email_data: EmailRequest):
    """API endpoint to send a user-specified email via MCP."""
    
    # Enforce character limits for safety, although client-side does this too
    subject = email_data.subject[:100]
    message = email_data.message[:300]
    
    response_text = await send_email_mcp_logic(
        email_data.recipient_id, 
        subject, 
        message
    )
    
    return {"message": response_text, "status": "success"}

@app.post("/send_default_email_mcp")
async def send_default_email_endpoint(email_data: EmailRequest):
    """API endpoint to send a default email via MCP (when content is empty)."""
    
    # Use the default recipient if the user didn't specify one or if it was the fallback
    recipient = email_data.recipient_id if email_data.recipient_id else DEFAULT_RECIPIENT
    
    logger.warning(f"Sending default email to {recipient} due to empty content.")
    
    response_text = await send_email_mcp_logic(
        recipient, 
        DEFAULT_SUBJECT, 
        DEFAULT_MESSAGE
    )
    
    return {"message": response_text, "status": "success"}

# --- Math Agent Endpoint (Refactored from main() in AgenticMCPUse.py) ---
# NOTE: This implementation is a placeholder and requires a full synchronous 
# Gemini client wrapper or a more complex async integration. 
# For simplicity, I'm providing the synchronous wrapper structure.
@app.post("/solve_math_query")
async def solve_math_query_endpoint(math_data: MathRequest):
    """API endpoint to run the math agent logic."""
    
    logger.info(f"Received math query: {math_data.query}")
    
    # The original 'main' function is complex. It must be refactored 
    # to be callable synchronously/asynchronously within FastAPI.
    # Since the original used `client.models.generate_content`, which is synchronous,
    # we'll run the core logic in a thread using `asyncio.to_thread`.
    
    try:
        # A simple placeholder response since full MCP math logic is complex
        # and involves external dependencies (Gemini)
        # In a real scenario, you'd run the iterative logic from main() here.
        
        # Example: await asyncio.to_thread(run_math_agent, math_data.query)
        
        return {"message": f"Math agent feature is under construction. Query received: {math_data.query}", "status": "pending"}

    except Exception as e:
        logger.error(f"Error in math agent execution: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Math Agent Error: {str(e)}")

# --- Run the server ---
# To run this server, save it as `fastapi_server.py` and run:
# uvicorn fastapi_server:app --reload --host 0.0.0.0 --port 8000
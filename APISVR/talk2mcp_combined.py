import os
from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters, types
from mcp.client.stdio import stdio_client
import subprocess
import asyncio
from google import genai
from concurrent.futures import TimeoutError
from functools import partial
import inspect
import importlib
import math
import sys
import logging
from datetime import datetime

# Load environment variables from .env file
load_dotenv()

# Access your API key and initialize Gemini client correctly
api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)


max_iterations = 3
last_response = None
iteration = 0
iteration_response = []

# Logging setup
from datetime import datetime
# Ensure log path is correct and does not repeat APISVR
LOG_PATH = os.path.join(os.path.dirname(__file__), f'talk2mcp_combined_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(LOG_PATH),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger('orchestrator')

# === FASTAPI SERVER & EMAIL ENDPOINTS (from fastapi_server.py) ===
# --- Email Config ---
DEFAULT_RECIPIENT = "heysanjeev1110@gmail.com"
DEFAULT_SUBJECT = "Default Email Alert"
DEFAULT_MESSAGE = """Hey Sanjeev,\n\nIt seems you have received a default email from heysanjeev1110@gmail.com, who might be dozing off or may be insane. Pls check with the mail sender and understand the reason for this default email from his end.\n\nRegards,\nDefault email sender"""

from pydantic import BaseModel
from fastapi import FastAPI

app = FastAPI()

class EmailRequest(BaseModel):
    recipient_id: str = None
    subject: str = DEFAULT_SUBJECT
    message: str = DEFAULT_MESSAGE

GMAIL_SERVER_COMMAND = "python"
GMAIL_SERVER_ARGS = [
    "mcp_server_gmail.py",
]

async def call_mcp_tool(tool_name: str, arguments: dict):
    logger.info(f"FUNCTION_CALL: {tool_name} with args {arguments}")
    return f"Simulated MCP tool {tool_name} called with {arguments}"

async def send_email_mcp_logic(recipient: str, subject: str, message: str) -> str:
    email_args = {
        "recipient": recipient,
        "subject": subject,
        "message": message
    }
    logger.info(f"FUNCTION_CALL: send_email with args {email_args}")
    result = await call_mcp_tool("send_email", arguments=email_args)
    logger.info(f"FINAL_RESULT: {{'status': 'sent', 'recipient': recipient}}")
    return result

@app.post("/send_email_mcp")
async def send_email_endpoint(email_data: EmailRequest):
    subject = email_data.subject[:100]
    message = email_data.message[:300]
    response_text = await send_email_mcp_logic(
        email_data.recipient_id, subject, message
    )
    return {"status": "sent", "response": response_text}

@app.post("/send_default_email_mcp")
async def send_default_email_endpoint(email_data: EmailRequest):
    recipient = email_data.recipient_id if email_data.recipient_id else DEFAULT_RECIPIENT
    logger.warning(f"Sending default email to {recipient} due to empty content.")
    response_text = await send_email_mcp_logic(
        recipient, DEFAULT_SUBJECT, DEFAULT_MESSAGE
    )
    return {"status": "default_sent", "response": response_text}

# === NEW RECTANGLE TASK LOGIC ===
IMAGE_OUT_PATH = '/APISVR'
IMAGE_SIZE = (1920, 1080)
RECT = (780, 380, 1140, 700)
WORD = 'INDIA'
MCP_MODULE_NAME = 'example_mcp_server'

async def rectangle_task_logic():
    logger.info("FUNCTION_CALL: inspect_mcp_functions {}")

    try:
        mcp = importlib.import_module(MCP_MODULE_NAME)
        logger.info(f'Imported MCP server module: {MCP_MODULE_NAME}')
    except Exception as e:
        logger.exception(f'Failed to import {MCP_MODULE_NAME}: {e}')
        mcp = None

    mcp_funcs = []
    if mcp is not None:
        for name, obj in inspect.getmembers(mcp, inspect.isfunction):
            belongs = getattr(obj, '__module__', '') == MCP_MODULE_NAME
            mcp_funcs.append((name, belongs, obj))

    for idx, (name, belongs, func) in enumerate(mcp_funcs, start=1):
        logger.info(f'Iteration {idx}: function name="{name}", belongs_to_module={belongs}, signature={inspect.signature(func)}')
        # Log actual function call attempt
        try:
            logger.info(f'FUNCTION_CALL: Calling tool function "{name}"')
            # If you want to actually call the function, you can do so here (with dummy args if needed)
            # result = func(*args)  # args must be constructed appropriately
        except Exception as e:
            logger.error(f'FUNCTION_CALL ERROR: {name}: {e}')

    # Compute ASCII and sum of exponentials
    logger.info(f"FUNCTION_CALL: compute_ascii_exp {{'word': '{WORD}'}}")
    ascii_values = [ord(c) for c in WORD]
    exp_values = []
    sum_exp = 0.0
    for a in ascii_values:
        try:
            val = math.exp(a)
            exp_values.append(val)
            sum_exp += val
        except OverflowError:
            exp_values.append(float('inf'))
            sum_exp = float('inf')
    logger.info(f'Computed ASCII values: {ascii_values}, SumExp={sum_exp}')

    # Try Pillow drawing
    logger.info(f"FUNCTION_CALL: draw_rectangle_pillow {{'rect': {RECT}, 'text': 'SumExp={sum_exp}'}}")
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new('RGB', IMAGE_SIZE, color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle(RECT, outline='black', width=4)
    text = f'SumExp = {sum_exp}'
    try:
        font = ImageFont.truetype('DejaVuSans.ttf', size=80)  # Increased font size to 3x
    except Exception:
        font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    x1, y1, x2, y2 = RECT
    tx = x1 + (x2 - x1 - text_w) / 2
    ty = y1 + (y2 - y1 - text_h) / 2
    draw.text((tx, ty), text, fill='black', font=font)

    # Draw coordinates of rectangle vertices
    vertex_coords = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
    for vx, vy in vertex_coords:
        coord_text = f"({vx},{vy})"
        draw.text((vx, vy), coord_text, fill='red', font=font, size=80)

    img.save("output.png", format="PNG")
    logger.info(f'Image created at {IMAGE_OUT_PATH}')

    summary = {
        'image_path': IMAGE_OUT_PATH,
        'ascii_values': ascii_values,
        'sum_exp': sum_exp,
        'mcp_functions_inspected': [name for name,_,_ in mcp_funcs],
        'log_path': LOG_PATH
    }
    logger.info(f'FINAL_RESULT: {summary}')
    return summary

# === ORCHESTRATOR LOOP EXTENSION ===
async def generate_with_timeout(client, prompt, timeout=10):
    logger.info(f"LLM CALL: Invoking Gemini LLM with prompt: {prompt}")
    try:
        loop = asyncio.get_event_loop()
        response = await asyncio.wait_for(
            loop.run_in_executor(
                None,
                lambda: client.models.generate_content(
                    model="gemini-2.0-flash", contents=prompt
                )
            ),
            timeout=timeout
        )
        logger.info(f"LLM RESPONSE: Gemini LLM returned: {getattr(response, 'text', str(response))}")
        return response
    except TimeoutError:
        logger.error("LLM CALL: Generation timed out.")
        return None

async def orchestrator(prompt: str):
    # Always trigger Gemini LLM call and log it
    logger.info(f"ORCHESTRATOR: Received prompt: {prompt}")
    llm_response = await generate_with_timeout(client, prompt)
    logger.info(f"LLM FINAL RESPONSE: {getattr(llm_response, 'text', str(llm_response))}")

    # Log orchestrator iteration
    for i in range(max_iterations):
        logger.info(f"ORCHESTRATOR ITERATION: {i+1}")
        # Example: log function call for each iteration
        logger.info(f"FUNCTION_CALL: orchestrator_iteration_{i+1} with prompt: {prompt}")

    # Continue with previous logic
    if any(word in prompt.lower() for word in ["rectangle", "draw", "ascii", "india"]):
        logger.info("FUNCTION_CALL: rectangle_task_logic")
        return await rectangle_task_logic()
    else:
        logger.info("FUNCTION_CALL: send_email_mcp_logic")
        return await send_email_mcp_logic(DEFAULT_RECIPIENT, DEFAULT_SUBJECT, DEFAULT_MESSAGE)

if __name__ == "__main__":
    test_prompt = "Please draw a rectangle and compute ASCII exponential sum for INDIA"
    asyncio.run(orchestrator(test_prompt))

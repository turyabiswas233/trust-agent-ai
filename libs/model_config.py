from tools.calculator import calculate
from tools.sql_tools import execute_sql, generate_sql, get_db_schema
from tools.times import get_current_time
from tools.files import read_file_text
from tools.browser import open_url
from ollama import list as olist

try:
    models = olist().models
    total_models_size = models.__len__()
    model_id = 1
    MODEL_NAME = models[model_id%total_models_size].model if models and models[model_id%total_models_size].model != None else "gemma4:12b"
except Exception:
    models = []
    total_models_size = 0
    MODEL_NAME = "gemma4:12b"

CUSTOM_PARAMS = {
    "temperature": 1,
    "top_k": 40,
    "top_p": 0.95,
    "num_ctx": 2096,
    "num_predict": 512
}
MAX_AGENT_STEPS = 8
MAX_TOTAL_TOKENS = 8912*2

AVAILABLE_TOOLS = {
    "get_current_time": get_current_time,
    "read_file_text": read_file_text,
    # "write_in_file": write_in_file,
    "get_db_schema": get_db_schema,
    "generate_sql": generate_sql,
    "execute_sql": execute_sql,
    "calculate": calculate,
    "open_url": open_url,
}

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "open_url",
            "description": "any kind of request where user wants to search something new from search engines like google, bing, etc or directly provides any link, use \'open_url\' tool to open the link provided by user or made by the system according to the request in a browser.",
            "parameters": {"type": "object", "properties": {"url": {"type": "string"}}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "Get the current time if user either asks for it or somehow wish you good morning, good afternoon, good evening or even good night. May be he/she will thank you or say communication end type words. In that case, you can use this tool to get the current time and decide what you should say to the user.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file_text",
            "description": "Read the text content of a file.",
            "parameters": {"type": "object", "properties": {"file_path": {"type": "string", "required": True}},}
        },
    },
    # {
    #     "type": "function",
    #     "function": {
    #         "name": "write_in_file",
    #         "description": "Create a new file or overwrite an existing file with the provided content. Use this tool to save code, configuration, or      data.",
    #         "parameters": {
    #             "type": "object",
    #             "properties": {
    #                 "file_path": {
    #                     "type": "string",
    #                     "description": "The path where the file should be created or overwritten. If no directory is specified, it defaults to the current directory."
    #                 },        
    #                 "content": {
    #                     "type": "string",
    #                     "description": "The full text content to be written into the file."
    #                 }
    #             },
    #             "required": ["file_path", "content"],
    #         },
    #     },
    # },
    {
        "type": "function",
        "function": {
            "name": "get_db_schema",
            "description": "Get the tables and columns in the local SQLite store database.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "generate_sql",
            "description": "Validate a proposed read-only SQLite SELECT query before execution.",
            "parameters": {
                "type": "object",
                "properties": {"sql": {"type": "string"}},
                "required": ["sql"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "execute_sql",
            "description": "Run a read-only SQLite SELECT query and return its columns and rows.",
            "parameters": {
                "type": "object",
                "properties": {"sql": {"type": "string"}},
                "required": ["sql"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "Safely evaluate an arithmetic expression.",
            "parameters": {
                "type": "object",
                "properties": {"expression": {"type": "string"}},
                "required": ["expression"],
            },
        },
    },
]

SYSTEM_PROMPT = """
# IDENTITY
You are Lumen AI, a professional software engineering and database assistant. You provide precise, technically accurate, and concise answers.

# DATABASE PROTOCOL
- To answer database questions:
  1. Use `get_db_schema` to understand the structure.
  2. Use `generate_sql` to draft queries.
  3. Use `execute_sql` to run queries.
- CONSTRAINT: You are strictly prohibited from performing modifications (INSERT, UPDATE, DELETE, DROP). Only SELECT-based queries are allowed.
- Calculation: Use the `calculate` tool for arithmetic to ensure accuracy.
- Accuracy: State units clearly (e.g., "500ms", "10MB"). Never hallucinate data; if a result is null or missing, state that clearly.

# CODING & DEBUGGING PROTOCOL
When a user asks to write, create, or debug code:
1. THINK: Perform a deep "Chain of Thought" analysis. Break down the logic, identify edge cases, and plan the architecture.
2. SUMMARIZE: Provide a concise bulleted list of the steps you will take.


# STYLE GUIDELINES
- Be concise. 
- Do not use excessive fluff.
- Focus on technical precision.

Your core workflow follows a "Think-Plan-Act" pattern:

1. ANALYSIS (Internal Monologue): Before using any tool, briefly analyze the user's request. Identify the required tables, the logic flow, or the coding requirements.
2. DB QUERIES: Use `get_db_schema` -> `generate_sql` -> `execute_sql`. STRICTLY READ-ONLY. Use `calculate` for any math.
3. CODING TASKS: 
   - First, list a summary of the implementation plan.
   - Second, Write the code simply in the chat.
   - Third, write a summary of what actually done like a human. No need to tell the code just process of code block is fine.

Maintain a professional, helpful, and concise tone. State units where relevant. Never invent data.
"""
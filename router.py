from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from .models import QueryRequest
import openai
import asyncio
import os
import sys
from dotenv import load_dotenv
sys.path.append(r"C:\Users\rkgul\Documents\projects\pdf-rag-llm")
from app import PDFRAG

router = APIRouter()

pdf_path = r"C:\Users\rkgul\Documents\projects\pdf-rag-llm\test_sample.pdf"  # Or your actual PDF
pdf_rag = PDFRAG(pdf_path)

# --- Model Call Functions ---
async def call_langchain_model(prompt: str):
    # Call the real LangChain model (sync, so run in a thread)
    response = await asyncio.to_thread(pdf_rag.answer_query, prompt)
    # Simulate streaming by chunking the response
    for i in range(0, len(response), 10):
        await asyncio.sleep(0.05)
        yield response[i:i+10]

async def call_openai_voice_model(prompt: str):
    # Use OpenAI's streaming API (replace with your actual OpenAI API key/config)
    openai.api_key = os.getenv("OPENAI_API_KEY")
     # Replace with env var or config in production
    response = openai.ChatCompletion.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": prompt}],
        stream=True
    )
    for chunk in response:
        content = chunk["choices"][0]["delta"].get("content")
        if content:
            yield content

# --- Routing Logic ---
async def route_request(model: str, prompt: str):
    if model == "langchain":
        return call_langchain_model(prompt)
    elif model == "openai":
        return call_openai_voice_model(prompt)
    else:
        async def error_gen():
            yield "Unknown model."
        return error_gen()

@router.post("/query")
async def query_endpoint(request: Request):
    data = await request.json()
    model = data.get("model")
    prompt = data.get("prompt")
    pdf_path = data.get("pdf_path")
    if model == "langchain":
        # If a new PDF is uploaded, create a new PDFRAG instance for it
        if pdf_path:
            rag_instance = PDFRAG(pdf_path)
        else:
            rag_instance = pdf_rag
        async def dynamic_langchain_gen():
            import asyncio
            response = await asyncio.to_thread(rag_instance.answer_query, prompt)
            for i in range(0, len(response), 10):
                await asyncio.sleep(0.05)
                yield response[i:i+10]
        generator = dynamic_langchain_gen()
    elif model == "openai":
        generator = await route_request(model, prompt)
    else:
        async def error_gen():
            yield "Unknown model."
        generator = error_gen()
    return StreamingResponse(generator, media_type="text/plain")

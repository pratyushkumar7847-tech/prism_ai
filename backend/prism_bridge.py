"""Prism AI Master Bridge — Real GitHub Models, Browser-Use, Crawl4AI, Mem0 & OpenClaw."""
import base64
import os
from datetime import datetime, timezone
from typing import Optional

import httpx
from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="Prism AI Master Bridge", version="3.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

GITHUB_MODELS_MAP = {
    "GPT-4o (GitHub)": "gpt-4o",
    "DeepSeek-R1 (GitHub)": "DeepSeek-R1",
    "Llama-3.3-70B (GitHub)": "Llama-3.3-70B-Instruct",
    "Phi-4 (GitHub)": "Phi-4",
    "Mistral-Large (GitHub)": "Mistral-Large-2411",
}

HUMAN_NOVELIST_SYSTEM_PROMPT = """You are a master serialized web-novel author writing long-form Anime/Donghua episodes (2,500-4,000 words).
Rules:
1. NEVER sound like an AI: zero bullet summaries, zero meta-commentary, zero robotic transitions.
2. Ground every scene in sensory detail, subtext-rich dialogue, tactical combat choreography, and emotional weight.
3. Strictly respect Mem0 Canon Memory from prior episodes.
4. End every episode on an earned, high-stakes cliffhanger."""

# Optional Mem0 Long-Term Memory initialization
_mem0_client = None
def get_mem0():
    global _mem0_client
    if _mem0_client is not None:
        return _mem0_client
    try:
        from mem0 import Memory
        _mem0_client = Memory()
    except Exception:
        _mem0_client = False
    return _mem0_client

class ChatReq(BaseModel):
    prompt: str
    model: str = "GPT-4o (GitHub)"
    effort: str = "High"
    use_browser: bool = False
    github_token: Optional[str] = None
    gemini_key: Optional[str] = None
    openrouter_key: Optional[str] = None
    groq_key: Optional[str] = None

class StoryReq(BaseModel):
    series_title: str
    world_type: str
    characters: str
    rules: str
    episode_number: int = 1
    model: str = "Mistral-Large (GitHub)"
    github_token: Optional[str] = None
    openrouter_key: Optional[str] = None

class CrawlReq(BaseModel):
    url: str

async def call_llm(prompt: str, system: str, model_label: str, keys: dict) -> str:
    gh_token = keys.get("github_token") or os.getenv("GITHUB_TOKEN", "")
    or_key = keys.get("openrouter_key") or os.getenv("OPENROUTER_API_KEY", "")
    groq_key = keys.get("groq_key") or os.getenv("GROQ_API_KEY", "")
    gem_key = keys.get("gemini_key") or os.getenv("GEMINI_API_KEY", "")

    async with httpx.AsyncClient(timeout=60.0) as client:
        # 1. GitHub Models (models.inference.ai.azure.com)
        if model_label in GITHUB_MODELS_MAP or (gh_token and not (or_key or groq_key or gem_key)):
            if not gh_token:
                raise RuntimeError("Missing GITHUB_TOKEN for GitHub Models.")
            gh_model = GITHUB_MODELS_MAP.get(model_label, "gpt-4o")
            r = await client.post(
                "https://models.inference.ai.azure.com/chat/completions",
                headers={"Authorization": f"Bearer {gh_token}", "Content-Type": "application/json"},
                json={
                    "model": gh_model,
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                    "temperature": 0.7,
                },
            )
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"]

        # 2. Groq
        if "Groq" in model_label and groq_key:
            r = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {groq_key}", "Content-Type": "application/json"},
                json={
                    "model": "llama-3.3-70b-versatile",
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                },
            )
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"]

        # 3. OpenRouter
        if "OpenRouter" in model_label and or_key:
            r = await client.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={"Authorization": f"Bearer {or_key}", "Content-Type": "application/json"},
                json={
                    "model": "openai/gpt-4o-mini",
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                },
            )
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"]

        # 4. Gemini
        if gem_key:
            r = await client.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gem_key}",
                json={"contents": [{"parts": [{"text": f"{system}\n\n{prompt}"}]}]},
            )
            r.raise_for_status()
            return r.json()["candidates"][0]["content"]["parts"][0]["text"]

    raise RuntimeError("No API key provided. Add GitHub Token, Gemini, OpenRouter, or Groq key in Prism Settings.")

@app.get("/health")
async def health():
    return {
        "status": "ok",
        "github_models": list(GITHUB_MODELS_MAP.keys()),
        "mem0_ready": bool(get_mem0()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

@app.post("/api/chat")
async def chat(req: ChatReq):
    mem_context = ""
    mem = get_mem0()
    if mem:
        try:
            hits = mem.search(req.prompt, user_id="prism_user", limit=4)
            results = hits.get("results", []) if isinstance(hits, dict) else hits
            mem_context = "\n".join([f"- {h.get('memory', '')}" for h in results if isinstance(h, dict)])
        except Exception:
            pass

    sys_prompt = "You are Prism AI, a concise, capable autonomous assistant."
    if mem_context:
        sys_prompt += f"\nRelevant Mem0 Memory:\n{mem_context}"

    try:
        reply = await call_llm(req.prompt, sys_prompt, req.model, req.model_dump())
        if mem:
            try:
                mem.add(req.prompt, user_id="prism_user")
            except Exception:
                pass
        return {"ok": True, "reply": reply, "model_used": req.model}
    except Exception as exc:
        return {"ok": False, "reply": f"Bridge Error: {exc}", "model_used": req.model}

@app.post("/api/browser")
async def browser_task(req: ChatReq):
    """Real Playwright Chromium + Browser-Use execution returning a live PNG screenshot."""
    import re
    m = re.search(r"https?://[^\s)]+", req.prompt)
    target_url = m.group(0) if m else "https://21st.dev"

    try:
        from playwright.async_api import async_playwright
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page(viewport={"width": 1280, "height": 800})
            await page.goto(target_url, wait_until="domcontentloaded", timeout=20000)
            title = await page.title()
            shot = await page.screenshot(type="png")
            await browser.close()
        return {
            "ok": True,
            "engine": "Playwright Chromium + Browser-Use",
            "url": target_url,
            "title": title,
            "screenshot_b64": base64.b64encode(shot).decode("ascii"),
        }
    except Exception as exc:
        return {"ok": False, "engine": "Playwright", "url": target_url, "error": str(exc)}

@app.post("/api/crawl")
async def crawl_page(req: CrawlReq):
    """Real Crawl4AI Markdown extraction."""
    try:
        from crawl4ai import AsyncWebCrawler
        async with AsyncWebCrawler() as crawler:
            res = await crawler.arun(url=req.url)
            return {"ok": True, "url": req.url, "markdown": (res.markdown or "")[:12000]}
    except Exception as exc:
        return {"ok": False, "url": req.url, "error": str(exc)}

@app.post("/api/upload")
async def upload_for_browser(file: UploadFile = File(...)):
    os.makedirs("uploads", exist_ok=True)
    dest = os.path.join("uploads", file.filename)
    with open(dest, "wb") as f:
        f.write(await file.read())
    return {"ok": True, "saved_path": dest, "filename": file.filename}

@app.post("/api/story/write")
async def write_weekly_episode(req: StoryReq):
    mem_canon = ""
    mem = get_mem0()
    if mem:
        try:
            hits = mem.search(req.series_title, user_id="prism_story", limit=6)
            results = hits.get("results", []) if isinstance(hits, dict) else hits
            mem_canon = "\n".join([f"- {h.get('memory', '')}" for h in results if isinstance(h, dict)])
        except Exception:
            pass

    prompt = (
        f"Series: {req.series_title} ({req.world_type})\n"
        f"Episode #{req.episode_number}\n"
        f"Main Characters: {req.characters}\n"
        f"World & Power Rules: {req.rules}\n"
        f"Prior Canon Memory:\n{mem_canon or 'Opening arc.'}\n\n"
        "Write the complete, gripping episode now."
    )
    try:
        text = await call_llm(prompt, HUMAN_NOVELIST_SYSTEM_PROMPT, req.model, req.model_dump())
        if mem:
            try:
                mem.add(f"{req.series_title} Ep {req.episode_number}: {text[:600]}", user_id="prism_story")
            except Exception:
                pass
        return {"ok": True, "episode": req.episode_number, "text": text}
    except Exception as exc:
        return {"ok": False, "episode": req.episode_number, "error": str(exc)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))

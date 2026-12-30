import team
from agents import agents
from media import router
from fastapi.responses import JSONResponse
import asyncio
import base64
import os
import secrets
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, SecretStr
from starlette.middleware.trustedhost import TrustedHostMiddleware

app = FastAPI(title="MeoStudio AI", version="1.0.0")
hosts=os.getenv("MEO_HOSTS","localhost,127.0.0.1,testserver").split(",")
if not team.USERS and set(hosts)-{"localhost","127.0.0.1","testserver"}:
    raise ValueError("Set MEO_USERS before enabling external hosts.")
app.middleware("http")(team.authenticate)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)
app.include_router(team.router)
COMFY = os.getenv("COMFY_URL", "http://127.0.0.1:8188").rstrip("/")
SIZES = {"1:1": (1024, 1024), "3:2": (1536, 1024), "2:3": (1024, 1536)}


@app.middleware("http")
async def local_only(request: Request, call_next):
    if request.method == "POST" and request.headers.get("x-meo") != "studio":
        return JSONResponse({"detail": "Missing studio header"}, 403)
    response = await call_next(request)
    response.headers["X-Frame-Options"] = "DENY"
    return response


class Job(BaseModel):
    prompt: str = Field(min_length=1, max_length=4000)
    ratio: Literal["1:1", "3:2", "2:3"]
    provider: Literal["local", "cloud"]
    checkpoint: str = ""
    key: SecretStr = SecretStr("")


def workflow(job):
    w, h = SIZES[job.ratio]

    def node(kind, **inputs):
        return {"class_type": kind, "inputs": inputs}

    return {
        "1": node("CheckpointLoaderSimple", ckpt_name=job.checkpoint),
        "2": node("CLIPTextEncode", text=job.prompt, clip=["1", 1]),
        "3": node("CLIPTextEncode", text="", clip=["1", 1]),
        "4": node("EmptyLatentImage", width=w, height=h, batch_size=1),
        "5": node("KSampler", model=["1", 0], positive=["2", 0], negative=["3", 0],
                  latent_image=["4", 0], seed=secrets.randbits(48), steps=25,
                  cfg=6, sampler_name="euler", scheduler="normal", denoise=1.0),
        "6": node("VAEDecode", samples=["5", 0], vae=["1", 2]),
        "7": node("SaveImage", images=["6", 0], filename_prefix="MeoStudio"),
    }


async def local_image(client, job):
    if not job.checkpoint.strip():
        raise HTTPException(400, "Enter the filename of an installed SDXL checkpoint.")
    result = await client.post(COMFY + "/prompt", json={"prompt": workflow(job)})
    uid = result.raise_for_status().json()["prompt_id"]
    while True:
        history = await client.get(f"{COMFY}/history/{uid}")
        entry = history.raise_for_status().json().get(uid)
        if entry:
            if entry.get("status", {}).get("status_str") == "error":
                raise HTTPException(502, "Workflow failed. Check the ComfyUI log.")
            image = entry["outputs"]["7"]["images"][0]
            result = await client.get(COMFY + "/view", params=image)
            return result.raise_for_status().content
        await asyncio.sleep(1)


async def cloud_image(client, job):
    key = job.key.get_secret_value().strip() or os.getenv("OPENAI_API_KEY")
    if not key:
        raise HTTPException(400, "Add an OpenAI key in settings or on the server.")
    w, h = SIZES[job.ratio]
    result = await client.post(
        "https://api.openai.com/v1/images/generations",
        headers={"Authorization": f"Bearer {key}"},
        json={"model": "gpt-image-1", "prompt": job.prompt, "size": f"{w}x{h}",
              "quality": "medium", "output_format": "png"},
    )
    return base64.b64decode(result.raise_for_status().json()["data"][0]["b64_json"])


@app.post("/generate")
async def generate(job: Job):
    if not job.prompt.strip():
        raise HTTPException(400, "Write a prompt first.")
    try:
        async with asyncio.timeout(360), httpx.AsyncClient(timeout=350, trust_env=False) as client:
            render = local_image if job.provider == "local" else cloud_image
            data = await render(client, job)
            if not data.startswith(b"\x89PNG\r\n\x1a\n"):
                raise ValueError
            return {"png": base64.b64encode(data).decode()}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502, f"Provider returned {exc.response.status_code}. Check settings and access.")
    except (TimeoutError, httpx.TimeoutException):
        raise HTTPException(504, "Timed out. Check provider history before retrying.")
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError, AttributeError):
        raise HTTPException(502, "No usable image. Check the provider connection and model.")


app.include_router(agents)
app.include_router(router)
app.mount("/", StaticFiles(directory="web", html=True))

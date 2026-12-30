"""Bounded text agents. No tools or access to project files."""

import os
from typing import Literal

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, SecretStr

agents = APIRouter()
ROLES = {
    "director": "Write a single detailed cinematic visual prompt, with framing, light and camera motion.",
    "writer": "Write a short voiceover script of at most 70 words. Return only spoken words.",
    "producer": "Design a brief for an original instrumental score. Specify mood, instruments and tempo. Do not imitate existing music.",
}


class Assignment(BaseModel):
    role: Literal["director", "writer", "producer"]
    prompt: str = Field(min_length=1, max_length=6000)
    key: SecretStr = SecretStr("")


@agents.post("/agent")
async def respond(job: Assignment):
    key = job.key.get_secret_value().strip() or os.getenv("OPENAI_API_KEY")
    if not key:
        raise HTTPException(400, "Add an OpenAI key in Settings or on the server.")
    try:
        async with httpx.AsyncClient(timeout=90, trust_env=False) as client:
            response = await client.post(
                "https://api.openai.com/v1/responses",
                headers={"Authorization": f"Bearer {key}"},
                json={
                    "model": "gpt-4.1-mini",
                    "instructions": ROLES[job.role]
                    + " Return plain text under 900 characters.",
                    "input": job.prompt,
                    "max_output_tokens": 450,
                    "store": False,
                },
            )
            output = response.raise_for_status().json()["output"]
            text = " ".join(
                part["text"]
                for item in output
                for part in item.get("content", [])
                if part["type"] == "output_text"
            ).strip()
            if text:
                return {"text": text}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            502,
            f"OpenAI returned {exc.response.status_code}. Check API access and credits.",
        )
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
        pass
    raise HTTPException(
        502, "No usable agent response. Check the provider before retrying."
    )

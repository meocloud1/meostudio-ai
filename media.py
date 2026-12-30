"""Provider adapters and local, non-destructive media exports."""

import asyncio
from functools import lru_cache
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal
from uuid import UUID

import httpx
from fastapi import APIRouter, HTTPException, Request, Response, Query
from pydantic import BaseModel, Field, SecretStr
from starlette.concurrency import run_in_threadpool

router = APIRouter()
LIMIT = 64 * 1024**2
RUNWAY = "https://api.dev.runwayml.com/v1"
ENV = {
    "video": "RUNWAYML_API_SECRET",
    "music": "ELEVENLABS_API_KEY",
    "voice": "OPENAI_API_KEY",
}


class Creation(BaseModel):
    kind: Literal["video", "music", "voice"]
    prompt: str = Field(min_length=1, max_length=4000)
    key: SecretStr = SecretStr("")
    voice: Literal["alloy", "nova", "onyx"] = "alloy"
    portrait: bool = False
    seconds: Literal[10, 20, 30] = 10


async def video(client, job, key):
    headers = {"Authorization": "Bearer " + key, "X-Runway-Version": "2024-11-06"}
    response = await client.post(
        RUNWAY + "/text_to_video",
        headers=headers,
        json={
            "model": "gen4.5",
            "promptText": job.prompt,
            "duration": 5,
            "ratio": "720:1280" if job.portrait else "1280:720",
        },
    )
    uid = UUID(response.raise_for_status().json()["id"])
    for _ in range(120):
        await asyncio.sleep(5)
        result = await client.get(f"{RUNWAY}/tasks/{uid}", headers=headers)
        task = result.raise_for_status().json()
        if task["status"] == "SUCCEEDED":
            url = httpx.URL(task["output"][0])
            if url.scheme != "https" or not url.host:
                raise ValueError
            return await client.get(url)
        if task["status"] in ("FAILED", "CANCELED", "CANCELLED"):
            raise HTTPException(
                502, "Runway did not complete the job. Check task history."
            )
    raise TimeoutError


@router.post("/create")
async def create(job: Creation):
    key = job.key.get_secret_value().strip() or os.getenv(ENV[job.kind])
    if not key:
        raise HTTPException(400, "Add the provider key in Settings or on the server.")
    if not job.prompt.strip() or (job.kind == "video" and len(job.prompt) > 1000):
        raise HTTPException(
            400, "Enter a prompt. Video prompts allow up to 1,000 characters."
        )
    try:
        async with (
            asyncio.timeout(750),
            httpx.AsyncClient(timeout=300, trust_env=False) as client,
        ):
            if job.kind == "video":
                res = await video(client, job, key)
            elif job.kind == "music":
                res = await client.post(
                    "https://api.elevenlabs.io/v1/music",
                    headers={"xi-api-key": key},
                    params={"output_format": "mp3_44100_128"},
                    json={
                        "prompt": job.prompt,
                        "music_length_ms": job.seconds * 1000,
                        "force_instrumental": True,
                    },
                )
            else:
                res = await client.post(
                    "https://api.openai.com/v1/audio/speech",
                    headers={"Authorization": "Bearer " + key},
                    json={
                        "model": "gpt-4o-mini-tts",
                        "voice": job.voice,
                        "input": job.prompt,
                        "response_format": "mp3",
                    },
                )
            data = res.raise_for_status().content
            movie = job.kind == "video"
            if (
                not data
                or len(data) > LIMIT
                or (movie and data[4:8] != b"ftyp")
                or (not movie and not data.startswith((b"ID3", b"\xff")))
            ):
                raise ValueError
            return Response(
                data,
                media_type="video/mp4" if movie else "audio/mpeg",
                headers={"Cache-Control": "no-store"},
            )
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            502,
            f"Provider returned {exc.response.status_code}. Check account access, credits and prompt.",
        )
    except (httpx.TimeoutException, TimeoutError):
        raise HTTPException(504, "Timed out. Check provider history before retrying.")
    except (ValueError, httpx.HTTPError, KeyError, IndexError, TypeError):
        raise HTTPException(
            502, "Could not retrieve valid provider media under 64 MiB."
        )


@lru_cache
def encoder():
    requested = os.getenv("MEO_ENCODER", "auto")
    for codec in ["h264_nvenc", "h264_videotoolbox", "h264_qsv", "h264_amf"]:
        if requested not in ("auto", codec):
            continue
        try:
            test = subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    "color=size=320x240",
                    "-frames:v",
                    "1",
                    "-c:v",
                    codec,
                    "-f",
                    "null",
                    "-",
                ],
                timeout=6,
                capture_output=True,
            )
            if test.returncode == 0:
                return codec
        except (OSError, subprocess.TimeoutExpired):
            continue
    return "libx264"


@router.get("/acceleration")
def acceleration():
    import shutil

    return {"encoder": encoder() if shutil.which("ffmpeg") else "FFmpeg unavailable"}


def export(data, kind, start, duration, volume, mono):
    with TemporaryDirectory() as folder:
        source = Path(folder) / "input"
        source.write_bytes(data)
        movie = kind == "video"
        output = Path(folder) / ("edit.mp4" if movie else "edit.mp3")
        args = [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-protocol_whitelist",
            "file",
            "-format_whitelist",
            "mov,mp4,m4a,3gp,3g2,mj2,mp3,wav,matroska,webm",
            "-ss",
            str(start),
            "-i",
            str(source),
            "-t",
            str(duration),
            "-map_metadata",
            "-1",
        ]
        if movie:
            args += [
                "-map",
                "0:v:0",
                "-map",
                "0:a:0?",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                "-c:a",
                "aac",
                "-vf",
                "scale=trunc(iw/2)*2:trunc(ih/2)*2" + (",hue=s=0" if mono else ""),
            ]
        else:
            args += ["-map", "0:a:0", "-c:a", "libmp3lame"]
        args += ["-af", f"volume={volume}", "-threads", "2", str(output)]
        try:
            selected = encoder() if movie else "libmp3lame"
            if movie and selected != "libx264":
                pos = args.index("libx264")
                fast = args[:pos] + [selected] + args[pos + 3 :]
                try:
                    subprocess.run(
                        fast, timeout=120, check=True, stderr=subprocess.PIPE
                    )
                except subprocess.SubprocessError:
                    selected = "libx264"
                else:
                    args = None
            if args:
                subprocess.run(
                    [args[0], "-y", *args[1:]],
                    timeout=120,
                    check=True,
                    stderr=subprocess.PIPE,
                )
        except FileNotFoundError:
            raise HTTPException(503, "Install FFmpeg and restart the studio.")
        except (subprocess.SubprocessError, OSError):
            raise HTTPException(
                422, "Cannot export this clip. Check the file, codecs and trim range."
            )
        if output.stat().st_size < 300 or output.stat().st_size > LIMIT:
            raise HTTPException(422, "Export is empty or exceeds 64 MiB.")
        return Response(
            output.read_bytes(),
            headers={"X-Meo-Encoder": selected},
            media_type="video/mp4" if movie else "audio/mpeg",
        )


@router.post("/edit")
async def edit(
    request: Request,
    kind: Literal["video", "audio"],
    start: float = Query(ge=0, le=86400),
    duration: float = Query(gt=0, le=600),
    volume: float = Query(ge=0, le=2),
    mono: bool = False,
):
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > LIMIT:
            raise HTTPException(413, "Maximum input size is 64 MiB.")
        data.extend(chunk)
    return await run_in_threadpool(export, data, kind, start, duration, volume, mono)

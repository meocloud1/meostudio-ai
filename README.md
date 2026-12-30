# MeoStudio AI · v0.2.0

Create images, short videos, instrumental tracks and voiceovers in one local workspace.
Organize them by project or import your own clips for editing.

![MeoStudio AI creation workspace](preview.png)

## Start locally

Use Python 3.11 or newer. From the project directory run

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8787
```

On Windows use `py -3 -m venv .venv` and `.venv\Scripts\Activate.ps1` for
the first two steps. Visit http://127.0.0.1:8787 and choose one provider.

### Media editor and projects

Install [FFmpeg](https://ffmpeg.org/download.html) with libx264, AAC and libmp3lame
on your PATH for editing. Check with `ffmpeg -version`. No key is needed for imports.

1. Click **+ Project** and name it. The project selector sets where new work is saved.
2. Open **Projects → Import media** and choose a trusted MP4, WebM, WAV or MP3
   up to 64 MiB. Use a browser that supports the file’s codecs.
3. Open a clip, set start and end in seconds and adjust volume from 0 to 200%.
   Video also supports black and white. **Save edited copy** renders MP4 or MP3
   locally. Preview the copy to hear or see the changes. Each export is limited to
   10 minutes, 64 MiB and two minutes of processing.
4. Download copies for backup. You can rename projects and delete custom projects
   with all their media. Existing v0.1 images appear in the default project
   when using the same browser profile and URL. Use one tab at a time.

### Cloud generation

Choose a tab under **Create**. Enter the relevant key in **Settings** or set
the environment variable before starting the server. Each service receives
the submitted text and may charge you. Keys entered in the UI expire on reload.

| Tab | Provider and key | Output |
| --- | --- | --- |
| Video | Runway Gen-4.5 · `RUNWAYML_API_SECRET` | Five-second landscape or portrait MP4 |
| Music | ElevenLabs Music · `ELEVENLABS_API_KEY` | Original instrumental MP3, 10, 20 or 30 seconds |
| Voice | OpenAI gpt-4o-mini-tts · `OPENAI_API_KEY` | MP3 narration with Alloy, Nova or Onyx |

Use original prompts and scripts you have rights to. Disclose synthetic narration
to listeners. Check provider terms for usage rights and plan eligibility.
Keep the tab open until generation finishes. Check provider history before
retrying a timeout as a job may still complete.

### Local image generation

Start [ComfyUI](https://github.com/Comfy-Org/ComfyUI) on port 8188.
Install an SDXL base checkpoint with bundled CLIP and VAE under
`ComfyUI/models/checkpoints`. Restart ComfyUI and enter the exact filename
in Settings. For another trusted server set COMFY_URL before starting MeoStudio.
The built-in workflow uses Euler, 25 steps, CFG 6 and a random seed.
Models and GPU runtime are separate downloads with their own terms.

### OpenAI images

Select OpenAI in the editor. Enter your own API key in Settings or set
OPENAI_API_KEY in the server environment before launch. Each generation
sends your prompt to OpenAI and may incur charges. Requires access to
gpt-image-1. The tab keeps the entered key in memory until reload.

## Storage and privacy

Keep the server on loopback. There is no user authentication. Project media
and prompts are stored in IndexedDB for the current browser profile and origin.
Download important images before clearing site data. Gallery deletion does
not remove ComfyUI output files or provider records. Image requests time out after
six minutes and queued jobs may still complete. Check the provider before retrying.

## Development

FastAPI serves the HTML, CSS and JavaScript in web/ and handles provider requests
in app.py and media.py. Run `python -m unittest -v` for mocked provider, validation and FFmpeg tests.
Contributions are welcome. Include tests for provider changes and omit keys,
personal images and model weights from commits.

Licensed under [Apache 2.0](LICENSE).

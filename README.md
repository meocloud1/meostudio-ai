# MeoStudio AI · v0.1.0

A local, single-user image studio. Write a prompt or edit an illustrated preset,
choose a square, landscape or portrait format, and generate one PNG at a time.
Open a gallery image to download it, reuse the text and aspect ratio, or delete it.

![Image studio with three illustrated prompt ideas](preview.png)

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

### Local generation

Start [ComfyUI](https://github.com/Comfy-Org/ComfyUI) on port 8188.
Install an SDXL base checkpoint with bundled CLIP and VAE under
`ComfyUI/models/checkpoints`. Restart ComfyUI and enter the exact filename
in Settings. For another trusted server set COMFY_URL before starting MeoStudio.
The built-in workflow uses Euler, 25 steps, CFG 6 and a random seed.
Models and GPU runtime are separate downloads with their own terms.

### OpenAI

Select OpenAI in the editor. Enter your own API key in Settings or set
OPENAI_API_KEY in the server environment before launch. Each generation
sends your prompt to OpenAI and may incur charges. Requires access to
gpt-image-1. The tab keeps the entered key in memory until reload.

## Storage and privacy

Keep the server on loopback. There is no user authentication. Gallery images
and prompts are stored in IndexedDB for the current browser profile and origin.
Download important images before clearing site data. Gallery deletion does
not remove ComfyUI output files or provider records. Requests time out after
six minutes and queued jobs may still complete. Check the provider before retrying.

## Development

FastAPI serves the HTML, CSS and JavaScript in web/ and handles provider requests
in app.py. Run `python -m unittest -v` for mocked provider and validation tests.
Contributions are welcome. Include tests for provider changes and omit keys,
personal images and model weights from commits.

Licensed under [Apache 2.0](LICENSE).

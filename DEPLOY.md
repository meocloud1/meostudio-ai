# Running MeoStudio 1.0

## Personal desktop

Use a writable checkout and Python 3.11–3.13 with venv and pip. Run the matching
launcher from the extracted release directory. The scripts create a virtual
environment, install Playwright Chromium and start the same Python app on loopback.
An internet connection is needed for setup. Run as a regular desktop user.

| Platform | Launcher |
| --- | --- |
| Windows | Double-click MeoStudio.cmd with the Python launcher installed |
| macOS | Run `sh MeoStudio.command` in Terminal |
| Linux | Run `sh MeoStudio.command` in a graphical session |

After setup, launch directly with `.venv/bin/python desktop.py` or
`.venv\Scripts\python.exe desktop.py`. On Linux install missing browser libraries
using the distribution packages listed by Playwright. Set MEO_CHROMIUM to an
existing Chromium executable if needed. The window uses its own profile in
`~/.meostudio/browser`. Downloads go to `~/Downloads/MeoStudio`.
Closing the window stops the embedded server. Keep port 8787 available or set
MEO_PORT. Changing ports or profiles changes the storage origin. Download previous
project files and export workflows from the old browser before switching.
These launchers run from source. For shared servers use the HTTPS web UI below.

## Local GPU acceleration

Install current GPU drivers and a build of FFmpeg supporting your hardware.
On first use the server tests actual H.264 encoding in this order

1. NVIDIA NVENC (`h264_nvenc`)
2. Apple VideoToolbox (`h264_videotoolbox`)
3. Intel Quick Sync (`h264_qsv`)
4. AMD AMF (`h264_amf`)

Set MEO_ENCODER to a listed name to try just that encoder, or libx264 for CPU.
Restart after changing drivers or settings. Open Settings to see the selection.
Failed hardware encodes retry with libx264. Edited copies show the actual encoder.
This accelerates video encoding. Filters still use the CPU. Local image inference
uses the GPU configuration of your separate ComfyUI server. Cloud calls run remotely.

## Self-host a trusted team

Use Docker Engine with Compose v2. From the repository root, create a private
.env file using the following shell commands. This generates two random passwords.
Store them in a password manager and distribute each only to its intended member.

```sh
umask 077
python3 - <<'PY'
import secrets, json
with open(".env", "x") as f:
    users = {name: secrets.token_urlsafe(24) for name in ("alice", "bob")}
    print("MEO_USERS='" + json.dumps(users) + "'", file=f)
PY
docker compose up --build -d
docker compose ps
```

Open http://127.0.0.1:8787 on the host and use the browser login prompt.
For remote access add `MEO_HOSTS=localhost,127.0.0.1,studio.example.org`
to .env with your real hostname and recreate the service. Put a TLS reverse
proxy on the same host. For example, a Caddy site with working DNS can use

```
studio.example.org {
    reverse_proxy 127.0.0.1:8787
}
```

Restrict access to a trusted network. Never send Basic credentials over plain
HTTP outside loopback. Use distinct ASCII passwords of 16+ characters. Rotate
or revoke accounts by editing MEO_USERS then running `docker compose up -d --force-recreate`.
The browser caches credentials. Use separate profiles on shared devices and close
the private session to sign out. Protect .env and Docker administrator access.
The standalone Python server has no authentication unless MEO_USERS is set.
Keep it bound to loopback. Do not expose a bare container without accounts.

The Compose service defaults to CPU on machines without GPU passthrough.
For NVIDIA with Container Toolkit and compatible FFmpeg, add `gpus: all`
under the studio service and `NVIDIA_DRIVER_CAPABILITIES: compute,video,utility`
under environment. Verify in Settings. For ComfyUI use COMFY_URL pointing to
a trusted address reachable from the container. Keep ComfyUI behind a firewall.
The default Compose file does not inject provider keys. Server-side keys, if
added, can be used by every team member.

## Share and review

![Team workspace showing the shared version and discussion](collaboration.png)

Under **Workflows → Team**, choose **Share as new**. Everyone on this server can
read and edit every shared workflow. Select a workflow to review comments, then
**Load selected** to replace the current local graph. Install missing plugins first.
Edit the graph, reopen Team and use **Update** for the loaded workflow.
Refresh to see other people's changes. After reloading the tab, load a shared
workflow again to link it. Conflicting edits are rejected. Export your draft
or share a new copy before loading a newer revision.

Sharing sends instructions, step types and links. Do not put secrets in prompts
or comments. Generated media, provider settings and local projects do not sync.
Only the latest shared graph and its discussion persist. SQLite lives in the
team volume at /data/team.db. For a consistent backup stop the service, run
`docker compose cp studio:/data/team.db ./team-backup.db` after first use,
then restart with `docker compose start`. Protect backups as private data.

### Builds behind a TLS proxy

If the build needs your organization's trusted CA bundle for PyPI, pass the full
PEM bundle as an optional BuildKit secret. The bundle is only mounted during pip
installation. For example, add a compose.override.yaml file containing

```yaml
services:
  studio:
    build:
      secrets: [pip_ca]
secrets:
  pip_ca:
    file: /etc/ssl/certs/ca-certificates.crt
```

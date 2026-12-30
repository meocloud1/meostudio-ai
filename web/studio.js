const $ = (id) => document.getElementById(id);
const examples = [
  [
    "Violet horizon",
    "A giant lavender planet over layers of jagged indigo mountains, tiny stars, atmospheric haze, cinematic science fiction poster",
    "#302165",
    "#fa8db3",
    "#fff0d6",
  ],
  [
    "Solar drift",
    "A white sun setting over sweeping terracotta dunes, burnt orange sky and long shadows, minimalist travel print",
    "#b64236",
    "#ffca73",
    "#ffedac",
  ],
  [
    "Polar night",
    "A crescent moon above a frozen turquoise alpine valley, endless starfield, teal twilight, grainy film photograph",
    "#082141",
    "#66f4ce",
    "#ddffff",
  ],
];
// Original canvas illustrations for the prompt presets.
examples.forEach(([title, prompt, top, base, sun], i) => {
  const tile = document.createElement("button"),
    canvas = document.createElement("canvas");
  canvas.width = 900;
  canvas.height = 608;
  const c = canvas.getContext("2d"),
    sky = c.createLinearGradient(0, 0, 0, 450);
  sky.addColorStop(0, top);
  sky.addColorStop(1, base);
  c.fillStyle = sky;
  c.fillRect(0, 0, 900, 608);
  c.fillStyle = sun;
  if (i !== 1)
    for (let n = 0; n < 600; n++)
      c.fillRect(Math.random() * 900, Math.random() * 380, 2, 2);
  const x = [590, 330, 470][i],
    r = [147, 94, 65][i];
  c.beginPath();
  c.arc(x, 215, r, 0, 7);
  c.fill();
  if (i === 2) {
    c.fillStyle = sky;
    c.beginPath();
    c.arc(x + 24, 190, r, 0, 7);
    c.fill();
  }
  for (let j = 0; j < 7; j++) {
    c.beginPath();
    c.moveTo(0, 608);
    for (let a = 0; a <= 900; a++) {
      let y = 306 + j * 43 + 60 * Math.sin(a * 0.008 + j * 4);
      if (i !== 1)
        for (let k = 1; k < 100; k *= 2)
          y += (42 / k) * Math.sin(a * k * 0.025 + j * k);
      c.lineTo(a, y);
    }
    c.lineTo(900, 608);
    c.fillStyle = ["#140d39", "#551523", "#031833"][i];
    c.globalAlpha = 0.23 + j * 0.115;
    c.fill();
  }
  const label = document.createElement("span");
  label.textContent = title + "   →";
  tile.className = "card";
  tile.append(canvas, label);
  tile.onclick = () => {
    $("idea").value = prompt;
    $("idea").focus();
  };
  $("examples").append(tile);
});
const db = new Promise((resolve, reject) => {
  const req = indexedDB.open("meostudio", 1);
  req.onupgradeneeded = () =>
    req.result.createObjectStore("images", { autoIncrement: true });
  req.onsuccess = () => resolve(req.result);
  req.onerror = () => reject(req.error);
});
async function store(action) {
  const tx = (await db).transaction("images", "readwrite");
  const req = action(tx.objectStore("images"));
  return new Promise((resolve, reject) => {
    tx.oncomplete = () => resolve(req.result);
    tx.onabort = () => reject(tx.error);
  });
}
const projects = JSON.parse(
  localStorage.meoProjects || '{"home":"My project"}',
);
let current =
  localStorage.meoCurrent in projects ? localStorage.meoCurrent : "home";
let mode = "image",
  revision = 0,
  busy = false;
const drafts = {};
function projectList() {
  window.dispatchEvent(new Event("projectChanged"));
  localStorage.meoProjects = JSON.stringify(projects);
  localStorage.meoCurrent = current;
  $("project").replaceChildren(
    ...Object.entries(projects).map(([id, name]) => new Option(name, id)),
  );
  $("project").value = current;
  $("drop").disabled = current === "home" || busy;
  $("result").replaceChildren();
  gallery();
}
$("project").onchange = (e) => {
  current = e.target.value;
  projectList();
};
function nameProject(create) {
  const title = prompt("Project name", create ? "" : projects[current])?.trim();
  if (!title) return;
  if (create) current = crypto.randomUUID();
  projects[current] = title.slice(0, 80);
  projectList();
}
$("add").onclick = () => nameProject(true);
$("rename").onclick = () => nameProject(false);
$("drop").onclick = async () => {
  const id = current;
  if (
    id === "home" ||
    busy ||
    !confirm("Delete this project and all its media?")
  )
    return;
  await store((s) => {
    const cursor = s.openCursor();
    cursor.onsuccess = () => {
      const row = cursor.result;
      if (row) {
        if (row.value.project === id) row.delete();
        row.continue();
      }
    };
    return cursor;
  });
  localStorage.removeItem("flow:" + id);
  delete projects[id];
  current = "home";
  projectList();
};
for (const name of ["studio", "library", "flows"])
  $(name).onclick = () => {
    $("editor").hidden = name !== "studio";
    $("collection").hidden = name !== "library";
    $("automation").hidden = name !== "flows";
    for (const key of ["studio", "library", "flows"])
      $(key).classList.toggle("active", key === name);
    if (name === "library") gallery();
  };
$("settings").onclick = () => $("config").showModal();
$("model").value = localStorage.checkpoint || "sd_xl_base_1.0.safetensors";
$("done").onclick = () => {
  localStorage.checkpoint = $("model").value;
  $("config").close();
};
const hints = {
  video: "Runway Gen-4.5 · Describe the scene and camera movement",
  music: "ElevenLabs Music · Describe an original instrumental",
  voice:
    "OpenAI speech · Enter your script and disclose AI narration to listeners",
};
function selectMode(next) {
  drafts[mode] = $("idea").value;
  mode = next;
  document
    .querySelectorAll("[data-mode]")
    .forEach((b) => b.classList.toggle("active", b.dataset.mode === mode));
  for (const id of ["provider", "ratio", "ideas", "examples"])
    $(id).hidden = mode !== "image";
  $("orientation").hidden = mode !== "video";
  $("seconds").hidden = mode !== "music";
  $("voice").hidden = mode !== "voice";
  $("idea").value = drafts[mode] || "";
  $("idea").maxLength = mode === "video" ? 1000 : 4000;
  $("idea").placeholder =
    hints[mode] || "Describe a scene, style, lighting, and mood…";
  $("idea").setAttribute("aria-label", mode + " prompt");
  $("hint").textContent =
    mode === "image" && $("provider").value === "local"
      ? "Local generation · Set your ComfyUI checkpoint in Settings."
      : (hints[mode] || "OpenAI image generation") +
        " · Sends text to provider. Charges apply.";
  $("result").replaceChildren();
}
document
  .querySelectorAll("[data-mode]")
  .forEach((b) => (b.onclick = () => selectMode(b.dataset.mode)));
$("provider").onchange = () => selectMode(mode);
function card(item, id) {
  const button = document.createElement("button");
  button.className = "card";
  if (item.url) {
    const img = new Image();
    img.src = item.url;
    img.alt = item.prompt;
    button.append(img);
  } else {
    const label = document.createElement("div");
    label.className = "clip";
    label.textContent = {
      video: "▷ Video",
      music: "♫ Music",
      voice: "◖ Voice",
      audio: "♫ Audio",
    }[item.kind];
    const title = document.createElement("footer");
    title.textContent = item.prompt;
    button.append(label, title);
  }
  button.onclick = () => view(item, id);
  return button;
}
async function gallery() {
  const pass = ++revision;
  try {
    const rows = [];
    await store((s) => {
      const cursor = s.openCursor(null, "prev");
      cursor.onsuccess = () => {
        const row = cursor.result;
        if (row) {
          if ((row.value.project || "home") === current)
            rows.push(card(row.value, row.key));
          row.continue();
        }
      };
      return cursor;
    });
    if (pass === revision)
      $("images").replaceChildren(
        ...(rows.length ? rows : ["Generate or import media to get started."]),
      );
  } catch {
    $("images").textContent = "Browser storage unavailable.";
  }
}
async function saveItem(item) {
  let id;
  try {
    id = await store((s) => s.add(item));
  } catch {
    $("status").textContent = "Storage unavailable. Download this result now.";
    view(item);
    return;
  }
  if (item.project === current) {
    $("result").replaceChildren(card(item, id));
    await gallery();
  } else $("status").textContent = "Saved to " + projects[item.project];
  return id;
}
let objectURL;
$("close").onclick = () => $("viewer").close();
$("viewer").onclose = () => {
  $("player").replaceChildren();
  if (objectURL) URL.revokeObjectURL(objectURL);
};
function view(item, id) {
  const kind = item.kind || "image",
    movie = kind === "video";
  const player = document.createElement(
    item.url ? "img" : movie ? "video" : "audio",
  );
  player.controls = true;
  if (objectURL) URL.revokeObjectURL(objectURL);
  const url = item.url || (objectURL = URL.createObjectURL(item.blob));
  $("player").replaceChildren(player);
  $("caption").textContent = item.prompt;
  $("save").href = url;
  $("save").download =
    "meostudio." +
    (item.url ? "png" : item.blob.type.split("/")[1].replace("mpeg", "mp3"));
  $("remove").hidden = !id;
  $("remove").onclick = async () => {
    if (!confirm("Delete this item?")) return;
    await store((s) => s.delete(id));
    $("result").replaceChildren();
    $("viewer").close();
    gallery();
  };
  $("reuse").hidden = !!item.imported;
  $("reuse").onclick = () => {
    selectMode(kind);
    $("idea").value = item.prompt;
    if (item.ratio) $("ratio").value = item.ratio;
    $("viewer").close();
    $("studio").click();
    $("idea").focus();
  };
  $("trim").hidden = !!item.url;
  $("filter").hidden = !movie;
  $("start").value = 0;
  $("gain").value = 100;
  $("mono").checked = false;
  $("end").value = "";
  $("feedback").textContent = item.encoder
    ? "Encoded with " + item.encoder
    : "";
  player.onloadedmetadata = () => {
    if (player.isConnected)
      $("end").value = Math.min(600, player.duration).toFixed(3);
  };
  $("start").onchange = () => (player.currentTime = Number($("start").value));
  player.src = url;
  $("trim").onsubmit = async (e) => {
    e.preventDefault();
    const start = Number($("start").value),
      end = Number($("end").value);
    if (end <= start || end > player.duration + 0.01 || end - start > 600) {
      $("feedback").textContent = "Select a valid range up to 600 seconds.";
      return;
    }
    const params = new URLSearchParams({
      start,
      duration: end - start,
      kind: movie ? "video" : "audio",
      volume: $("gain").value / 100,
      mono: $("mono").checked,
    });
    const destination = current;
    $("export").disabled = true;
    $("feedback").textContent = "Exporting…";
    try {
      const resp = await post("/edit?" + params, item.blob);
      if (!(destination in projects)) return;
      const copy = {
        ...item,
        encoder: resp.headers.get("X-Meo-Encoder"),
        blob: await resp.blob(),
        prompt: item.prompt + " · Edit",
        project: destination,
        imported: true,
      };
      const key = await saveItem(copy);
      if (key && player.isConnected) view(copy, key);
    } catch (err) {
      $("feedback").textContent = err.message;
    } finally {
      $("export").disabled = false;
    }
  };
  $("viewer").showModal();
}
$("import").onclick = () => $("file").click();
$("file").onchange = async (e) => {
  const blob = e.target.files[0];
  e.target.value = "";
  if (!blob) return;
  if (
    blob.size > 64 * 1024 ** 2 ||
    !/[.](mp4|webm|mp3|wav)$/i.test(blob.name)
  ) {
    alert("Choose MP4, WebM, MP3 or WAV up to 64 MiB.");
    return;
  }
  const item = {
    blob,
    kind: /[.](mp4|webm)$/i.test(blob.name) ? "video" : "audio",
    project: current,
    prompt: blob.name,
    imported: true,
  };
  const id = await saveItem(item);
  if (id) view(item, id);
};
async function post(path, body) {
  const headers = { "X-Meo": "studio" };
  if (!(body instanceof Blob)) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(body);
  }
  const res = await fetch(path, { method: "POST", headers, body });
  if (!res.ok) {
    const data = await res.json();
    throw Error(
      typeof data.detail === "string" ? data.detail : "Check your inputs.",
    );
  }
  return res;
}
document.querySelector("#editor form").onsubmit = async (e) => {
  e.preventDefault();
  if (busy) return;
  const kind = mode,
    project = current,
    prompt = $("idea").value.trim(),
    ratio = $("ratio").value,
    provider = $("provider").value;
  busy = $("run").disabled = $("drop").disabled = true;
  $("run").textContent = "Generating…";
  $("status").textContent = "";
  $("result").replaceChildren();
  try {
    await renderMedia(kind, prompt, project, ratio, provider);
  } catch (err) {
    $("result").textContent = err.message;
  } finally {
    busy = $("run").disabled = false;
    $("drop").disabled = current === "home";
    $("run").textContent = "✦  Generate";
  }
};
selectMode("image");
projectList();
async function renderMedia(kind, prompt, project, ratio, provider) {
  const job =
    kind === "image"
      ? {
          prompt,
          ratio,
          provider,
          ...(provider === "local"
            ? { checkpoint: $("model").value.trim() }
            : { key: $("token").value }),
        }
      : {
          kind,
          prompt,
          key: $({ video: "runway", music: "eleven", voice: "token" }[kind])
            .value,
          seconds: Number($("seconds").value),
          portrait: $("orientation").selectedIndex === 1,
          voice: $("voice").value,
        };
  const res = await post(kind === "image" ? "/generate" : "/create", job);
  const media =
    kind === "image"
      ? { url: "data:image/png;base64," + (await res.json()).png, ratio }
      : { blob: await res.blob() };
  return await saveItem({ project, kind, prompt, ...media });
}
$("settings").addEventListener("click", async () => {
  try {
    const { encoder } = await (await fetch("/acceleration")).json();
    $("gpu").textContent =
      "Video export · " + (encoder === "libx264" ? "CPU (libx264)" : encoder);
  } catch {
    $("gpu").textContent = "Cannot check encoder";
  }
});

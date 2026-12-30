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
  label.textContent = title + "   ↗";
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
function card(item, id) {
  const button = document.createElement("button"),
    img = new Image();
  img.src = item.url;
  img.alt = item.prompt;
  button.className = "card";
  button.append(img);
  button.onclick = () => {
    $("full").src = $("save").href = item.url;
    $("caption").textContent = item.prompt;
    $("reuse").onclick = () => {
      $("idea").value = item.prompt;
      $("ratio").value = item.ratio;
      $("viewer").close();
      $("studio").click();
      $("idea").focus();
    };
    $("remove").hidden = !id;
    $("remove").onclick = async () => {
      if (!confirm("Delete this image from the gallery?")) return;
      await store((s) => s.delete(id));
      $("result").replaceChildren();
      $("viewer").close();
      await gallery();
    };
    $("viewer").showModal();
  };
  return button;
}
async function gallery() {
  const grid = $("images");
  grid.replaceChildren();
  try {
    const keys = await store((s) => s.getAllKeys());
    if (!keys.length)
      grid.textContent = "Your generated images will appear here.";
    const cards = await Promise.all(
      keys.reverse().map(async (id) => card(await store((s) => s.get(id)), id)),
    );
    if (keys.length) grid.replaceChildren(...cards);
  } catch {
    grid.textContent = "Browser storage unavailable.";
  }
}
for (const name of ["studio", "library"])
  $(name).onclick = () => {
    $("editor").hidden = name !== "studio";
    $("collection").hidden = name === "studio";
    for (const key of ["studio", "library"])
      $(key).classList.toggle("active", key === name);
    if (name === "library") gallery();
  };
$("settings").onclick = () => $("config").showModal();
$("model").value = localStorage.checkpoint || "sd_xl_base_1.0.safetensors";
$("done").onclick = () => {
  localStorage.checkpoint = $("model").value;
  $("config").close();
};
$("close").onclick = () => $("viewer").close();
$("provider").onchange = () =>
  ($("hint").textContent =
    $("provider").value === "local"
      ? "Local generation · Set your ComfyUI checkpoint in Settings."
      : "Your prompt goes to OpenAI. API charges apply.");
$("provider").onchange();
document.querySelector("form").onsubmit = async (e) => {
  e.preventDefault();
  const provider = $("provider").value,
    prompt = $("idea").value.trim(),
    ratio = $("ratio").value;
  const job = { provider, prompt, ratio };
  if (provider === "cloud") job.key = $("token").value;
  else job.checkpoint = $("model").value.trim();
  $("run").disabled = true;
  $("run").textContent = "Generating…";
  $("status").textContent = "";
  $("result").replaceChildren();
  try {
    const res = await fetch("/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Meo": "studio" },
      body: JSON.stringify(job),
    });
    const data = await res.json();
    if (!res.ok)
      throw Error(
        typeof data.detail === "string"
          ? data.detail
          : "Check your prompt and settings.",
      );
    const item = { prompt, ratio, url: "data:image/png;base64," + data.png };
    let id;
    try {
      id = await store((s) => s.add(item));
    } catch {
      $("status").textContent =
        "Storage full or unavailable. Download this image now.";
    }
    $("result").append(card(item, id));
    if (!$("collection").hidden) await gallery();
  } catch (err) {
    $("result").textContent = err.message;
  } finally {
    $("run").disabled = false;
    $("run").textContent = "✦  Generate";
  }
};

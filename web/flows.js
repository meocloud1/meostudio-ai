(async function () {
  const { plugins, templates } = await (await fetch("/catalog.json")).json();
  const installed = new Set(JSON.parse(localStorage.flowPlugins || "[]"));
  const agents = ["director", "writer", "producer"];
  const media = ["video", "music", "voice", "local", "cloud"];
  const names = new Map(
    Object.entries({
      brief: "Brief",
      text: "Add direction",
      director: "Director agent",
      writer: "Writer agent",
      producer: "Producer agent",
      local: "ComfyUI image",
      cloud: "OpenAI image",
      video: "Runway video",
      music: "ElevenLabs music",
      voice: "OpenAI voice",
    }),
  );
  for (const p of plugins) names.set(p.id, p.name);
  const plugin = (t) => plugins.find((p) => p.id === t);
  const el = (tag, text) => {
    const e = document.createElement(tag);
    if (text) e.textContent = text;
    return e;
  };
  const note = (text) => ($("notice").textContent = text);
  let nodes,
    running = false;
  function validate(list) {
    if (
      !Array.isArray(list) ||
      !list.length ||
      list.length > 16 ||
      list[0]?.type !== "brief"
    )
      throw Error("Use a brief followed by up to 15 steps.");
    return list.map(({ type, from, text = "" }, i) => {
      if (
        !names.has(type) ||
        typeof text !== "string" ||
        text.length > 2000 ||
        (i &&
          (type === "brief" ||
            !Number.isInteger(from) ||
            from < 0 ||
            from >= i ||
            media.includes(list[from].type)))
      )
        throw Error("Invalid step or input at " + (i + 1));
      if (plugin(type) && !installed.has(type))
        throw Error(
          "Install " + names.get(type) + " from the marketplace first.",
        );
      return { type, from: i ? from : undefined, text };
    });
  }
  function persist() {
    try {
      localStorage.setItem("flow:" + current, JSON.stringify(nodes));
      note("Saved in this project · Connect steps using their input menus.");
    } catch {
      note("Storage full. Export this workflow before leaving.");
    }
    $("log").replaceChildren();
  }
  function change(list) {
    try {
      nodes = validate(list);
      persist();
      draw();
    } catch (e) {
      note(e.message);
    }
  }
  function restore() {
    const saved = localStorage.getItem("flow:" + current);
    try {
      nodes = validate(saved ? JSON.parse(saved) : templates[0].nodes);
      note(
        "One autosaved workflow per project · Export a copy before switching templates.",
      );
    } catch {
      nodes = validate(templates[0].nodes);
      note("Could not open saved workflow. Showing starter steps.");
    }
    $("log").replaceChildren();
    draw();
  }
  function draw() {
    const canvas = $("canvas");
    canvas.replaceChildren();
    const levels = [],
      counts = [];
    nodes.forEach(({ type, from, text }, i) => {
      const level = i ? levels[from] + 1 : 0;
      levels.push(level);
      const row = counts[level] || 0;
      counts[level] = row + 1;
      const box = el("article");
      box.style.left = 32 + level * 308 + "px";
      box.style.top = 32 + row * 216 + "px";
      box.className = agents.includes(type)
        ? "agent"
        : media.includes(type)
          ? "output"
          : "input";
      const head = el("strong", i + 1 + " · " + names.get(type));
      box.append(head);
      if (i) {
        const remove = el("button", "×");
        remove.title = "Remove step";
        remove.onclick = () => {
          if (nodes.some((n) => n.from === i))
            return note("Reconnect or remove dependent steps first.");
          change(
            nodes
              .filter((_, k) => k !== i)
              .map((n) => (n.from > i ? { ...n, from: n.from - 1 } : n)),
          );
        };
        head.append(remove);
        const select = el("select");
        select.setAttribute("aria-label", "Input for step " + (i + 1));
        nodes.slice(0, i).forEach((n, k) => {
          if (!media.includes(n.type))
            select.add(
              new Option("From " + (k + 1) + " · " + names.get(n.type), k),
            );
        });
        select.value = from;
        select.onchange = () => {
          nodes[i].from = Number(select.value);
          persist();
          draw();
        };
        box.append(select);
      }
      const input = el("textarea");
      input.value = text;
      input.maxLength = 2000;
      input.placeholder = plugin(type)?.suffix || "Optional instructions…";
      input.setAttribute("aria-label", "Step " + (i + 1) + " instructions");
      input.oninput = () => {
        nodes[i].text = input.value;
        persist();
      };
      box.append(input);
      canvas.append(box);
    });
    const width = levels.reduce((a, b) => Math.max(a, b), 0) * 308 + 318,
      height = Math.max(...counts) * 216 + 42;
    canvas.style.width = width + "px";
    canvas.style.height = height + "px";
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("width", width);
    svg.setAttribute("height", height);
    nodes.slice(1).forEach(({ from }, i) => {
      const a = canvas.children[from],
        b = canvas.children[i + 1];
      const x = parseInt(a.style.left) + 254,
        y = parseInt(a.style.top) + 94,
        X = parseInt(b.style.left),
        Y = parseInt(b.style.top) + 94;
      const path = document.createElementNS(svg.namespaceURI, "path");
      path.setAttribute(
        "d",
        "M" +
          x +
          " " +
          y +
          " C" +
          (x + 30) +
          " " +
          y +
          " " +
          (X - 30) +
          " " +
          Y +
          " " +
          X +
          " " +
          Y,
      );
      svg.append(path);
    });
    canvas.prepend(svg);
  }
  function palette() {
    $("types").replaceChildren();
    for (const [type, label] of names)
      if (type !== "brief" && (!plugin(type) || installed.has(type)))
        $("types").add(new Option(label, type));
  }
  $("append").onclick = () => {
    change([
      ...nodes,
      {
        type: $("types").value,
        from: nodes.findLastIndex((n) => !media.includes(n.type)),
      },
    ]);
    $("canvas").lastChild.scrollIntoView({
      block: "nearest",
      inline: "nearest",
    });
  };
  function replace(list) {
    if (
      confirm(
        "Replace this project's workflow? Export it first to keep a copy.",
      )
    ) {
      change(list);
      $("catalog").close();
    }
  }
  $("clearFlow").onclick = () => replace([{ type: "brief", text: "" }]);
  $("dismiss").onclick = () => $("catalog").close();
  function catalog(market) {
    $("heading").textContent = market
      ? "Plugin marketplace"
      : "Community templates";
    const entries = $("entries");
    entries.replaceChildren(
      el(
        "p",
        market
          ? "Free local prompt extensions · Installed tools appear in Add step."
          : "MeoStudio starters · Export your own JSON and share it through a GitHub pull request.",
      ),
    );
    for (const item of market ? plugins : templates) {
      const section = el("section");
      const btn = el(
        "button",
        market
          ? installed.has(item.id)
            ? "Uninstall"
            : "Install"
          : "Use template",
      );
      section.append(
        el("b", item.name),
        el(
          "p",
          market
            ? item.suffix
            : item.nodes.map((n) => names.get(n.type)).join(" → "),
        ),
        btn,
      );
      btn.onclick = () => {
        if (!market) return replace(item.nodes);
        if (installed.has(item.id)) {
          if (
            Object.keys(projects).some((id) =>
              JSON.parse(localStorage.getItem("flow:" + id) || "[]").some(
                (n) => n.type === item.id,
              ),
            )
          )
            return alert("Remove this plugin from saved workflows first.");
          installed.delete(item.id);
        } else installed.add(item.id);
        localStorage.flowPlugins = JSON.stringify([...installed]);
        palette();
        catalog(true);
      };
      entries.append(section);
    }
    $("catalog").showModal();
  }
  $("templates").onclick = () => catalog(false);
  $("market").onclick = () => catalog(true);
  $("downloadFlow").onclick = () => {
    const link = el("a");
    link.download = "meostudio-flow.json";
    link.href = URL.createObjectURL(
      new Blob([JSON.stringify({ version: 1, nodes }, null, 2)], {
        type: "application/json",
      }),
    );
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 5000);
  };
  $("loadFlow").onclick = () => $("jsonFile").click();
  $("jsonFile").onchange = async (e) => {
    const file = e.target.files[0];
    e.target.value = "";
    if (!file) return;
    try {
      if (file.size > 150000) throw Error("Template is too large.");
      const data = JSON.parse(await file.text());
      if (data.version !== 1) throw Error("Unsupported workflow format.");
      replace(validate(data.nodes));
    } catch (e) {
      note(e.message);
    }
  };
  $("execute").onclick = async () => {
    if (busy || running) return note("Wait for the current job to finish.");
    if (!nodes[0].text.trim()) return note("Enter a brief first.");
    const calls = nodes.filter(
      (n) =>
        agents.includes(n.type) ||
        (media.includes(n.type) && n.type !== "local"),
    );
    if (
      calls.length &&
      !confirm(
        "Send workflow text to these paid services? " +
          calls
            .map((n) =>
              agents.includes(n.type) ? "OpenAI " + n.type : names.get(n.type),
            )
            .join(", ") +
          ". Charges may apply.",
      )
    )
      return;
    const results = [];
    running = busy = true;
    $("automation")
      .querySelectorAll("button,select,textarea")
      .forEach((e) => (e.disabled = true));
    for (const id of ["project", "add", "drop", "run"]) $(id).disabled = true;
    $("log").replaceChildren();
    try {
      for (const [i, { type, from, text }] of nodes.entries()) {
        note(
          "Running " +
            (i + 1) +
            " of " +
            nodes.length +
            " · " +
            names.get(type),
        );
        let value = [results[from], text.trim(), plugin(type)?.suffix]
          .filter(Boolean)
          .join("\n");
        if (agents.includes(type)) {
          const res = await post("/agent", {
            role: type,
            prompt: value,
            key: $("token").value,
          });
          value = (await res.json()).text;
        } else if (media.includes(type)) {
          const id = await renderMedia(
            ["local", "cloud"].includes(type) ? "image" : type,
            value,
            current,
            $("ratio").value,
            type,
          );
          if (!id)
            throw Error("Download the unsaved result before continuing.");
          value = "Saved to Projects";
        }
        results.push(value);
        const row = el("section");
        row.append(el("b", i + 1 + " · " + names.get(type)), el("p", value));
        $("log").append(row);
      }
      note(
        "Completed " +
          nodes.length +
          " steps · Text results stay here until you edit or reload.",
      );
    } catch (e) {
      note("Stopped at step " + (results.length + 1) + ". " + e.message);
    } finally {
      running = busy = false;
      $("automation")
        .querySelectorAll("button,select,textarea")
        .forEach((e) => (e.disabled = false));
      for (const id of ["project", "add", "run"]) $(id).disabled = false;
      $("drop").disabled = current === "home";
    }
  };
  window.addEventListener("projectChanged", restore);
  setupTeam(
    () => nodes,
    (list) => change(validate(list)),
  );
  palette();
  restore();
})();

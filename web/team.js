function setupTeam(getGraph, loadGraph) {
  const panel = $("teamPanel"),
    status = $("teamStatus"),
    list = $("teamList");
  let loaded = null,
    selected = null;
  function protect(action) {
    return async () => {
      try {
        status.textContent = "";
        await action();
      } catch (e) {
        status.textContent = e.message;
      }
    };
  }
  async function read(path) {
    const res = await fetch("/team" + path, { cache: "no-store" });
    if (!res.ok) throw Error("Team service unavailable. Check your sign-in.");
    return res.json();
  }
  async function show() {
    const id = Number(list.value);
    selected = null;
    $("thread").replaceChildren();
    $("pull").disabled = $("comment").disabled = true;
    if (!id) return;
    const data = await read("/" + id);
    if (Number(list.value) !== id) return;
    selected = data;
    $("pull").disabled = $("comment").disabled = false;
    for (const note of data.comments) {
      const row = document.createElement("p");
      row.textContent =
        note.author + " · " + note.created + " UTC\n" + note.body;
      $("thread").append(row);
    }
    if (!data.comments.length) $("thread").textContent = "No comments yet.";
  }
  async function refresh(id) {
    const data = await read("");
    $("account").textContent = data.shared
      ? "Signed in as " +
        data.user +
        " · All members can read and edit shared workflows."
      : "Local workspace · Set MEO_USERS on a shared server to invite teammates.";
    list.replaceChildren(
      ...data.flows.map(
        (f) =>
          new Option(f.name + " · v" + f.revision + " · " + f.author, f.id),
      ),
    );
    if (data.flows.some((f) => f.id === id)) list.value = id;
    $("updateTeam").disabled = !loaded;
    $("updateTeam").textContent = loaded
      ? "Update " + loaded.name + " · v" + loaded.revision
      : "Update loaded workflow";
    await show();
  }
  $("team").onclick = protect(async () => {
    panel.showModal();
    await refresh(loaded?.id);
  });
  $("closeTeam").onclick = () => panel.close();
  $("refreshTeam").onclick = protect(() => refresh(Number(list.value)));
  list.onchange = protect(show);
  $("pull").onclick = protect(() => {
    if (
      !selected ||
      !confirm("Replace this project's workflow with the shared version?")
    )
      return;
    loadGraph(selected.nodes);
    loaded = selected;
    panel.close();
  });
  async function share(update) {
    const name = update
      ? loaded.name
      : prompt("Name this shared workflow", projects[current])?.trim();
    if (
      !name ||
      !confirm(
        "Share all workflow instructions with this team? Media and API settings stay private.",
      )
    )
      return;
    const id = update ? loaded.id : 0;
    const result = await (
      await post("/team/" + id, {
        name,
        nodes: getGraph(),
        revision: update ? loaded.revision : 0,
      })
    ).json();
    loaded = { ...result, name };
    await refresh(result.id);
    status.textContent = "Shared revision " + result.revision;
  }
  $("newTeam").onclick = protect(() => share(false));
  $("updateTeam").onclick = protect(() => share(true));
  $("comment").onclick = protect(async () => {
    const text = $("message").value.trim();
    if (!text || !selected) return;
    await post("/team/" + selected.id + "/comments", { text });
    $("message").value = "";
    await show();
  });
  window.addEventListener("projectChanged", () => (loaded = null));
}

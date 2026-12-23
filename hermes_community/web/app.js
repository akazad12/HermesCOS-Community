"use strict";
const el = id => document.getElementById(id);
const status = text => { el("status").textContent = text; };
let access = "";
let demo;
let pending = "";
let busy = false;

async function api(path, body) {
  const response = await fetch("/api/" + path, {
    method: body === undefined ? "GET" : "POST",
    redirect: "error",
    cache: "no-store",
    headers: {"Authorization": "Bearer " + access, "Content-Type": "application/json"},
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Request failed");
  return data;
}

function act(callback) {
  return async event => {
    event.preventDefault();
    if (busy) return;
    busy = true;
    try { await callback(); }
    catch (error) { status(error.message || "Request failed"); }
    finally { busy = false; }
  };
}

function list(id, values, render) {
  el(id).replaceChildren(...values.map(value => {
    const li = document.createElement("li");
    render(li, value);
    return li;
  }));
}

const describe = event => event ? event.start + " – " + event.end + "  " + event.title : "No event";

function showOperation() {
  el("event-id").disabled = el("operation").value === "create";
  for (const id of ["title", "start", "end"]) el(id).disabled = el("operation").value === "cancel";
  const selected = demo.events.find(event => event.id === el("event-id").value);
  if (el("operation").value === "edit" && selected) {
    for (const id of ["title", "start", "end"]) el(id).value = selected[id];
  }
}

async function refresh() {
  demo = await api("state");
  el("model-option").hidden = !demo.local_model;
  list("events", demo.events, (li, event) => { li.textContent = describe(event); });
  el("event-id").replaceChildren(...demo.events.map(event => new Option(event.title, event.id)));
  showOperation();
  list("observations", demo.health, (li, row) => {
    li.textContent = row.date + " · " + row.kind + " · " + row.value + " " + row.unit + " · " + row.source;
  });
  el("consent").textContent = demo.consent ? "Revoke and clear observations" : "Allow synthetic source";
  el("import").disabled = !demo.consent;
  list("catalog", demo.products, (li, product) => { li.textContent = product.name + " · " + product.code; });
  list("notes", Object.entries(demo.memory), (li, [id, text]) => {
    li.textContent = text;
    const remove = document.createElement("button");
    remove.textContent = "Delete";
    remove.className = "secondary";
    remove.addEventListener("click", act(async () => {
      await api("memory/delete", {id});
      await refresh();
      status("Note deleted.");
    }));
    li.append(remove);
  });
}

el("unlock").addEventListener("submit", act(async () => {
  access = el("code").value.trim();
  el("code").value = "";
  try { await refresh(); } catch {
    access = "";
    throw new Error("Use the code from this server session.");
  }
  el("gate").hidden = true;
  el("workspace").hidden = false;
  status("");
}));
el("lock").addEventListener("click", () => location.reload());
el("ask").addEventListener("submit", act(async () => {
  const result = await api("assistant", {prompt: el("question").value, local: el("local").checked});
  el("answer").textContent = result.answer;
  el("question").value = "";
  status("");
}));
for (const id of ["operation", "event-id"]) el(id).addEventListener("change", showOperation);
el("proposal").addEventListener("submit", act(async () => {
  const proposal = await api("calendar/propose", {
    operation: el("operation").value, id: el("event-id").value, title: el("title").value,
    start: el("start").value, end: el("end").value,
  });
  pending = proposal.approval;
  el("comparison").textContent = "Before: " + describe(proposal.before) + "\nAfter: " + describe(proposal.after);
  el("review").hidden = false;
  el("approve").focus();
}));
for (const id of ["approve", "decline"]) el(id).addEventListener("click", act(async () => {
  try {
    const result = await api("calendar/decide", {approval: pending, approve: id === "approve"});
    await refresh();
    status(result.applied ? "Demo calendar updated." : "Proposal declined.");
  } finally {
    pending = "";
    el("review").hidden = true;
  }
}));
el("consent").addEventListener("click", act(async () => {
  await api("health/consent", {allow: !demo.consent});
  await refresh();
  status(demo.consent ? "Synthetic source enabled." : "Synthetic observations cleared.");
}));
el("import").addEventListener("click", act(async () => {
  const result = await api("health/import", {});
  await refresh();
  status(result.added ? result.added + " synthetic observations imported." : "No new observations.");
}));
el("note").addEventListener("submit", act(async () => {
  await api("memory/add", {text: el("note-text").value});
  el("note-text").value = "";
  await refresh();
  status("Note saved for this session.");
}));
el("reset").addEventListener("click", act(async () => {
  if (!confirm("Clear session changes and restore the fictional fixtures?")) return;
  await api("reset", {});
  location.reload();
}));

el("product-lookup").addEventListener("submit", act(async () => {
  const code = el("barcode").value.trim();
  if (!HermesBarcode.validCode(code)) throw new Error("Check the digits and checksum.");
  const product = demo.products.find(row => row.code === code);
  el("product").textContent = product ? product.name + " · " + product.category : "No match in the synthetic catalog.";
  status("");
}));
el("photo").addEventListener("change", act(async () => {
  const file = el("photo").files[0];
  el("photo").value = "";
  if (!file) return;
  if (!["image/jpeg", "image/png", "image/webp"].includes(file.type) || file.size > 5_000_000) {
    throw new Error("Choose a JPEG, PNG or WebP image under 5 MB.");
  }
  if (!window.createImageBitmap) throw new Error("Image decoding is unavailable here. Type the barcode.");
  const image = await createImageBitmap(file);
  const canvas = document.createElement("canvas");
  try {
    const scale = Math.min(1, 1200 / Math.max(image.width, image.height));
    canvas.width = Math.max(1, Math.round(image.width * scale));
    canvas.height = Math.max(1, Math.round(image.height * scale));
    canvas.getContext("2d").drawImage(image, 0, 0, canvas.width, canvas.height);
    const code = await HermesBarcode.scan(canvas);
    if (!HermesBarcode.validCode(code)) throw new Error("No clear barcode found. Try a closer photo or type it.");
    el("barcode").value = code;
    status("Barcode found. Review it, then find the product.");
  } finally {
    image.close();
    canvas.width = canvas.height = 0;
  }
}));

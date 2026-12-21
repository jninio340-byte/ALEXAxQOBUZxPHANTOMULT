"use strict";

const $ = selector => document.querySelector(selector);
const initial = $("#phrase").value;
const places = {Salon: "au salon", Cuisine: "dans la cuisine"};
const zones = {};
let focusRoom = "Salon";
let busy = false;

function inform(message, ok = true, done = false) {
  $("#feedback").classList.toggle("error", !ok);
  $("#feedback span").textContent = message;
  $("#feedback use").setAttribute("href", ok && done ? "#check" : "#info");
}

function createRoom(name) {
  const panel = $("#room").content.querySelector("article").cloneNode(true);
  panel.setAttribute("aria-label", name);
  panel.querySelector("h2").textContent = name;
  const stereo = name === "Salon";
  panel.querySelector(".model").textContent =
    "Phantom Ultimate " + (stereo ? "108 dB · Stéréo" : "98 dB · Mono");
  if (!stereo) panel.querySelector(".speakers svg").remove();
  panel.querySelector("progress").setAttribute("aria-label", "Volume " + places[name]);
  $("#rooms").append(panel);
  zones[name] = panel;
}

function renderRoom(name, room) {
  const panel = zones[name];
  const q = key => panel.querySelector(key);
  panel.dataset.state = room.state;
  const idle = room.state === "idle";
  const paused = room.state === "paused";
  q(".status").textContent = {idle: "Au repos", playing: "En lecture", paused: "En pause"}[room.state];
  q(".cover use").setAttribute("href", idle ? "#note" : "#disque");
  q(".cover svg").setAttribute("viewBox", idle ? "0 0 24 24" : "0 0 60 60");
  const title = room.count > 1 ? room.title.replace(/ · piste fictive [0-9]+$/, "") : room.title;
  q(".album-info strong").textContent = title || "Aucune lecture";
  q(".album-info strong").title = title;
  q(".album-info p").textContent = idle ? "File vide" : "Piste " + room.position + " sur " + room.count;
  q("progress").value = room.volume;
  q(".volume strong").textContent = room.volume + " %";
  q(".volume span").textContent = "Limite " + room.cap + " %";
  q('[data-key="toggle"] use').setAttribute("href", paused ? "#play" : "#pause");

  function setAction(key, command, disabled = false) {
    const button = q('[data-key="' + key + '"]');
    button.setAttribute("aria-label", command);
    button.title = command;
    button.disabled = disabled;
    button.onclick = () => execute(command);
  }
  const place = places[name];
  setAction("prev", "Titre précédent " + place, room.position < 2);
  setAction("toggle", (paused ? "Reprends la musique " : "Mets la musique en pause ") + place, idle);
  setAction("next", "Titre suivant " + place, room.position >= room.count);
  setAction("stop", "Arrête la musique " + place, idle);
  setAction("minus", "Baisse le son " + place, room.volume === 0);
  setAction("plus", "Monte le son " + place, room.volume >= room.cap);
}

function render(result) {
  for (const [name, room] of Object.entries(result.rooms)) renderRoom(name, room);
  const updated = Object.keys(places).find(name => result.intent.endsWith(name));
  if (result.ok && updated && result.rooms[updated].state !== "idle") focusRoom = updated;
  if (result.rooms[focusRoom].state === "idle") {
    focusRoom = Object.keys(places).find(name => result.rooms[name].state !== "idle") || "Salon";
  }
  const destination = focusRoom === "Salon" ? "Cuisine" : "Salon";
  $("#transfer").textContent = destination === "Salon" ? "Vers le salon" : "Vers la cuisine";
  $("#transfer").onclick = () => execute("Transfère la musique " + places[destination]);
  $("#next").onclick = () => execute("Titre suivant " + places[focusRoom]);
  $("#limit").onclick = () => {
    const room = focusRoom === "Salon" ? "du salon" : "de la cuisine";
    execute("Règle le volume " + room + " à 90 pour cent");
  };
  inform(result.reply || "Envoyez une commande ou choisissez un exemple.", result.ok, !!result.reply);
}

async function execute(phrase, route = "/commande") {
  if (busy) return;
  busy = true;
  if (route === "/commande") $("#phrase").value = phrase;
  const options = route === "/etat" ? {} : {
    method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({phrase})
  };
  try {
    const response = await fetch(route, options);
    if (!response.ok) throw new Error();
    const result = await response.json();
    if (route === "/reset") $("#phrase").value = initial;
    render(result);
  } catch {
    inform("Le simulateur est inaccessible. Relancez le programme sur ce PC.", false);
  } finally {
    busy = false;
  }
}

$("form").onsubmit = event => {
  event.preventDefault();
  const phrase = $("#phrase").value.trim();
  if (phrase) execute(phrase);
  else inform("Saisissez une commande ou choisissez un exemple.", false);
};
$("#reset").onclick = () => execute("", "/reset");
$("#album").onclick = () => execute("Joue au salon l’album Kind of Blue");
Object.keys(places).forEach(createRoom);
execute("", "/etat");

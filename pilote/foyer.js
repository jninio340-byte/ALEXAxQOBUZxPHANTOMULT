"use strict";

// Le profil reste en mémoire. Seul un clic sur un lien ouvre un autre service.
const byId = id => document.getElementById(id);
const form = document.querySelector("form");
const pages = [...document.querySelectorAll("section")];
const steps = [...document.querySelectorAll("nav button")];
const links = [...document.querySelectorAll("[data-path]")];
let current = 0;
let changed = false;

function localServer(value) {
  const match = /^http:\/\/(homeassistant\.local|localhost|[0-9.]+)(?::80|:8123)?\/?$/i.exec(value);
  if (!match) return false;
  if (/[a-z]/i.test(match[1])) return true;
  const parts = match[1].split(".");
  if (parts.length !== 4 || parts.some(p => !/^(0|[1-9]\d?\d?)$/.test(p) || +p > 255)) return false;
  const [a, b] = parts.map(Number);
  return a === 10 || (a === 172 && b >= 16 && b <= 31) || (a === 192 && b === 168);
}

function publicServer(value) {
  // Vérification syntaxique uniquement, sans requête DNS.
  const match = /^https:\/\/([a-z0-9.-]{1,253})(?::443)?\/?$/i.exec(value);
  if (!match) return false;
  const labels = match[1].toLowerCase().split(".");
  const suffix = labels.pop();
  return labels.length > 0 && /^[a-z]{2,63}$/.test(suffix)
    && !["local", "lan", "localhost", "internal", "home", "arpa", "invalid", "test", "example"].includes(suffix)
    && labels.every(label => /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(label));
}

function readForm() {
  const zones = byId("phantom").checked;
  return {
    version: 1, nom: byId("nom").value.trim(), sortie: zones ? "phantom" : "pc",
    serveur: byId("serveur").value.trim(), ecoute: byId("ecoute").checked,
    enceintes: zones ? {
      salon: byId("salon").value.trim(), cuisine: byId("cuisine").value.trim(),
      plafondSalon: byId("plafondSalon").valueAsNumber, plafondCuisine: byId("plafondCuisine").valueAsNumber
    } : null,
    alexa: zones && byId("activerAlexa").checked ? {
      skill: byId("skill").value.trim(), domaine: byId("domaine").value.trim()
    } : null
  };
}

function exactFields(data, names) {
  return data !== null && typeof data === "object" && !Array.isArray(data)
    && Object.keys(data).length === names.length && names.every(key => Object.hasOwn(data, key));
}

// Même validation à la saisie, à l'import et avant les deux exports.
function issue(p, before = 4) {
  if (!exactFields(p, ["version", "nom", "sortie", "serveur", "ecoute", "enceintes", "alexa"])
      || p.version !== 1 || !["pc", "phantom"].includes(p.sortie) || typeof p.ecoute !== "boolean")
    return [0, "nom", "Format de profil inconnu."];
  if (typeof p.nom !== "string" || p.nom !== p.nom.trim() || p.nom.length > 50
      || !/^[\p{L}\p{N}][\p{L}\p{M}\p{N} .’'_-]*$/u.test(p.nom))
    return [0, "nom", "Donnez un nom simple au foyer, sans coordonnées, avec 50 caractères au maximum."];
  if (before <= 1) return;
  if (typeof p.serveur !== "string" || !localServer(p.serveur))
    return [1, "serveur", "Utilisez http://homeassistant.local, localhost ou une IPv4 privée en HTTP sur le port 80 ou 8123. Retirez tout chemin, identifiant ou jeton."];
  if (before <= 2) return;
  const zones = p.enceintes;
  if (p.sortie === "pc") {
    if (zones !== null || p.alexa !== null) return [0, "pc", "Profil PC incohérent."];
    return;
  }
  if (!exactFields(zones, ["salon", "cuisine", "plafondSalon", "plafondCuisine"]))
    return [2, "salon", "Les deux lecteurs et leurs plafonds sont requis."];
  for (const [room, cap] of [["salon", "plafondSalon"], ["cuisine", "plafondCuisine"]]) {
    if (typeof zones[room] !== "string" || !/^media_player\.[a-z0-9_]{1,242}$/.test(zones[room]))
      return [2, room, "Indiquez une entité Music Assistant au format media_player.nom_du_lecteur."];
    if (!Number.isInteger(zones[cap]) || zones[cap] < 1 || zones[cap] > 15)
      return [2, cap, "Choisissez un plafond entier entre 1 et 15 %."];
  }
  if (zones.salon === zones.cuisine) return [2, "cuisine", "Utilisez un lecteur différent pour chaque pièce."];
  if (before <= 3 || p.alexa === null) return;
  if (!exactFields(p.alexa, ["skill", "domaine"]) || typeof p.alexa.skill !== "string"
      || !/^amzn1\.ask\.skill\.[a-f\d]{8}-(?:[a-f\d]{4}-){3}[a-f\d]{12}$/i.test(p.alexa.skill))
    return [3, "skill", "Copiez le Skill ID complet, avec le préfixe amzn1.ask.skill. et l’identifiant UUID."];
  if (typeof p.alexa.domaine !== "string" || !publicServer(p.alexa.domaine))
    return [3, "domaine", "Indiquez un domaine public en HTTPS sans chemin ni identifiants. Seul le port 443 est accepté."];
}

function updateOptions() {
  const zones = byId("phantom").checked;
  byId("zones").hidden = byId("avecAlexa").hidden = !zones;
  byId("sortiePC").hidden = byId("sansAlexa").hidden = zones;
  byId("variables").hidden = !zones || !byId("activerAlexa").checked;
  const base = byId("serveur").value.trim();
  for (const link of links) {
    if (localServer(base)) link.href = new URL(link.dataset.path, base).href;
    else link.removeAttribute("href");
  }
}

function summarize(p) {
  const list = byId("bilan");
  list.replaceChildren();
  function row(label, value) {
    const term = document.createElement("dt");
    const detail = document.createElement("dd");
    term.textContent = label;
    detail.textContent = value;
    list.append(term, detail);
  }
  row("Foyer", p.nom);
  row("Serveur", p.serveur);
  row("Qobuz sur PC", p.ecoute ? "Écoute confirmée par vous" : "Écoute à vérifier");
  if (p.enceintes) {
    const {salon, cuisine, plafondSalon, plafondCuisine} = p.enceintes;
    row("Salon", salon + " · plafond " + plafondSalon + " %");
    row("Cuisine", cuisine + " · plafond " + plafondCuisine + " %");
  } else row("Lecteur", "Cet appareil · haut-parleurs de Windows");
  row("Alexa", p.alexa ? "Variables à exporter · déploiement et tests à effectuer" : "Configuration différée");
  if (p.alexa) {
    row("Skill ID", p.alexa.skill);
    row("Domaine", p.alexa.domaine);
  }
  byId("lambda").hidden = !p.alexa;
}

function clearError() {
  byId("erreur").hidden = true;
  form.querySelector("[aria-invalid]")?.removeAttribute("aria-invalid");
}

function show(index) {
  clearError();
  current = index;
  pages.forEach((page, i) => {
    page.hidden = i !== index;
    if (i === index) steps[i].setAttribute("aria-current", "step");
    else steps[i].removeAttribute("aria-current");
  });
  byId("retour").hidden = index === 0;
  byId("suivant").querySelector("span").textContent = index === 4 ? "Enregistrer le profil" : "Continuer";
  byId("message").textContent = "";
  updateOptions();
  pages[index].querySelector("h2").focus({preventScroll: true});
  document.querySelector("nav").scrollIntoView({block: "nearest"});
}

function showError(message) {
  const error = byId("erreur");
  error.textContent = message;
  error.hidden = false;
  error.scrollIntoView({block: "nearest"});
}

function navigate(index) {
  const data = readForm();
  const problem = index > current && issue(data, index);
  if (problem) {
    const [page, id, message] = problem;
    show(page);
    byId(id).setAttribute("aria-invalid", "true");
    byId(id).focus();
    showError(message);
    return;
  }
  if (index === 4) summarize(data);
  show(index);
}

function loadProfile(data) {
  form.reset();
  if (data) {
    byId("nom").value = data.nom;
    byId(data.sortie).checked = true;
    byId("serveur").value = data.serveur;
    byId("ecoute").checked = data.ecoute;
    byId("activerAlexa").checked = data.alexa !== null;
    for (const [id, value] of Object.entries({...data.enceintes, ...data.alexa})) byId(id).value = value;
  }
  changed = false;
  byId("bilan").replaceChildren();
  byId("lambda").hidden = true;
  show(0);
  byId("nom").focus();
}

function download(lambda) {
  const p = readForm();
  const problem = issue(p);
  if (problem) {
    show(problem[0]);
    showError(problem[2]);
    return;
  }
  if (lambda && (!p.enceintes || !p.alexa)) return;
  const data = lambda ? {
    SKILL_ID: p.alexa.skill, HA_URL: p.alexa.domaine,
    LECTEUR_SALON: p.enceintes.salon, LECTEUR_CUISINE: p.enceintes.cuisine,
    PLAFOND_SALON: String(p.enceintes.plafondSalon), PLAFOND_CUISINE: String(p.enceintes.plafondCuisine)
  } : p;
  const blob = new Blob([JSON.stringify(data, null, 2) + "\n"], {type: "application/json"});
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "studio-maison-" + (lambda ? "lambda" : "profil") + "-" + Date.now() + ".json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 5000);
  byId("message").textContent = "Téléchargement demandé pour " + link.download + ". Vérifiez le fichier avant de quitter.";
  if (!lambda) changed = false;
}

function canReplace() {
  return !changed || window.confirm("Remplacer les réglages non enregistrés de ce foyer ?");
}

byId("ouvrir").onclick = () => byId("profil").click();
byId("profil").onchange = async event => {
  const file = event.target.files[0];
  event.target.value = "";
  if (!file) return;
  try {
    if (file.size > 8192) throw new Error();
    const p = JSON.parse(new TextDecoder("utf-8", {fatal:true}).decode(await file.arrayBuffer()));
    if (issue(p)) throw new Error();
    if (canReplace()) loadProfile(p);
  } catch {
    showError("Profil refusé. Ouvrez un fichier JSON de profil Studio maison valide, sans champs supplémentaires (8 Ko maximum).");
  }
};

form.oninput = event => {
  changed = true;
  clearError();
  if (event.target.id === "serveur") byId("ecoute").checked = false;
  updateOptions();
};
steps.forEach((button, index) => { button.onclick = () => navigate(index); });
byId("retour").onclick = () => navigate(current - 1);
byId("lambda").onclick = () => download(true);
byId("nouveau").onclick = () => { if (canReplace()) loadProfile(null); };
form.onsubmit = event => {
  event.preventDefault();
  if (current === 4) download(false);
  else navigate(current + 1);
};
form.reset();
updateOptions();

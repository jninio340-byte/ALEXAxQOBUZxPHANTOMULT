"use strict";

// Client sortant uniquement. Ni le jeton ni les réponses brutes de Home Assistant
// ne sont écrits sur disque, dans les arguments ou sur la sortie du processus.
const {isIPv4} = require("node:net");

function configuration(valeur) {
  const {adresse, port, jeton, evenement, decalage=0} = valeur;
  if (typeof adresse !== "string" || !isIPv4(adresse) ||
      !Number.isInteger(decalage) || Math.abs(decalage)>300000 ||
      !/^(?:10\.|192\.168\.|172\.(?:1[6-9]|2[0-9]|3[01])\.)/.test(adresse) ||
      ![80,8123].includes(port) || typeof jeton !== "string" ||
      !/^[A-Za-z0-9._~+/-]{1,8192}={0,2}$/.test(jeton) ||
      typeof evenement !== "string" || !/^studio_maison_[a-f0-9]{32}$/.test(evenement)) {
    throw new Error("Configuration Home Assistant invalide.");
  }
  return {url: "ws://" + adresse + ":" + port + "/api/websocket", jeton, evenement, decalage};
}

function extraire(evt, attendu, decalage) {
  if (evt?.event_type !== attendu || evt.origin !== "LOCAL" ||
      typeof evt.data?.code !== "string" || !/^[a-f0-9]{64}$/.test(evt.data.code) ||
      Object.keys(evt.data).length !== 1 || typeof evt.context?.id !== "string" ||
      !/^[a-zA-Z0-9_-]{16,64}$/.test(evt.context.id) ||
      typeof evt.time_fired !== "string" ||
      !/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|[+-]\d\d:\d\d)$/.test(evt.time_fired)) {
    return null;
  }
  const date = Date.parse(evt.time_fired);
  if (!Number.isFinite(date) || Math.abs(Date.now()+decalage-date) > 10000) return null;
  return {type:"ordre", code:evt.data.code, id:evt.context.id, date};
}

function ecouter(valeur, envoyer, quitter, Connexion=WebSocket) {
  const config = configuration(valeur);
  // L'API WebSocket native refuse les redirections pendant l'ouverture.
  const ws = new Connexion(config.url);
  let phase = "bonjour", numero = 1, enAttente = false;
  let minuterie = setTimeout(()=>fin(1), 12000);
  function fin(statut) {
    if (phase === "fin") return;
    phase = "fin";
    clearTimeout(minuterie);
    ws.close();
    quitter(statut);
  }
  function ecrire(message) {
    try { ws.send(JSON.stringify(message)); } catch { fin(1); }
  }
  function battement() {
    if (enAttente) return fin(1);
    enAttente = true;
    ecrire({id:++numero, type:"ping"});
    minuterie = setTimeout(battement, 15000);
  }
  ws.addEventListener("message", ({data})=>{
    if (phase === "fin") return;
    if (typeof data !== "string" || data.length > 16384) return fin(1);
    let m;
    try { m = JSON.parse(data); } catch { return fin(1); }
    if (phase === "bonjour") {
      if (m?.type !== "auth_required") return fin(1);
      phase = "auth";
      return ecrire({type:"auth",access_token:config.jeton});
    }
    if (phase === "auth") {
      if (m?.type === "auth_invalid") return fin(3);
      if (m?.type !== "auth_ok") return fin(1);
      phase = "abonnement";
      return ecrire({id:1,type:"subscribe_events",event_type:config.evenement});
    }
    if (phase === "abonnement") {
      if (m?.type !== "result" || m.id !== 1) return fin(1);
      if (m.success !== true) return fin(4);
      phase = "ecoute";
      clearTimeout(minuterie);
      minuterie = setTimeout(battement, 15000);
      return envoyer({type:"pret"});
    }
    if (enAttente && m?.type === "pong" && m.id === numero) {
      enAttente = false;
      return envoyer({type:"vivant"});
    }
    if (m?.type !== "event" || m.id !== 1) return;
    const ordre = extraire(m.event, config.evenement, config.decalage);
    if (ordre) envoyer(ordre);
  });
  ws.addEventListener("close", ()=>fin(1));
  ws.addEventListener("error", ()=>fin(1));
}

if (require.main === module) {
  process.stdin.on("error", ()=>process.exit(1));
  process.stdout.on("error", ()=>process.exit(1));
  let entree = "";
  process.stdin.setEncoding("utf8");
  process.stdin.on("data", bloc=>{
    entree += bloc;
    if (entree.length > 16384) process.exit(1);
  });
  process.stdin.on("end", ()=>{
    try {
      ecouter(JSON.parse(entree), valeur=>{
        // Une file saturée ne doit pas engendrer de commandes différées.
        if (!process.stdout.write(JSON.stringify(valeur)+"\n")) process.exit(1);
      }, code=>process.exit(code));
      entree = "";
    } catch { process.exit(1); }
  });
}

module.exports = {configuration, extraire, ecouter};

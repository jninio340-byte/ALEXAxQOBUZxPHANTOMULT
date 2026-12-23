"use strict";

// Le tunnel termine HTTPS. Seule la route Alexa signée est accessible sur cette boucle locale.
const http = require("node:http");
const { isUtf8 } = require("node:buffer");
const { execFile } = require("node:child_process");
const { createHash } = require("node:crypto");
const { isAbsolute } = require("node:path");
const { SkillRequestSignatureVerifier, TimestampVerifier } = require("ask-sdk-express-adapter");

const TOLERANCE = 150_000;
const MAX_CORPS = 64 * 1024;
const TYPES = new Set(["LaunchRequest", "IntentRequest", "SessionEndedRequest"]);
const empreinte = texte => createHash("sha256").update(texte).digest("hex");

function reduire(enveloppe, skill) {
  const systeme = enveloppe?.context?.System;
  const session = enveloppe?.session;
  const req = enveloppe?.request;
  const utilisateur = systeme?.user?.userId;
  const date = Date.parse(req?.timestamp);
  if (typeof req?.timestamp !== "string" || !Number.isFinite(date) || Math.abs(Date.now() - date) > TOLERANCE ||
      typeof req.requestId !== "string" || !/^[A-Za-z0-9.:_-]{1,256}$/.test(req.requestId) ||
      typeof utilisateur !== "string" || !utilisateur.trim() || utilisateur.length > 1024 ||
      systeme.application?.applicationId !== skill || req.locale !== "fr-FR" || !TYPES.has(req.type) ||
      (session?.application && session.application.applicationId !== skill) ||
      (session?.user && session.user.userId !== utilisateur)) {
    throw new Error("Enveloppe refusée");
  }
  const intent = {slots: {}};
  if (req.type === "IntentRequest") {
    if (typeof req.intent?.name !== "string" || !/^[\w.]{1,128}$/.test(req.intent.name)) {
      throw new Error("Intention invalide");
    }
    intent.name = req.intent.name;
    for (const nom of ["recherche", "niveau", "zone", "destination", "minutes"]) {
      const valeur = req.intent.slots?.[nom]?.value;
      if (typeof valeur === "string") intent.slots[nom] = {value: valeur};
    }
  }
  // Lier la session et l’Echo au compte ET à la skill. Les identifiants
  // originaux ne sont ni journalisés ni communiqués au processus Python.
  const demande = {compte: empreinte(utilisateur), skill, type: req.type, intent};
  if (session?.sessionId !== undefined) {
    const identifiant = session.sessionId;
    if (typeof identifiant !== "string" || !identifiant.trim() || identifiant.length > 2048) {
      throw new Error("Session invalide");
    }
    demande.session = empreinte(JSON.stringify([skill, utilisateur, "session", identifiant]));
    demande.debut = session.new === true;
    const appareil = systeme.device?.deviceId;
    if (typeof appareil === "string" && appareil.trim() && appareil.length <= 2048) {
      demande.appareil = empreinte(JSON.stringify([skill, utilisateur, "echo", appareil]));
    }
  }
  return {id: req.requestId, date, demande};
}

function executer(demande, repondre, lancer = execFile) {
  return new Promise((resolve, reject) => {
    let signal = "", attente = false, interrompu = false;
    const enfant = lancer(process.env.STUDIO_PYTHON, ["-B", process.env.STUDIO_SCRIPT, "--requete"],
      {encoding: "utf8", windowsHide: true, timeout: 19000, maxBuffer: 32768, shell: false},
      (erreur, sortie) => {
        clearTimeout(preavis);
        clearTimeout(limite);
        if (erreur) return reject(erreur);
        if (interrompu) return reject(new Error("Commande interrompue"));
        try {
          const valeur = JSON.parse(sortie);
          if (valeur?.version !== "1.0" || !valeur.response) throw new Error("Réponse invalide");
          resolve(valeur);
        } catch (e) { reject(e); }
      });
    function interrompre() {
      // Attendre le rappel de fin du processus avant de libérer la file.
      interrompu = true;
      enfant.kill("SIGKILL");
    }
    function lectureEnvoyee() {
      return signal === "STUDIO_LECTURE_1\n" || signal === "STUDIO_LECTURE_0\n";
    }
    function prevenir() {
      if (!attente || !lectureEnvoyee() || interrompu || enfant.killed ||
          enfant.exitCode != null || enfant.signalCode != null) return;
      repondre({version: "1.0", response: {
        shouldEndSession: signal === "STUDIO_LECTURE_0\n",
        outputSpeech: {type: "PlainText", text: "Demande de lecture envoyée. Je n’ai pas encore la confirmation."}
      }});
    }
    const preavis = setTimeout(() => { attente = true; prevenir(); }, 4700);
    const limite = setTimeout(() => { if (!lectureEnvoyee()) interrompre(); }, 6700);
    // Une seule ligne ASCII exacte, même si le tube la fournit en plusieurs blocs.
    // Les diagnostics et le contenu de la demande ne peuvent pas servir de signal.
    enfant.stderr.on("data", bloc => {
      if (demande.type !== "IntentRequest" || signal === null || interrompu) return;
      signal += bloc;
      if (!"STUDIO_LECTURE_1\n".startsWith(signal) && !"STUDIO_LECTURE_0\n".startsWith(signal)) {
        signal = null;
        return;
      }
      prevenir();
    });
    enfant.stdin.on("error", interrompre);
    enfant.stdin.end(JSON.stringify(demande));
  });
}

function fileCommandes(execution) {
  const vues = new Map();
  let occupe = false;
  return async ({id, date, demande}) => {
    const maintenant = Date.now();
    if (Math.abs(maintenant - date) > TOLERANCE) return {statut: 400};
    for (const [cle, entree] of vues) {
      if (entree.expiration < maintenant && entree.terminee) vues.delete(cle);
    }
    const signature = empreinte(JSON.stringify(demande));
    const precedente = vues.get(id);
    if (precedente) {
      if (precedente.signature !== signature) return {statut: 400};
      return precedente.resultat;
    }
    // Ne jamais évincer une entrée encore valable pour accepter une nouvelle commande.
    if (occupe || vues.size >= 512) return {statut: 503};
    occupe = true;
    const entree = {signature, expiration: maintenant + 2 * TOLERANCE};
    // Une seule réponse, conservée aussi pour les doublons. Le processus peut
    // continuer après l'avis d'attente et reste alors le seul à pouvoir agir.
    entree.resultat = new Promise(resolve => {
      const repondre = reponse => resolve({statut: 200, reponse});
      Promise.resolve().then(() => execution(demande, repondre))
        .catch(() => ({version: "1.0", response: {
          shouldEndSession: true, outputSpeech: {type: "PlainText",
            text: "Pas de confirmation du PC. Vérifiez le lecteur avant de répéter."}
        }}))
        .finally(() => { occupe = false; entree.terminee = true; })
        .then(repondre);
    });
    vues.set(id, entree);
    return entree.resultat;
  };
}

function creerServeur() {
  const {STUDIO_ROUTE: route, STUDIO_SKILL: skill, STUDIO_PYTHON: python, STUDIO_SCRIPT: script} = process.env;
  const sonde = process.env.STUDIO_SONDE;
  if (!/^[a-f0-9]{48}$/.test(route) || !/^amzn1\.ask\.skill\.[a-zA-Z0-9-]{1,230}$/.test(skill) ||
      (sonde !== undefined && !/^[a-f0-9]{48}$/.test(sonde)) ||
      !isAbsolute(python || "") || !isAbsolute(script || "")) throw new Error("Configuration invalide");
  const signatures = new SkillRequestSignatureVerifier();
  const dates = new TimestampVerifier(TOLERANCE);
  const dispatcher = fileCommandes(executer);
  const serveur = http.createServer({requestTimeout: 8000, headersTimeout: 5000}, async (req, res) => {
    function finir(statut, reponse) {
      res.writeHead(statut, {"Content-Type": "application/json", "Cache-Control": "no-store",
                             "Connection": "close", "X-Content-Type-Options": "nosniff"});
      res.end(reponse ? JSON.stringify(reponse) : "");
    }
    if (req.url !== "/alexa/" + route) return finir(404);
    if (req.method !== "POST") return finir(405);
    if (!/^application\/json(?:\s*;\s*charset="?utf-8"?)?$/i.test(req.headers["content-type"]) ||
        (req.headers["content-encoding"] || "identity") !== "identity") return finir(415);
    if (Number(req.headers["content-length"]) > MAX_CORPS) return finir(413);
    try {
      const blocs = [];
      let taille = 0;
      for await (const bloc of req) {
        taille += bloc.length;
        if (taille > MAX_CORPS) return finir(413);
        blocs.push(bloc);
      }
      const brut = Buffer.concat(blocs);
      if (!isUtf8(brut)) return finir(400);
      const texte = brut.toString("utf8");
      // Rejet de la sonde anonyme, avec un marqueur propre à cette exécution.
      // Aucun accès au pilote ni à la file de commandes par cette branche.
      if (sonde && texte === "{}") {
        res.setHeader("X-Studio-Sonde", sonde);
        return finir(400);
      }
      const commande = reduire(JSON.parse(texte), skill);
      await dates.verify(texte);
      // Vérifier le texte UTF-8 d’origine, sans jamais sérialiser à nouveau le JSON reçu.
      await signatures.verify(texte, req.headers);
      const {statut, reponse} = await dispatcher(commande);
      finir(statut, reponse);
    } catch {
      if (!res.headersSent) finir(400);
    }
  });
  serveur.maxConnections = 32;
  serveur.setTimeout(10000);
  return serveur;
}

if (require.main === module) {
  try {
    const serveur = creerServeur();
    serveur.on("error", () => process.exit(1));
    serveur.listen(process.env.STUDIO_SONDE ? 17831 : 0, "127.0.0.1",
                   () => console.log("READY " + serveur.address().port));
  } catch { process.exitCode = 1; }
}

module.exports = {creerServeur, reduire, fileCommandes, executer};

"use strict";

// Exécuter avec node --test pilote/test_relais_pc.cjs et NODE_PATH vers le SDK Amazon.
const test = require("node:test");
const assert = require("node:assert/strict");
const http = require("node:http");
const https = require("node:https");
const { spawn } = require("node:child_process");
const { EventEmitter, once } = require("node:events");
const { createHash } = require("node:crypto");
const { creerServeur, reduire, fileCommandes, executer } = require("./relais_pc.js");

const skill = "amzn1.ask.skill.exemple";
const route = "a".repeat(48);
const environnement = {
  STUDIO_ROUTE: route, STUDIO_SKILL: skill,
  STUDIO_PYTHON: process.execPath, STUDIO_SCRIPT: __filename
};
const chemin = "/alexa/" + route;
const compte = "compte-fictif";

function exemple() {
  const application = {applicationId:skill};
  const user = {userId:compte, accessToken:"jeton-fictif"};
  return {
    session:{application, user},
    context:{System:{application, user, device:{deviceId:"appareil-fictif"}}},
    request:{
      type:"IntentRequest", locale:"fr-FR", requestId:"amzn1.echo-api.request.exemple",
      timestamp:new Date().toISOString(),
      intent:{name:"TitreSalon", slots:{recherche:{value:"Une chanson"}, autre:{value:"inattendu"}}}
    }
  };
}

test("La commande limitée au PC ne transmet aucun jeton ni identifiant personnel", () => {
  const enveloppe = exemple();
  const {demande} = reduire(enveloppe,skill);
  assert.deepEqual(demande,{
    compte:createHash("sha256").update(compte).digest("hex"), skill, type:"IntentRequest",
    intent:{name:"TitreSalon",slots:{recherche:{value:"Une chanson"}}}
  });
  for (const type of ["LaunchRequest","SessionEndedRequest"]) {
    enveloppe.request.type = type;
    assert.deepEqual(reduire(enveloppe,skill).demande.intent, {slots:{}});
  }
});

test("Ne transmettre que les valeurs vocales et jamais un identifiant de lecteur ou de groupe", () => {
  const enveloppe = exemple();
  enveloppe.request.intent = {name:"TransfererPiece",slots:{
    zone:{value:"bureau",resolutions:{provider:"externe"}},destination:{value:"cuisine"},
    minutes:{value:"20"},niveau:{value:"3"},lecteur:{value:"intrus"},groupe:{value:"tous"}
  }};
  assert.deepEqual(reduire(enveloppe,skill).demande.intent,{
    name:"TransfererPiece",slots:{zone:{value:"bureau"},destination:{value:"cuisine"},
      minutes:{value:"20"},niveau:{value:"3"}}
  });
});

test("Conversation liée au compte, à la session et à l’Echo sans identifiants en clair", () => {
  const e=exemple();
  e.session.sessionId="session.test.exemple";
  e.session.new=true;
  e.request.type="LaunchRequest";
  const initial=reduire(e,skill).demande;
  assert.match(initial.session,/^[a-f0-9]{64}$/);
  assert.match(initial.appareil,/^[a-f0-9]{64}$/);
  assert.equal(initial.debut,true);
  for (const secret of [e.session.sessionId,compte,e.context.System.device.deviceId,"jeton-fictif"])
    assert.ok(!JSON.stringify(initial).includes(secret));
  e.session.new=false;
  e.request.type="SessionEndedRequest";
  assert.equal(reduire(e,skill).demande.session,initial.session);
  e.context.System.device.deviceId="autre-echo";
  assert.notEqual(reduire(e,skill).demande.appareil,initial.appareil);
  e.context.System.device.deviceId="appareil-fictif";
  e.session.sessionId="session.test.suivante";
  assert.notEqual(reduire(e,skill).demande.session,initial.session);
  assert.equal(reduire(e,skill).demande.appareil,initial.appareil);
  e.session.user.userId="autre-compte";
  assert.notEqual(reduire(e,skill).demande.appareil,initial.appareil);
  for (const invalide of ["",1,"a".repeat(2049)]){
    e.session.sessionId=invalide;
    assert.throws(()=>reduire(e,skill));
  }
});

test("Refus des enveloppes incohérentes, expirées ou antidatées dans le futur", () => {
  for (const modification of [
    {locale:"en-US"}, {type:"AudioPlayer.PlaybackStarted"}, {requestId:""}, {requestId:11},
    {requestId:"a".repeat(257)}, {timestamp:"date fictive"}, {timestamp:null}, {intent:{}},
    {timestamp:new Date(Date.now()+160000).toISOString()},
    {timestamp:new Date(Date.now()-160000).toISOString()}
  ]) {
    const enveloppe = exemple();
    Object.assign(enveloppe.request, modification);
    assert.throws(() => reduire(enveloppe, skill));
  }
  assert.throws(() => reduire(exemple(),"amzn1.ask.skill.autre"));
  for (const session of [{application:{applicationId:"autre"}}, {user:{userId:"autre"}}]) {
    assert.throws(() => reduire({...exemple(),session},skill));
  }
  assert.throws(() => reduire({...exemple(),context:{}},skill));
});

test("Deux arrivées simultanées et une nouvelle tentative ne jouent le titre qu’une fois", async () => {
  const commande = reduire(exemple(),skill);
  const reponse = {version:"1.0",response:{shouldEndSession:true}};
  let appels = 0;
  const envoyer = fileCommandes(async () => { appels++; return reponse; });
  const [une,deux,autre] = await Promise.all([
    envoyer(commande), envoyer(commande), envoyer({...commande,id:"autre"})
  ]);
  assert.deepEqual(une, {statut:200,reponse});
  assert.deepEqual(deux,une);
  assert.equal(autre.statut,503);
  assert.deepEqual(await envoyer(commande),une);
  const conflit = {...commande, demande:{...commande.demande,compte:"autre"}};
  assert.equal((await envoyer(conflit)).statut,400);
  assert.equal(appels,1);
});

test("Une réponse perdue ne provoque aucune répétition d’une commande potentiellement exécutée", async () => {
  let appels = 0;
  const envoyer = fileCommandes(() => { appels++; throw new Error("erreur privée"); });
  const commande = reduire(exemple(),skill);
  const resultat = await envoyer(commande);
  assert.equal(resultat.statut,200);
  assert.match(resultat.reponse.response.outputSpeech.text,/Pas de confirmation/);
  assert.doesNotMatch(JSON.stringify(resultat), /erreur privée/);
  assert.deepEqual(await envoyer(commande),resultat);
  assert.equal(appels,1);
});

const confirmation = {version:"1.0",response:{shouldEndSession:true,
  outputSpeech:{type:"PlainText",text:"Lecture Qobuz demandée."}}};

function simulerPilote(t) {
  t.mock.timers.enable({apis:["setTimeout"]});
  const enfants = [];
  function lancer(programme, args, options, fin) {
    const enfant = {stderr:new EventEmitter(), stdin:new EventEmitter(), killed:false};
    enfant.stdin.end = () => {};
    enfant.kill = () => { enfant.killed = true; enfant.finir(new Error("Expiration fictive")); };
    const expiration = setTimeout(enfant.kill, options.timeout);
    enfant.finir = erreur => {
      clearTimeout(expiration);
      enfant.exitCode = erreur ? 1 : 0;
      fin(erreur, JSON.stringify(confirmation));
    };
    enfants.push(enfant);
    return enfant;
  }
  const envoyer = fileCommandes((demande, repondre) => executer(demande, repondre, lancer));
  return {envoyer, enfants, commande:reduire(exemple(),skill)};
}

test("Une lecture rapide garde la réponse finale même si le pilote a signalé l’envoi", async t => {
  const {envoyer, enfants, commande} = simulerPilote(t);
  const resultat = envoyer(commande);
  await Promise.resolve();
  enfants[0].stderr.emit("data", "STUDIO_LECTURE_1\n");
  t.mock.timers.tick(4699);
  enfants[0].finir();
  assert.deepEqual(await resultat, {statut:200,reponse:confirmation});
  t.mock.timers.tick(20000);
  assert.equal(enfants[0].killed,false);
  assert.deepEqual(await envoyer(commande), {statut:200,reponse:confirmation});
});

test("Après 4700 ms l’avis garde le dialogue ouvert, les doublons et le verrou jusqu’à la fin", async t => {
  const {envoyer, enfants, commande} = simulerPilote(t);
  const autre = {...commande,id:"autre"};
  const resultat = envoyer(commande);
  const doublon = envoyer(commande);
  await Promise.resolve();
  const enfant = enfants[0];
  t.mock.timers.tick(3000);
  enfant.stderr.emit("data", "STUDIO_");
  enfant.stderr.emit("data", "LECTURE_1\n");
  t.mock.timers.tick(1700);
  const avis = await resultat;
  assert.deepEqual(avis, {statut:200,reponse:{version:"1.0",response:{
    shouldEndSession:false,outputSpeech:{type:"PlainText",
      text:"Demande de lecture envoyée. Je n’ai pas encore la confirmation."}
  }}});
  assert.deepEqual(await doublon,avis);
  t.mock.timers.tick(3000);
  assert.equal(enfant.killed,false);
  assert.equal((await envoyer(autre)).statut,503);
  assert.deepEqual(await envoyer(commande),avis);
  assert.equal((await envoyer({...commande,demande:{}})).statut,400);
  assert.equal(enfants.length,1);
  enfant.finir();
  await new Promise(resolve => setImmediate(resolve));
  assert.deepEqual(await envoyer(commande),avis);
  const suite = envoyer(autre);
  await Promise.resolve();
  assert.equal(enfants.length,2);
  enfants[1].finir();
  assert.deepEqual(await suite,{statut:200,reponse:confirmation});
});

test("Un signal tardif ferme le dialogue immédiatement et le délai total reste de 19 secondes", async t => {
  const {envoyer, enfants, commande} = simulerPilote(t);
  const resultat = envoyer(commande);
  await Promise.resolve();
  t.mock.timers.tick(6000);
  const enfant = enfants[0];
  enfant.stderr.emit("data", "STUDIO_LECTURE_0\n");
  const avis = await resultat;
  assert.equal(avis.reponse.response.shouldEndSession,true);
  assert.equal(avis.reponse.response.reprompt,undefined);
  assert.match(avis.reponse.response.outputSpeech.text,/Demande de lecture envoyée/);
  t.mock.timers.tick(12999);
  assert.equal(enfant.killed,false);
  t.mock.timers.tick(1);
  assert.equal(enfant.killed,true);
  await new Promise(resolve => setImmediate(resolve));
  assert.deepEqual(await envoyer(commande),avis);
  const suite = envoyer({...commande,id:"suivante"});
  await Promise.resolve();
  enfants[1].finir();
  assert.equal((await suite).statut,200);
});

test("Aucun délai supplémentaire sans ligne exacte du pilote pour une intention", async t => {
  const {envoyer, enfants, commande} = simulerPilote(t);
  for (const [id, blocs] of [
    ["absent",[]], ["partiel",["STUDIO_LECTURE_1"]], ["autre",["STUDIO_LECTURE_2\n"]],
    ["prefixe",["diagnostic privé\n","STUDIO_LECTURE_1\n"]],
    ["suffixe",["STUDIO_LECTURE_1\ndiagnostic privé"]],
    ["retour",["STUDIO_LECTURE_0\r\n"]], ["ouverture",["STUDIO_LECTURE_1\n"]]
  ]) {
    const demande = id === "ouverture" ? {...commande.demande,type:"LaunchRequest"} : commande.demande;
    const resultat = envoyer({...commande,id,demande});
    await Promise.resolve();
    const enfant = enfants.at(-1);
    for (const bloc of blocs) enfant.stderr.emit("data",bloc);
    t.mock.timers.tick(6699);
    assert.equal(enfant.killed,false,id);
    t.mock.timers.tick(1);
    assert.equal(enfant.killed,true,id);
    const reponse = await resultat;
    assert.match(reponse.reponse.response.outputSpeech.text,/Pas de confirmation/,id);
    assert.doesNotMatch(JSON.stringify(reponse),/privé/);
  }
});

function requete(port, options = {}) {
  const {url=chemin, methode="POST", corps=JSON.stringify(exemple()), entetes={}} = options;
  return new Promise((resolve,reject) => {
    const req = http.request({
      host:"127.0.0.1", port, method:methode, path:url, agent:false,
      headers:{"Content-Type":"application/json;charset=UTF-8", ...entetes}
    }, res => {
      let texte = "";
      res.on("data", bloc => { texte += bloc; });
      res.on("end", () => resolve(options.sonde
        ? [res.statusCode, texte, res.headers["x-studio-sonde"]]
        : [res.statusCode,texte]));
    });
    req.on("error",reject);
    req.end(corps);
  });
}

test("Le serveur réel rejette les requêtes non vérifiées et ne dessert aucun autre chemin", async t => {
  const reseau = t.mock.method(https,"get",() => { throw new Error("Réseau interdit"); });
  const precedentes = new Map(Object.keys(environnement).map(k => [k,process.env[k]]));
  t.after(() => {
    for (const [k,v] of precedentes) {
      if (v === undefined) delete process.env[k];
      else process.env[k] = v;
    }
  });
  Object.assign(process.env,environnement,{STUDIO_ROUTE:"court"});
  assert.throws(() => creerServeur());
  process.env.STUDIO_ROUTE = route;
  const serveur = creerServeur();
  t.after(() => serveur.close());
  serveur.listen(0,"127.0.0.1");
  await once(serveur,"listening");
  const {port,address} = serveur.address();
  assert.equal(address,"127.0.0.1");
  for (const [statut,options] of [
    [404,{url:"/"}], [404,{url:chemin+"?test"}], [405,{methode:"GET",corps:""}],
    [415,{entetes:{"Content-Type":"text/plain"}}], [415,{entetes:{"Content-Encoding":"gzip"}}],
    // Vérifier le rejet sur l'en-tête avant d'envoyer les données. Sous Windows,
    // écrire 65 537 octets pendant la fermeture peut réinitialiser la connexion.
    [413,{entetes:{"Content-Length":"65537"}, corps:""}],
    [413,{entetes:{"Transfer-Encoding":"chunked"}, corps:"x".repeat(65537)}],
    [400,{corps:"{"}], [400,{corps:Buffer.from([255])}],
    [400,{}], [400,{entetes:{SignatureCertChainUrl:"https://example.invalid/echo.api/fictif.pem",
                          "Signature-256":"fictif"}}]
  ]) {
    assert.deepEqual(await requete(port,options),[statut,""]);
  }
  assert.equal(reseau.mock.callCount(),0);
});

test("Le démarrage du programme annonce uniquement le port local", {timeout:5000}, async t => {
  const enfant = spawn(process.execPath,[require.resolve("./relais_pc.js")],{
    env:{...process.env,...environnement},stdio:["ignore","pipe","pipe"],windowsHide:true
  });
  t.after(() => enfant.kill());
  const [sortie] = await once(enfant.stdout,"data");
  assert.match(sortie.toString(),/^READY [1-9]\d{0,4}\r?\n$/);
  const port = Number(sortie.toString().split(" ")[1]);
  assert.deepEqual(await requete(port),[400,""]);
});

test("Une sonde fixe identifie ce relais uniquement sur le chemin associé et reste refusée", async t => {
  const marqueur = "d".repeat(48);
  const config = {...environnement,STUDIO_SONDE:marqueur};
  const avant = new Map(Object.keys(config).map(k => [k,process.env[k]]));
  t.after(() => {
    for (const [k,v] of avant) {
      if (v === undefined) delete process.env[k];
      else process.env[k] = v;
    }
  });
  Object.assign(process.env,config,{STUDIO_SONDE:"court"});
  assert.throws(() => creerServeur());
  process.env.STUDIO_SONDE = marqueur;
  const serveur = creerServeur();
  t.after(() => serveur.close());
  serveur.listen(0,"127.0.0.1");
  await once(serveur,"listening");
  const {port} = serveur.address();
  const probe = {sonde:true,corps:"{}"};
  assert.deepEqual(await requete(port,probe), [400,"",marqueur]);
  assert.deepEqual(await requete(port,{...probe,url:"/"}), [404,"",undefined]);
  assert.deepEqual(await requete(port,{...probe,corps:"{"}), [400,"",undefined]);
  assert.deepEqual(await requete(port,{sonde:true}), [400,"",undefined]);
});

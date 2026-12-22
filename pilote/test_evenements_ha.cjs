"use strict";

// Échanges WebSocket fictifs en mémoire. Aucun accès réseau ni lecteur physique.
const test = require("node:test");
const assert = require("node:assert/strict");
const {configuration, ecouter} = require("./evenements_ha.js");

const config = {adresse:"192.168.10.8", port:8123, jeton:"jeton-fictif",
                evenement:"studio_maison_" + "b".repeat(32)};
const code = "c".repeat(64);
function evenement(modifications={}) {
  return {type:"event", id:1, event:{
    event_type:config.evenement, origin:"LOCAL", context:{id:"contexte-fictif-1",user_id:"prive"},
    data:{code}, time_fired:new Date().toISOString().replace("Z","123+00:00"), ...modifications
  }};
}

function simulation(t, decalage=0) {
  let action, ws;
  const sortis=[], ecrits=[], recus=[];
  t.mock.method(globalThis, "setTimeout", fonction=>{action=fonction;return 0;});
  class Socket extends EventTarget {
    constructor(url) {
      super();
      assert.equal(url,"ws://192.168.10.8:8123/api/websocket");
      ws=this;
    }
    send(data){ecrits.push(JSON.parse(data));}
    recevoir(data){this.dispatchEvent(new MessageEvent("message",{data:JSON.stringify(data)}));}
    close(){this.dispatchEvent(new Event("close"));}
  }
  ecouter({...config,decalage}, m=>recus.push(m), n=>sortis.push(n), Socket);
  return {ws,sortis,ecrits,recus,minuterie:()=>action(),
    connecter(){
      ws.recevoir({type:"auth_required",ha_version:"1"});
      ws.recevoir({type:"auth_ok"});
      ws.recevoir({type:"result",id:1,success:true,result:null});
    }};
}

test("Refuser les destinations externes, URL libres et abonnements aux autres événements",()=>{
  assert.equal(configuration({...config,port:80}).url,"ws://192.168.10.8:80/api/websocket");
  for(const modification of [
    {adresse:"127.0.0.1"}, {adresse:"192.168.0.2@exemple.invalid"}, {adresse:"172.32.0.1"},
    {adresse:"10.1.1.256"}, {adresse:"192.168.1.10:8123"}, {adresse:"https://hote.invalid"},
    {port:8095}, {port:"80"}, {evenement:"*"}, {evenement:"state_changed"},
    {jeton:""}, {jeton:"confidentiel\n"}
  ])assert.throws(()=>configuration({...config,...modification}),/invalide/);
});

test("Authentification puis abonnement exclusif au foyer et sortie minimale",t=>{
  const s=simulation(t);
  assert.deepEqual(s.ecrits,[]);
  s.connecter();
  assert.deepEqual(s.ecrits,[
    {type:"auth",access_token:config.jeton},
    {type:"subscribe_events",id:1,event_type:config.evenement}
  ]);
  for(const invalide of [
    {event_type:"autre"}, {origin:"REMOTE"}, {data:{code,volume:40}}, {data:{code:"inconnu"}},
    {data:{}}, {context:{}}, {time_fired:"non-daté"}, {time_fired:new Date(1).toISOString()},
    {time_fired:new Date(Date.now()+30000).toISOString()}
  ])s.ws.recevoir(evenement(invalide));
  s.ws.recevoir({...evenement(),id:2});
  const evt=evenement();
  s.ws.recevoir(evt);
  assert.deepEqual(s.recus,[{type:"pret"},{type:"ordre",code,id:"contexte-fictif-1",
                                         date:Date.parse(evt.event.time_fired)}]);
  assert.deepEqual(s.sortis,[]);
  s.ws.close();
  s.ws.recevoir(evt);
  assert.equal(s.recus.length,2);
  assert.deepEqual(s.sortis,[1]);
});

test("Horloge de VM décalée, avec rejet d'un ordre périmé après correction",t=>{
  const s=simulation(t,49000);
  s.connecter();
  s.ws.recevoir(evenement({time_fired:new Date(Date.now()+49000).toISOString()}));
  s.ws.recevoir(evenement({time_fired:new Date(Date.now()+31000).toISOString()}));
  assert.equal(s.recus.filter(x=>x.type==="ordre").length,1);
  assert.throws(()=>configuration({...config,decalage:400000}),/invalide/);
});

test("Pas de jeton sans demande d'authentification attendue et pas de commande avant l'abonnement",t=>{
  const s=simulation(t);
  s.ws.recevoir(evenement());
  s.ws.recevoir({type:"auth_required"});
  assert.deepEqual(s.ecrits,[]);
  assert.deepEqual(s.recus,[]);
  assert.deepEqual(s.sortis,[1]);
});

test("Les refus d’authentification ou de droits ne divulguent pas la réponse du serveur",t=>{
  const a=simulation(t);
  a.ws.recevoir({type:"auth_required"});
  a.ws.recevoir({type:"auth_invalid",message:"information privée"});
  assert.deepEqual(a.sortis,[3]);
  assert.deepEqual(a.recus,[]);
  const b=simulation(t);
  b.ws.recevoir({type:"auth_required"});
  b.ws.recevoir({type:"auth_ok"});
  b.ws.recevoir({type:"result",id:1,success:false,error:{message:"information privée"}});
  assert.deepEqual(b.sortis,[4]);
  assert.deepEqual(b.recus,[]);
});

test("Connexion bloquée et battement manquant ferment la socket",t=>{
  const a=simulation(t);
  a.minuterie();
  assert.deepEqual(a.sortis,[1]);
  const b=simulation(t);
  b.connecter();
  b.minuterie();
  assert.deepEqual(b.ecrits.at(-1),{id:2,type:"ping"});
  b.ws.recevoir({type:"pong",id:2});
  assert.deepEqual(b.recus.at(-1),{type:"vivant"});
  b.minuterie();
  assert.deepEqual(b.ecrits.at(-1),{id:3,type:"ping"});
  b.ws.recevoir({type:"pong",id:2});
  b.minuterie();
  assert.deepEqual(b.sortis,[1]);
});

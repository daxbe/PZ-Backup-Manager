/* Dependency-free simulated DOM checks. Run with node test_ui.js. */
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict");
const html=fs.readFileSync(require("node:path").join(__dirname,"interface.html"),"utf8");
const source=html.match(/<script>([\s\S]*?)<\/script>/)[1].replace("__TOKEN__","test").replace("__LANG__","it").replace('translate();$("warning").textContent=warn();refresh();poll();',"");
class Element {
  constructor(){this.children=[];this.textContent="";this.disabled=false;this.open=false;this.attrs={};this.scrollTop=0;this.value="";this.dataset={};this.style={}}
  append(...els){this.children.push(...els)} replaceChildren(){this.children=[];this.scrollTop=0}
  setAttribute(k,v){this.attrs[k]=v} removeAttribute(k){delete this.attrs[k]}
  showModal(){this.open=true} close(){this.open=false} focus(){} select(){}
  setCustomValidity(v){this.validityMessage=v} reportValidity(){}
}
const elements=Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],new Element()]));
const staticElements=[...html.matchAll(/data-en="([^"]+)">([^<]+)</g)].map(m=>{let e=new Element();e.dataset.en=m[1];e.textContent=m[2];return e});
const doc={getElementById:id=>elements[id],createElement:()=>new Element(),querySelectorAll:()=>staticElements,documentElement:{lang:"it"}};
const ctx=vm.createContext({document:doc,console,setTimeout});
vm.runInContext(source,ctx);
vm.runInContext(`
data={saves:[{name:"Muldraugh",modified:"2026-12-19T10:00:00Z"}],backups:[
{id:"manual",name:"Muldraugh",display_name:"Checkpoint",kind:"manuale",created:"2026-12-19T10:00:00Z",bytes:100},
{id:"safe",name:"Muldraugh",kind:"sicurezza",created:"2026-12-19T11:00:00Z",bytes:200}
]};currentVersion=true;translate();render();action=(...args)=>{globalThis.lastAction=args};
`,ctx);
assert.equal(elements.backupCount.textContent,"(1)");assert.equal(elements.safetyCount.textContent,"(1)");
assert.equal(elements.backups.children[0].children[0].textContent,"Checkpoint");
elements.backups.children[0].onclick();assert.equal(elements.rename.disabled,false);
elements.rename.onclick();assert.equal(elements.renameInput.value,"Checkpoint");
elements.renameInput.value="Before the raid";elements.renameForm.onsubmit({preventDefault(){}});
assert.deepEqual(Array.from(ctx.lastAction),["rename","manual","Before the raid"]);
elements.safetyDeleteAll.onclick();assert.match(elements.confirmText.textContent,/irreversibile/);elements.cancel.onclick();
vm.runInContext('lang="en";translate();render();',ctx);
assert.equal(doc.documentElement.lang,"en");
assert(staticElements.some(e=>e.textContent==="Settings"));
assert.match(elements.backups.children[0].children[1].textContent,/Save: Muldraugh/);
elements.safetyDeleteAll.onclick();assert.match(elements.confirmText.textContent,/cannot be undone/);
elements.accept.onclick();assert.deepEqual(Array.from(ctx.lastAction),["delete_all_safety",null]);
vm.runInContext(`
api=async(path,body)=>{
  if(path==="/api/settings"&&body===undefined)return {language:"en",saves:"/saves/Sandbox",backup:"/oldBackup",defaults:{saves:"/default/Sandbox",backup:"/default/Backup"}};
  if(path==="/api/settings"&&body!==undefined){globalThis.sent=body;return {ok:true}}
  if(path==="/api/list")return {version:"2.1.0",language:"it",saves:[],backups:[],free:100,savesPath:"/saves/Sandbox",backupPath:"/newBackup"};
};`,ctx);
(async()=>{
 await elements.settings.onclick();
 assert.equal(elements.settingsDialog.open,true);
 assert.equal(elements.backupInput.value,"/oldBackup");
 elements.defaults.onclick();assert.equal(elements.backupInput.value,"/default/Backup");
 elements.savesInput.value="/saves/Sandbox";elements.backupInput.value="/newBackup";elements.language.value="it";
 await elements.settingsForm.onsubmit({preventDefault(){}});
 assert.equal(ctx.sent.backup,"/newBackup");assert.equal(ctx.sent.language,"it");
 assert.equal(elements.settingsDialog.open,false);
 assert.equal(elements.backupPath.textContent,"/newBackup");
 assert.equal(doc.documentElement.lang,"it");
 console.log("Simulated UI: language, settings, rename, and bulk confirmation passed");
})().catch(err=>{console.error(err);process.exitCode=1});

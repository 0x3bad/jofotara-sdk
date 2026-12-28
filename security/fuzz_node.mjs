// Deterministic, offline, no real submission calls.
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {buildInvoice,parseSubmission} from "../node/index.mjs";
const sample=JSON.parse(readFileSync(new URL("../examples/devkit/invoice.json",import.meta.url)));
let state=2630;
const draw=n=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state%n};
const iterations=Number(process.argv[2]??12000);
if(!Number.isSafeInteger(iterations)||iterations<1||iterations>200000)throw Error("Invalid case count");
const scale=1000000000n;
const format=n=>String(n/scale)+"."+String(n%scale).padStart(9,"0");
for(let i=0;i<iterations;i++){
 if(i%2===0){
   const x=structuredClone(sample),q=draw(1000)+1,p=draw(1000)+1,d=draw(q*p+1),rate=[0,1,2,3,4,5,7,8,10,16][draw(10)];
   x.buyer={name:"Synthetic"};Object.assign(x.lines[0],{quantity:String(q),unitPrice:String(p),discount:String(d),rate:String(rate),category:rate?"S":"O"});
   let expected=BigInt(q*p-d)*scale;expected+=(expected*BigInt(rate)+50n)/100n;
   const xml=buildInvoice(x);assert.ok(xml.includes(">"+format(expected)+"</cbc:PayableAmount>"));
 }else{
   const flags=[false,true,null,"false",0,[],{}],sim=flags[draw(flags.length)],official=flags[draw(flags.length)],qr=["mock","SIMULATED-NOT-OFFICIAL","",null][draw(4)];
   assert.equal(parseSubmission(200,{EINV_STATUS:"SUBMITTED",EINV_QR:qr,simulated:sim,official}).accepted,sim===false&&official===true&&qr==="mock");
 }
}
console.log("PASS Node fuzz: "+iterations+" cases; deterministic seed 2630");

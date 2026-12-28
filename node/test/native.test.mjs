import {test} from "node:test";
import assert from "node:assert/strict";
import {spawnSync} from "node:child_process";
import {readFileSync} from "node:fs";
import {fileURLToPath} from "node:url";
import {buildInvoice,PROFILES,CURRENCIES,parseSubmission,ProductionClient} from "../index.mjs";
const root=fileURLToPath(new URL("../../",import.meta.url));
const sample=JSON.parse(readFileSync(new URL("../../examples/devkit/invoice.json",import.meta.url)));
test("native builders match independent Python profile validator",()=>{
 const invoices=[];for(const profile of PROFILES)for(const currency of CURRENCIES){
  const i=structuredClone(sample);i.profile=profile;i.currency=currency;i.buyer={name:"Buyer",id:"00000000",idScheme:"TN"};i.lines[0].rate="0";i.lines[0].category="O";invoices.push(buildInvoice(i));
 }
 const p=spawnSync("python3",["-c","import sys,json;from jofotara_devkit.validator import validate; docs=json.load(sys.stdin);bad=[r.to_dict() for x in docs if not (r:=validate(x)).valid];print(json.dumps(bad));sys.exit(bool(bad))"],{cwd:root,env:{...process.env,PYTHONPATH:root+"/python"},input:JSON.stringify(invoices),encoding:"utf8"});
 assert.equal(p.status,0,p.stdout+p.stderr);assert.equal(invoices.length,648);
});
test("native general, returns, consumer",()=>{
 const xml=buildInvoice(sample);assert.match(xml,/>22\.040000000<\/cbc:PayableAmount>/);
 const r=structuredClone(sample);r.lines[0].consumerPrice="12";assert.match(buildInvoice(r),/>22\.840000000<\/cbc:PayableAmount>/);
 r.id="R";r.uuid="22222222-2222-4222-8222-222222222222";r.returnReference={id:sample.id,uuid:sample.uuid,originalTotal:"30",reason:"return"};assert.match(buildInvoice(r),/>381<\/cbc:InvoiceTypeCode>/);
});
test("production explicit, parsing does not accept simulated response",()=>{
 assert.throws(()=>new ProductionClient({clientId:"a",secretKey:"b"}));
 assert.equal(parseSubmission(200,{EINV_STATUS:"SUBMITTED",EINV_QR:"fake",simulated:true}).accepted,false);
 assert.equal(parseSubmission(200,{EINV_STATUS:"NOT_SUBMITTED",EINV_QR:"fake"}).accepted,false);
});

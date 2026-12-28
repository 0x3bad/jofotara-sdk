import {test} from "node:test";
import assert from "node:assert/strict";
import {ProductionClient,parseSubmission,DevKitClient} from "../index.mjs";

test("credentials and explicit live authorization",()=>{
  for(const secretKey of ["","bad\r\nInjected:yes","bad\x00","bad\x7f"])
    assert.throws(()=>new ProductionClient({clientId:"dummy",secretKey,live:true}));
  assert.throws(()=>new ProductionClient({clientId:"dummy",secretKey:"dummy",live:false}));
});
test("forged and simulated responses never accepted",()=>{
  for(const extra of [{official:false},{simulated:true},{simulated:"true"},{EINV_QR:"SIMULATED-NOT-OFFICIAL"}])
    assert.equal(parseSubmission(200,{EINV_STATUS:"SUBMITTED",EINV_QR:"mock",...extra}).accepted,false);
});
test("unsafe XML blocks before fetch; no production request",async(t)=>{
  const mock=t.mock.method(globalThis,"fetch",async()=>{throw Error("unexpected network call")});
  const client=new ProductionClient({clientId:"dummy",secretKey:"dummy",live:true});
  for(const xml of ["","<!DOCTYPE Invoice><Invoice/>","<!ENTITY e SYSTEM 'file:///nonexistent'>","\x00","x".repeat(2*1024*1024+1)]) {
    await assert.rejects(client.submitXml(xml),/Unsafe XML/);
  }
  assert.equal(mock.mock.callCount(),0);
});
test("oversized fake response blocked locally",async(t)=>{
  t.mock.method(globalThis,"fetch",async()=>new Response(new Uint8Array(16*1024*1024+1)));
  await assert.rejects(new DevKitClient().validate("<Invoice/>"),/Response too large/);
});

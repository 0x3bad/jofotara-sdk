import {test,before,after} from "node:test";
import assert from "node:assert/strict";
import {spawn} from "node:child_process";
import {readFileSync} from "node:fs";
import {fileURLToPath} from "node:url";
import {DevKitClient} from "../index.mjs";
const root=fileURLToPath(new URL("../../",import.meta.url));
const sample=JSON.parse(readFileSync(new URL("../../examples/devkit/invoice.json",import.meta.url),"utf8"));
let server,client;
before(async()=>{
  server=spawn("python3",["-m","jofotara_devkit.cli","serve","--port","0"],{cwd:root,env:{...process.env,PYTHONPATH:root+"/python"},stdio:["ignore","pipe","pipe"]});
  const url=await new Promise((resolve,reject)=>{
    const timer=setTimeout(()=>reject(Error("Mock server startup timeout")),5000);
    let buffer="";
    server.stdout.on("data",chunk=>{buffer+=chunk;const match=buffer.match(/http:\/\/127\.0\.0\.1:\d+/);if(match){clearTimeout(timer);resolve(match[0])}});
    server.on("error",e=>{clearTimeout(timer);reject(e)});
    server.on("exit",code=>{clearTimeout(timer);reject(Error("server exited "+code))});
  });
  client=new DevKitClient(url);
});
after(()=>{server?.kill()});
test("reject nonlocal and government URLs",()=>{
  for(const url of ["https://backend.jofotara.gov.jo/core/invoices/","http://localhost:8765","http://127.0.0.1:8765/path","http://user:pass@127.0.0.1:8765","http://127.0.0.1:8765/?x=1"])
    assert.throws(()=>new DevKitClient(url));
});
test("build and validate XML with Arabic content",async()=>{
  const xml=await client.build(sample);
  assert.match(xml,/قهوة/);
  const r=await client.validate(xml);
  assert.equal(r.valid,true);assert.equal(r.official,false);assert.equal(r.totals.total,"22.040000000");
});
test("local duplicate does not count as official",async()=>{
  const xml=await client.build(sample);
  const one=await client.simulate(xml),two=await client.simulate(xml);
  assert.equal(one.EINV_STATUS,"SUBMITTED");
  assert.equal(two.EINV_STATUS,"ALREADY_SUBMITTED");
  assert.equal(one.accepted,false); assert.equal(two.accepted,false);
});
test("invalid XML rejected locally",async()=>{
  const r=await client.simulate("<bad/>");
  assert.equal(r.httpStatus,400);assert.equal(r.accepted,false);
});
test("bilingual error guidance",async()=>{
  const r=await client.explain("NOT_SUBMITTED");assert.match(r.guidance_ar,/راجع/);assert.equal(r.official,false);
});

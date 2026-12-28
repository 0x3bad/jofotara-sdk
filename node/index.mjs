// Bound response bytes before JSON decoding; a malicious or unavailable endpoint
// must not cause unbounded buffering.
async function readJson(response) {
  const max = 16*1024*1024;
  if (!response.body) throw Error("Missing response body");
  const reader=response.body.getReader(), parts=[];
  let size=0;
  try {
    for (;;) {
      const {done,value}=await reader.read();
      if(done) break;
      size+=value.byteLength;
      if(size>max) { await reader.cancel(); throw Error("Response too large; outcome unknown"); }
      parts.push(value);
    }
  } finally { reader.releaseLock(); }
  return JSON.parse(Buffer.concat(parts,size).toString("utf8"));
}
/** Loopback-only client: intentionally has no government submission method. */
export class DevKitClient {
  #origin;
  constructor(origin = "http://127.0.0.1:8765") {
    const url = new URL(origin);
    if (url.protocol !== "http:" || url.hostname !== "127.0.0.1" || !url.port ||
        url.username || url.password || url.pathname !== "/" || url.search || url.hash) {
      throw new Error("Simulator URL must be http://127.0.0.1:<port>");
    }
    this.#origin = url.origin;
  }
  async #post(path, body, headers = {}) {
    const response = await fetch(this.#origin + path, {
      method: "POST", redirect: "error", signal: AbortSignal.timeout(10000),
      headers: {"Content-Type":"application/json", ...headers},
      body: JSON.stringify(body)
    });
    const data = await readJson(response);
    if (data.official === true) throw new Error("Invalid simulator response");
    return {status:response.status, data};
  }
  async build(invoice) {
    const {status,data} = await this.#post("/build",invoice);
    if (status !== 200 || typeof data.xml !== "string" || data.simulated !== true) throw new Error("Local build failed");
    return data.xml;
  }
  async validate(xml) {
    const {status,data} = await this.#post("/validate",{xml});
    if (status !== 200 || data.official !== false || typeof data.valid !== "boolean") throw new Error("Local validation failed");
    return data;
  }
  async explain(code,message="") {
    const {status,data} = await this.#post("/explain",{code,message});
    if (status!==200 || data.official!==false) throw new Error("Local explanation failed");
    return data;
  }
  async simulate(xml) {
    if (typeof xml !== "string") throw new TypeError("XML must be a string");
    const {status,data} = await this.#post("/core/invoices/",{invoice:Buffer.from(xml,"utf8").toString("base64")},{"Client-Id":"mock-client","Secret-Key":"mock-secret"});
    if (data.simulated !== true || data.official !== false) throw new Error("Non-simulator response rejected");
    return {...data,httpStatus:status,accepted:false};
  }
}

export {buildInvoice,PROFILES,CURRENCIES} from "./builder.mjs";
export function parseSubmission(httpStatus,data) {
  if(!data || typeof data.EINV_STATUS!=="string") throw Error("Unknown submission outcome");
  const accepted=httpStatus===200&&["SUBMITTED","ALREADY_SUBMITTED"].includes(data.EINV_STATUS)&&typeof data.EINV_QR==="string"&&Boolean(data.EINV_QR.trim())&&(data.simulated===undefined||data.simulated===false)&&(data.official===undefined||data.official===true)&&data.EINV_QR.trim()!=="SIMULATED-NOT-OFFICIAL";
  return {...data,httpStatus,accepted};
}
/** Explicit production only; no automatic retries. Never used in tests. */
export class ProductionClient {
  #headers;
  constructor({clientId,secretKey,live=false}={}){
    if(live!==true||typeof clientId!=="string"||typeof secretKey!=="string"||!clientId||!secretKey||/[\s\x00-\x1f\x7f]/.test(clientId+secretKey))throw Error("Explicit live authorization and credentials required");
    this.#headers={"Client-Id":clientId,"Secret-Key":secretKey,"Content-Type":"application/json"};
  }
  async submitXml(xml){
    if(typeof xml!=="string"||!xml.trim()||Buffer.byteLength(xml)>2*1024*1024||/<!\s*(?:DOCTYPE|ENTITY)|\x00/i.test(xml))throw Error("Unsafe XML");
    const response=await fetch("https://backend.jofotara.gov.jo/core/invoices/",{method:"POST",redirect:"error",signal:AbortSignal.timeout(30000),headers:this.#headers,body:JSON.stringify({invoice:Buffer.from(xml).toString("base64")})});
    const data=await readJson(response);
    return parseSubmission(response.status,data);
  }
}

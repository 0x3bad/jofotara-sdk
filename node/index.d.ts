export type Profile = `${0|1|2|3|4|5}${1|2}${1|2|3}`;
export const PROFILES: readonly Profile[];
export const CURRENCIES: readonly string[];
export interface InvoiceLine {
  name: string; quantity: string; unitPrice: string;
  rate?: string; category?: "S" | "Z" | "O"; discount?: string; specialTax?: string; consumerPrice?: string;
}
export interface Invoice {
  id: string; uuid: string; issueDate: string; counter: number; profile: Profile; currency?: string;
  seller: {name: string; taxId: string; incomeSource: string};
  buyer?: {name: string; id?: string; idScheme?: "TN" | "NIN" | "PN"};
  returnReference?: {id: string; uuid: string; originalTotal: string; reason: string};
  note?: string; lines: InvoiceLine[];
}
export interface Issue {code: string; path: string; message_en: string; message_ar: string}
export interface ValidationResult {valid:boolean; official:false; scope:string; issues:Issue[]; totals:Record<string,string>}
export interface SimulationResult {simulated:true; official:false; accepted:false; httpStatus:number; EINV_STATUS:string; EINV_QR:string|null; EINV_NUM:string|null; EINV_INV_UUID:string|null; validation_issues:Issue[]}
export interface Explanation {code:string; guidance_en:string; guidance_ar:string; official:false}
export declare class DevKitClient {
  constructor(origin?: string);
  build(invoice: Invoice): Promise<string>;
  validate(xml: string): Promise<ValidationResult>;
  explain(code: string, message?: string): Promise<Explanation>;
  simulate(xml: string): Promise<SimulationResult>;
}

export declare function buildInvoice(invoice: Invoice): string;
export declare function parseSubmission(httpStatus:number,data:Record<string,unknown>): Record<string,unknown> & {accepted:boolean;httpStatus:number};
export declare class ProductionClient { constructor(options:{clientId:string;secretKey:string;live:true}); submitXml(xml:string):Promise<Record<string,unknown>&{accepted:boolean;httpStatus:number}>; }

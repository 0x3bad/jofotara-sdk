package jofotara
import("bytes";"context";"encoding/base64";"encoding/json";"errors";"io";"net/http";"strings";"time";"unicode";xmlpkg "encoding/xml";"unicode/utf8")
const Endpoint="https://backend.jofotara.gov.jo/core/invoices/"
type Result struct{HTTPStatus int;Status string;QR string;Accepted bool;Raw map[string]any}
func ParseSubmission(status int,data []byte)(Result,error){
 var raw map[string]any;if e:=json.Unmarshal(data,&raw);e!=nil{return Result{},e};s,ok:=raw["EINV_STATUS"].(string);if !ok{return Result{},errors.New("unknown submission outcome")}
 qr,_:=raw["EINV_QR"].(string);sim,hasSim:=raw["simulated"]; official,hasOfficial:=raw["official"]
 return Result{status,s,qr,status==200&&(s=="SUBMITTED"||s=="ALREADY_SUBMITTED")&&strings.TrimSpace(qr)!=""&&(!hasSim||sim==false)&&(!hasOfficial||official==true)&&strings.TrimSpace(qr)!="SIMULATED-NOT-OFFICIAL",raw},nil
}
type ProductionClient struct{clientID,secret string;http *http.Client}
func(c *ProductionClient)String()string{return "ProductionClient([REDACTED])"}
func(c *ProductionClient)GoString()string{return c.String()}
func NewProductionClient(id,secret string,live bool)(*ProductionClient,error){
 if !live||id==""||secret==""||strings.IndexFunc(id+secret,func(r rune)bool{return unicode.IsSpace(r)||unicode.IsControl(r)})>=0{return nil,errors.New("explicit authorization and credentials required")}
 return &ProductionClient{id,secret,&http.Client{Timeout:30*time.Second,Transport:&http.Transport{Proxy:nil},CheckRedirect:func(*http.Request,[]*http.Request)error{return http.ErrUseLastResponse}}},nil
}
func(c *ProductionClient)SubmitXML(ctx context.Context,xml string)(Result,error){
 if c==nil||c.http==nil{return Result{},errors.New("uninitialized production client")}
 if !utf8.ValidString(xml)||len(xml)>2*1024*1024||strings.Contains(strings.ToUpper(xml),"<!DOCTYPE")||strings.Contains(strings.ToUpper(xml),"<!ENTITY")||strings.ContainsRune(xml,0){return Result{},errors.New("unsafe XML")}
 var root struct { XMLName xmlpkg.Name }; if e:=xmlpkg.Unmarshal([]byte(xml),&root);e!=nil||root.XMLName.Space!="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"||root.XMLName.Local!="Invoice"{return Result{},errors.New("Expected UBL Invoice XML")}
 body,_:=json.Marshal(map[string]string{"invoice":base64.StdEncoding.EncodeToString([]byte(xml))})
 req,e:=http.NewRequestWithContext(ctx,http.MethodPost,Endpoint,bytes.NewReader(body));if e!=nil{return Result{},e};req.Header.Set("Client-Id",c.clientID);req.Header.Set("Secret-Key",c.secret);req.Header.Set("Content-Type","application/json")
 resp,e:=c.http.Do(req);if e!=nil{return Result{},e};defer resp.Body.Close();data,e:=io.ReadAll(io.LimitReader(resp.Body,16*1024*1024+1));if e!=nil||len(data)>16*1024*1024{return Result{},errors.New("oversized or unreadable response; outcome unknown")};return ParseSubmission(resp.StatusCode,data)
}

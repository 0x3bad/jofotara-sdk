package jofotara
import("bytes";"encoding/json";"fmt";"os";"os/exec";"strings";"testing")
func sample(t *testing.T)Invoice{t.Helper();b,e:=os.ReadFile("../examples/devkit/invoice.json");if e!=nil{t.Fatal(e)};var i Invoice;if e=json.Unmarshal(b,&i);e!=nil{t.Fatal(e)};return i}
func TestBuild(t *testing.T){xml,e:=BuildInvoice(sample(t));if e!=nil||!strings.Contains(xml,">22.040000000</cbc:PayableAmount>"){t.Fatal(e,xml)}}
func TestExpandedProfiles(t *testing.T){
 docs:=[]string{};for s:=0;s<6;s++{for p:=1;p<=2;p++{for k:=1;k<=3;k++{for _,currency:=range strings.Fields(currencies){
 i:=sample(t);i.Profile=fmt.Sprintf("%d%d%d",s,p,k);i.Currency=currency;i.Buyer=&Buyer{Name:"Buyer",ID:"00000000",IDScheme:"TN"};i.Lines[0].Rate="0";i.Lines[0].Category="O";doc,e:=BuildInvoice(i);if e!=nil{t.Fatal(e)};docs=append(docs,doc)
 }}}}
 data,_:=json.Marshal(docs);cmd:=exec.Command("python3","-c","import sys,json;from jofotara_devkit.validator import validate; bad=[r.to_dict() for x in json.load(sys.stdin) if not (r:=validate(x)).valid];print(json.dumps(bad));sys.exit(bool(bad))");cmd.Env=append(os.Environ(),"PYTHONPATH=../python");cmd.Stdin=bytes.NewReader(data);out,e:=cmd.CombinedOutput();if e!=nil{t.Fatal(e,string(out))}
 if len(docs)!=648{t.Fatal(len(docs))}
}
func TestConsumer(t *testing.T){i:=sample(t);i.Lines[0].ConsumerPrice="12";xml,e:=BuildInvoice(i);if e!=nil||!strings.Contains(xml,">22.840000000</cbc:PayableAmount>"){t.Fatal(e,xml)}}
func TestInvalid(t *testing.T){i:=sample(t);i.Lines[0].Discount="100";if _,e:=BuildInvoice(i);e==nil{t.Fatal("expected failure")}}
func TestProductionGuard(t *testing.T){if _,e:=NewProductionClient("dummy","dummy",false);e==nil{t.Fatal("expected failure")};r,e:=ParseSubmission(200,[]byte(`{"EINV_STATUS":"SUBMITTED","EINV_QR":"fake","simulated":true}`));if e!=nil||r.Accepted{t.Fatal(e,r)}}
func TestSecurity(t *testing.T){
 for _,secret:=range []string{"","x\r\nInjected:yes","x\x00","x\x7f"}{if _,e:=NewProductionClient("id",secret,true);e==nil{t.Fatal("accepted bad credential")}}
 for _,body:=range []string{`{"EINV_STATUS":"SUBMITTED","EINV_QR":"fake","official":false}`,`{"EINV_STATUS":"SUBMITTED","EINV_QR":"SIMULATED-NOT-OFFICIAL"}`,`{"EINV_STATUS":"SUBMITTED","EINV_QR":"fake","simulated":"true"}`}{r,e:=ParseSubmission(200,[]byte(body));if e!=nil||r.Accepted{t.Fatal("accepted fake response")}}
}

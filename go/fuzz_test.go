package jofotara

import (
 "encoding/json"
 "encoding/xml"
 "os"
 "testing"
)

func FuzzParseSubmission(f *testing.F) {
 f.Add([]byte(`{"EINV_STATUS":"SUBMITTED","EINV_QR":"SIMULATED-NOT-OFFICIAL","official":false}`))
 f.Add([]byte(`{"EINV_STATUS":"SUBMITTED","EINV_QR":"dummy","simulated":true}`))
 f.Add([]byte(`null`))
 f.Fuzz(func(t *testing.T, data []byte) {
  if len(data)>65536 {t.Skip()}
  result,err:=ParseSubmission(200,data)
  if err!=nil||!result.Accepted{return}
  if result.Status!="SUBMITTED"&&result.Status!="ALREADY_SUBMITTED"{t.Fatal("incorrect acceptance")}
  if result.QR==""||result.QR=="SIMULATED-NOT-OFFICIAL"{t.Fatal("invalid QR accepted")}
  for key,expected:=range map[string]bool{"official":true,"simulated":false}{
   if value,ok:=result.Raw[key];ok{ b,isBool:=value.(bool);if !isBool||b!=expected{t.Fatal("invalid acceptance flag")} }
  }
 })
}

func FuzzBuildInvoice(f *testing.F) {
 data,err:=os.ReadFile("../examples/devkit/invoice.json");if err!=nil{f.Fatal(err)}
 f.Add(data)
 f.Add([]byte(`{"profile":"012","lines":[]}`))
 f.Fuzz(func(t *testing.T, data []byte) {
  if len(data)>65536{t.Skip()}
  var i Invoice
  if json.Unmarshal(data,&i)!=nil{return}
  out,err:=BuildInvoice(i);if err!=nil{return}
  var root struct{ XMLName xml.Name }
  if err:=xml.Unmarshal([]byte(out),&root);err!=nil||root.XMLName.Local!="Invoice"{t.Fatal("builder generated invalid XML",err)}
 })
}

# JoFotara Go SDK
Go 1.22+, standard library only. Compiled and passed offline GitHub Actions tests.
```go
package main
import (
 "fmt"
 jofotara "github.com/0x3bad/jofotara-sdk/go"
)
func main() {
 xml, err := jofotara.BuildInvoice(jofotara.Invoice{ID:"DEMO-1", UUID:"11111111-1111-4111-8111-111111111111", IssueDate:"2026-12-28", Counter:1, Profile:"012", Seller:jofotara.Seller{Name:"Demo",TaxID:"00000000",IncomeSource:"0000000"}, Lines:[]jofotara.Line{{Name:"Demo",Quantity:"1",UnitPrice:"10",Rate:"16",Category:"S"}}})
 if err != nil { panic(err) }; fmt.Println(xml)
}
```
Run go test ./... in this directory. Do not use the live client for testing.

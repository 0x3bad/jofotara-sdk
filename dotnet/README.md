# JoFotara .NET SDK
.NET 8, no third-party package dependencies. Compiled and passed offline GitHub Actions tests.
```csharp
using JoFotaraSdk;
var invoice = new Invoice("DEMO-1","11111111-1111-4111-8111-111111111111","2026-12-28",1,"012",
 new Seller("Demo","00000000","0000000"),
 new [] { new Line("Demo","1","10","16","S") });
Console.WriteLine(InvoiceBuilder.Build(invoice));
```
Run dotnet run --project JoFotaraSdk.Tests/JoFotaraSdk.Tests.csproj. Do not use the live client for testing.

# .NET bridge contract

This directory contains the Autodesk-independent wire contract shared by future
Civil 3D host adapters. It deliberately references no Autodesk assemblies, so
the protocol can be built and tested on Windows and Linux CI.

## Targets

- `net8.0`: candidate runtime for Civil 3D 2026 installations using the .NET 8 host.
- `net10.0`: candidate runtime for Civil 3D 2026 updates using the .NET 10 host and Civil 3D 2027.

The Civil 3D 2026 runtime must be detected from the installed product/update and
its actual managed API assemblies. Do not select a runtime from the year alone.
This library is not itself a Civil 3D plugin and does not prove Autodesk-host
compatibility.

## Build and test

From the repository root:

```powershell
dotnet build bridge-dotnet/Rrcm.Bridge.Contracts/Rrcm.Bridge.Contracts.csproj -c Release
dotnet run --project bridge-dotnet/Rrcm.Bridge.Contracts.Tests/Rrcm.Bridge.Contracts.Tests.csproj -c Release -f net8.0
dotnet run --project bridge-dotnet/Rrcm.Bridge.Contracts.Tests/Rrcm.Bridge.Contracts.Tests.csproj -c Release -f net10.0
```

The protocol currently accepts only four read operations: drawing information,
COGO points, surfaces and parcels. Writes are not represented by this contract.
The host adapter must still validate the active document, execute reads on the
Civil 3D application context, and return the exact versioned JSON envelope.

No Autodesk DLLs, drawings, customer data, or credentials belong in this folder.

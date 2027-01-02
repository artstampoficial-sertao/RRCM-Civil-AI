using Rrcm.Bridge.Contracts;
using System.Text.Json;

static void Check(bool condition, string message)
{
    if (!condition) throw new Exception("FAIL: " + message);
    Console.WriteLine("PASS: " + message);
}

static void Rejects(Action action, string message)
{
    try { action(); }
    catch (Exception) { Console.WriteLine("PASS: " + message); return; }
    throw new Exception("FAIL: " + message + " (accepted invalid input)");
}

Check(BridgeRequest.Create(2026, ReadOperation.ListPoints).Operation == "list_points", "2026 read operation mapping");
Check(BridgeRequest.Create(2027, ReadOperation.ListSurfaces).Version == 2027, "2027 version preserved");
Check(BridgeProtocol.PortFor(2026) == 18726 && BridgeProtocol.PortFor(2027) == 18727, "version-specific ports");
Rejects(() => BridgeRequest.EnsureVersion(2025), "unsupported Civil version rejected");
Rejects(() => BridgeRequest.Create(2026, (ReadOperation)999), "undefined request operation rejected");

var info = BridgeProtocol.ParseReadResponse(
    """{"version":2026,"ok":true,"data":{"name":"SYNTHETIC.dwg"}}""",
    2026, ReadOperation.DocumentInfo);
Check(info.Data.GetProperty("name").GetString() == "SYNTHETIC.dwg", "drawing info object accepted");

var points = BridgeProtocol.ParseReadResponse(
    """{"version":2027,"ok":true,"data":[{"number":1,"easting":10.0}]}""",
    2027, ReadOperation.ListPoints);
Check(points.Data.GetArrayLength() == 1, "COGO point array accepted");

Rejects(() => BridgeProtocol.ParseReadResponse(
    """{"version":2027,"ok":true,"data":[]}""", 2026, ReadOperation.ListPoints),
    "cross-version response rejected");
Rejects(() => BridgeProtocol.ParseReadResponse(
    """{"version":2026,"ok":false,"data":[]}""", 2026, ReadOperation.ListPoints),
    "failed response rejected");
Rejects(() => BridgeProtocol.ParseReadResponse(
    """{"version":2026,"ok":true}""", 2026, ReadOperation.ListPoints),
    "missing data rejected");
Rejects(() => BridgeProtocol.ParseReadResponse(
    """{"version":2026,"ok":true,"data":{}}""", 2026, ReadOperation.ListPoints),
    "wrong result shape rejected");
Rejects(() => BridgeProtocol.ParseReadResponse(
    """[]""", 2026, ReadOperation.ListPoints),
    "non-object envelope rejected");

// Validate every collection operation independently, not just COGO points.
Rejects(() => BridgeProtocol.ParseReadResponse(
    """{"version":2026,"ok":true,"data":[]}""", 2026, ReadOperation.DocumentInfo),
    "document info array rejected");
Rejects(() => BridgeProtocol.ParseReadResponse(
    """{"version":2026,"ok":true,"data":{}}""", 2026, ReadOperation.ListSurfaces),
    "surface object rejected");
Rejects(() => BridgeProtocol.ParseReadResponse(
    """{"version":2027,"ok":true,"data":{}}""", 2027, ReadOperation.ListParcels),
    "parcel object rejected");
Rejects(() => BridgeProtocol.ParseReadResponse(
    """{"version":2027,"ok":true,"data":null}""", 2027, ReadOperation.ListPoints),
    "null collection rejected");
Rejects(() => BridgeProtocol.ParseReadResponse(
    """{"version":2026,"ok":true,"data":[}""", 2026, ReadOperation.ListPoints),
    "malformed JSON rejected");
Rejects(() => BridgeProtocol.ParseReadResponse(
    """{"version":2026,"ok":true,"data":[]}""", 2026, (ReadOperation)999),
    "undefined response operation rejected");


var legacy2026 = Civil3DRuntimeProfile.Resolve(2026, 8);
Check(legacy2026.TargetFramework == "net8.0-windows", "Civil 3D 2026 on .NET 8 selects net8 adapter");
var updated2026 = Civil3DRuntimeProfile.Resolve(2026, 10);
Check(updated2026.TargetFramework == "net10.0-windows", "updated Civil 3D 2026 on .NET 10 selects net10 adapter");
var civil2027 = Civil3DRuntimeProfile.Resolve(2027, 10);
Check(civil2027.TargetFramework == "net10.0-windows", "Civil 3D 2027 selects net10 adapter");
Rejects(() => Civil3DRuntimeProfile.Resolve(2027, 8), "Civil 3D 2027 rejects .NET 8");
Rejects(() => Civil3DRuntimeProfile.Resolve(2026, 9), "Civil 3D 2026 rejects unknown runtime");
Rejects(() => Civil3DRuntimeProfile.Resolve(2025, 10), "unsupported Civil release rejects runtime profile");

Console.WriteLine("All bridge contract checks passed.");

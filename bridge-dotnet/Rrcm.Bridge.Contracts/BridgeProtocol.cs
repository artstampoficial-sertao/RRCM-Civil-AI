using System.Text.Json;

namespace Rrcm.Bridge.Contracts;

public enum ReadOperation
{
    DocumentInfo,
    ListPoints,
    ListSurfaces,
    ListParcels
}

public sealed record BridgeRequest(int Version, string Operation)
{
    public static BridgeRequest Create(int version, ReadOperation operation)
    {
        EnsureVersion(version);
        return new BridgeRequest(version, operation switch
        {
            ReadOperation.DocumentInfo => "document_info",
            ReadOperation.ListPoints => "list_points",
            ReadOperation.ListSurfaces => "list_surfaces",
            ReadOperation.ListParcels => "list_parcels",
            _ => throw new ArgumentOutOfRangeException(nameof(operation), "Unsupported read operation.")
        });
    }

    public static void EnsureVersion(int version)
    {
        if (version is not (2026 or 2027))
            throw new ArgumentOutOfRangeException(nameof(version), "Only Civil 3D 2026 and 2027 are supported.");
    }
}

public sealed record BridgeResponse(int Version, bool Ok, JsonElement Data);

public static class BridgeProtocol
{
    public static BridgeResponse ParseReadResponse(
        string json, int expectedVersion, ReadOperation operation)
    {
        // Validate the enum before parsing untrusted response data. A casted
        // undefined enum value must never silently fall through to Array.
        _ = BridgeRequest.Create(expectedVersion, operation);
        using var document = JsonDocument.Parse(json);
        var root = document.RootElement;

        if (root.ValueKind != JsonValueKind.Object)
            throw new InvalidDataException("Bridge response must be a JSON object.");

        if (!root.TryGetProperty("version", out var versionNode) ||
            !versionNode.TryGetInt32(out var version) || version != expectedVersion)
            throw new InvalidDataException("Bridge version mismatch.");

        if (!root.TryGetProperty("ok", out var okNode) ||
            okNode.ValueKind != JsonValueKind.True)
            throw new InvalidDataException("Bridge read failed.");

        if (!root.TryGetProperty("data", out var data))
            throw new InvalidDataException("Bridge response is missing data.");

        var expectedKind = operation == ReadOperation.DocumentInfo
            ? JsonValueKind.Object
            : JsonValueKind.Array;
        if (data.ValueKind != expectedKind)
            throw new InvalidDataException($"Invalid data shape for {operation}; expected {expectedKind}.");

        return new BridgeResponse(version, true, data.Clone());
    }

    public static int PortFor(int version) => version switch
    {
        2026 => 18726,
        2027 => 18727,
        _ => throw new ArgumentOutOfRangeException(nameof(version))
    };
}

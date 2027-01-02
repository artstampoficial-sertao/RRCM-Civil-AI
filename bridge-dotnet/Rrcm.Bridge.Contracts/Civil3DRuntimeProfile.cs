namespace Rrcm.Bridge.Contracts;

/// <summary>
/// Selects the adapter target from the runtime actually reported by the host.
/// Do not infer the runtime from the Civil 3D year alone: 2026 installations
/// can run either .NET 8 or .NET 10 depending on their update level.
/// </summary>
public sealed record Civil3DRuntimeProfile(
    int CivilVersion,
    int RuntimeMajor,
    string TargetFramework)
{
    public static Civil3DRuntimeProfile Resolve(int civilVersion, int runtimeMajor)
    {
        if (civilVersion is not (2026 or 2027))
            throw new ArgumentOutOfRangeException(nameof(civilVersion),
                "Only Civil 3D 2026 and 2027 are supported.");

        var supported = civilVersion switch
        {
            2026 => runtimeMajor is 8 or 10,
            2027 => runtimeMajor == 10,
            _ => false
        };

        if (!supported)
            throw new ArgumentOutOfRangeException(nameof(runtimeMajor),
                $"Unsupported .NET {runtimeMajor} runtime for Civil 3D {civilVersion}.");

        return new Civil3DRuntimeProfile(
            civilVersion,
            runtimeMajor,
            $"net{runtimeMajor}.0-windows");
    }
}

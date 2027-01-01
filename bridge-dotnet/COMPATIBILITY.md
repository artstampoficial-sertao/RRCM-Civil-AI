# Civil 3D runtime compatibility

This matrix follows Autodesk's current Civil 3D 2026 managed .NET compatibility documentation.

| Host | Required target framework | Notes |
|---|---|---|
| Civil 3D 2026 through Update 1.1 (2026.2.1) | `.NET 8.0-windows` | Use the matching 2026 managed assemblies. |
| Civil 3D 2026 Update 1.2 (2026.2.2) and later | `.NET 10.0-windows` | The 2026 product update changes the supported runtime. |
| Civil 3D 2027 | `.NET 10.0-windows` | Use the matching 2027 managed assemblies. |

Do not select a plugin solely from the marketing year shown in the product name.
The installer/diagnostic must identify the installed product update and inspect
the matching local Autodesk assemblies before selecting a build.

## Build and validation boundaries

1. The Autodesk-independent protocol library may be built and tested on Windows
   and Linux for its supported target frameworks.
2. A host adapter must be compiled on Windows against the matching, locally
   installed/licensed Autodesk managed references.
3. A successful compile is not proof that the plugin loads or works in Civil 3D.
4. Live validation requires a disposable test drawing, the exact product update,
   a successful plugin load, and a read-back check through the MCP client.
5. Autodesk assemblies must not be committed, redistributed, or copied into
   public build artifacts.

## Official references

- [Autodesk: About Managed .NET Compatibility](https://help.autodesk.com/view/CIV3D/2026/ENU/index.html?guid=GUID-A6C680F2-DE2E-418A-A182-E4884073338A)
- [Autodesk: Add Library References](https://help.autodesk.com/cloudhelp/2026/ENU/Civil3D-DevGuide/files/GUID-267E68C8-AD2D-4F7F-87DF-831018D56CDB.htm)
- [Autodesk: Create a Class Library](https://help.autodesk.com/cloudhelp/2026/ENU/Civil3D-DevGuide/files/GUID-A31588E9-2A5F-4BF1-878D-DBE2564E2A99.htm)

This matrix is a build-target guide, not a claim of live Civil 3D validation.

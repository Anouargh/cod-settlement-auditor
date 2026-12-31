# Windows x64 portable beta

**Native Windows build and packaged smoke passed.** Start with synthetic inputs. No installer,
admin rights, auto-updates, external services or telemetry in the application.
A portable folder keeps one visible program and its runtime side by side.
Single-file mode would unpack that runtime at each launch and complicate
child worker startup, cleanup and inspection. Keep the whole folder together.

## Build on Windows

Use a short, fresh local path with the verified assembled source, a clean
64-bit CPython 3.12.10 from python.org on PATH, Edge and PowerShell.
Check the pins and wheel availability before authorizing a build. From
the root run `./windows/verify.ps1` in PowerShell. This explicitly installs
pinned public wheels into two new local environments on the builder.
The build uses PyInstaller and a console for fallback access and worker
pipes. Playwright, ReportLab and the test interpreter stay outside the app.
The optional manual workflow requires a private repository and prior
confirmation of sufficient free minutes. It uploads a one-day private
artifact only on success. No release action is included. Versions are pinned,
but runner images and wheel hashes are not locked for bitwise reproducibility.

1. Run the source suite (POSIX permissions test skips on Windows). Freeze
   and collect project, CPython, bootloader and runtime notices.
2. Extract the portable ZIP to a fresh path with spaces. Start the EXE with
   --no-browser and an empty application search directory. An external
   tester drives Edge directly. Check random loopback session, wrong Host,
   Origin and token, safe failures, readiness, net mapping, Excel values,
   formula refusal, experimental PDF arithmetic and authenticated shutdown.
3. Check three mapped payment rows, two distinct payment IDs, confirmation
   and the downloaded report. USD 1,320 delivered less 1,290 reported
   remitted leaves 30 outstanding. Duplicate evidence remains visible.
   Find the ZIP, SHA-256 and synthetic screenshot under verified/.
4. Before distribution, repeat offline in a fresh Windows user profile
   without Python installed. Verify the digest, extract all, double-click
   CODSettlementAuditor.exe, confirm the default browser opens, try the
   sample and stop the server. Check Start.cmd separately in the source
   edition. Review SmartScreen, signing, DLL licenses and dependency security
   before any release. Never bypass security warnings. The experimental PDF
   worker timeout applies on Windows but the Linux memory ceiling does not.

![Actual native Windows browser smoke showing the USD 30 difference](assets/windows-smoke.png)

Native builder: Windows x64, CPython 3.12.10, PyInstaller 6.16.0. 167 tests passed, one POSIX-only skip. Packaged smoke ran with an empty application search directory and used a separate Edge tester. On 2026-12-31 the owner opened the app on a personal Windows PC and obtained the correct net example; Python was already installed. Actual clean-PC no-Python launch and SmartScreen acceptance not independently verified. Unsigned preview, not an installer.

Public package: `COD-Settlement-Auditor-windows-x64-preview.zip` SHA-256 `2aa9e13e9f5d3887f3f327346e17b81a7c0d178e490cd04f2449be111ecdd9dc`. Only text instructions were changed from the verified private archive; its executable SHA-256 remains `f1763fd9d16c7450a8fd6a6a06f958d0344aba18c39371747a33922e2651f520`. No runtime code changed.


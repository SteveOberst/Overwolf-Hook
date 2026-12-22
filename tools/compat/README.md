# Overwolf compatibility check

`.github/workflows/overwolf-compat.yml` runs every six hours. It asks Overwolf's
update service for the current version and any version in gradual rollout, then
checks each one against the latest release and `main`.

A result is stored per Overwolf version and SDK code. A version is only
downloaded again when the code under `modules/` or the check itself changes. A
release is included once it contains `tools/compat_check.cpp`; until then the
badge shows the result for `main`.

## What it checks

`owh_compat_check <version directory>` maps the DLLs as non-executable images and
runs the SDK's own resolvers on them:

- `OWAgent.dll`: overlay lifecycle, pixel-buffer and shared-texture targets
- `OWGameEventsConsumer.dll`: event dispatcher and game-state registry
- `OWServer.dll`: the import used for controlled startup

Exit code 0 means no problems found, 1 means problems found, and 2 means the
inspection was incomplete. The check runs no Overwolf code and starts no game.
It cannot find behavior changes behind unchanged code patterns, so test a live
session before calling a version supported.

## Status

The generated `compat-status` branch holds `status.json`, the badge data and a
readable table. It always contains a single commit. Do not edit it by hand.

New problems open one issue per Overwolf version. If a download, signature check
or build fails, the workflow run fails and the previous status stays unchanged.
An old "last checked" date therefore means that the check itself needs attention.
GitHub also disables schedules in public repositories after 60 days without
activity; enable the workflow again on the Actions page.

The update service and download addresses are undocumented and can change. The
installer is verified by checksum and signature and is never redistributed.

## Run it locally

Results go to the directories you name. Nothing is published.

```powershell
python tools/compat/watch.py --state status.json --output build/compat-status --problems build/compat-problems.json --preset windows-x64-vs2026 --seven-zip "C:\Program Files\7-Zip\7z.exe"
```

The script checks committed code only and needs Python 3.11 or later.

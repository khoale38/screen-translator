# Workboard

## Approved, in order

Nothing yet. The owner adds or approves items here.

## In progress

Nothing.

## Needs owner

- What should come next for this app? Recommended: a full check of the Windows app, then release 0.1.0.
- The app writes the text it reads, hears and translates to `activity.log` on this computer (at most about 2 MB) without
  saying so in the README. Keep it and say so, or keep only timings on disk? Recommended: only timings.
- On a Mac, "Also translate what's said" hears the microphone, not what the Mac plays. The README now says so. Build real
  Mac sound capture, or leave it while the Mac app is unreleased? Recommended: leave it.

## Open, not checked

- The fixes of 2026-12-27 were tried with stand-ins for the model, screen and OBS: not in real OBS, not in the installed
  Windows app, and not with a real model beyond what the GitHub run loads.
- No test covers the installer (install, upgrade, uninstall) or the server's download start and cancel.

## Finished

- 2026-12-27: Bug check by five Codex jobs, each finding reproduced before fixing. Fixed: a model download closed during
  its final check could never finish; damaged or half-written settings crashed the app or lost the API key; restarting
  OBS erased overlay options; the app window ignored a start or stop made from OBS or the browser panel; a changed
  glossary, note or model kept showing old translations; a quick stop and start could run two translators at once; model
  and speech choices looked changeable while running but did nothing, so they are now locked until Stop.
- 2026-12-25: Project instructions and this workboard added.

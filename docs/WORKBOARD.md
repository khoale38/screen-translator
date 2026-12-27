# Workboard

## Approved, in order

1. Keep text out of the log: in progress, see below.
2. Prepare 0.1.0 without publishing. Next step: run the Build workflow by hand on `main` (it publishes only for a tag),
   install its Windows installer on a GitHub Windows runner, start the installed app, and try the script and overlay in
   real OBS there. Then write the release notes. Nothing of this is started.

## In progress

- Keep text out of the log. Codex works in `~/.cache/st-log/repo` (a clone of `main`, branch `log-privacy`), from the
  brief `~/.cache/st-log/brief.md`. Its result lands in `~/.cache/st-log/result.md` and its output in `codex.log` there.
  Unchecked until someone does this: read the diff, have another model review it, run all tests here, then push to `main`
  and read the Windows run. If `result.md` is missing and no `codex exec` is running, start the brief again.

## Needs owner

- A yes to publish 0.1.0, once it is prepared and checked.

## Open, not checked

- The fixes of 2026-12-27 were tried with stand-ins for the model, screen and OBS: not in real OBS, not in the installed
  Windows app, and not with a real model beyond what the GitHub run loads.
- The installer test uses a stand-in app, so an upgrade between two real versions is not tried. The download button in
  the browser panel has no test; that needs a browser test tool.
- Not watched: whether the bundled Windows libraries make network calls of their own.

## Finished

- 2026-12-27: Tests for starting, cancelling and resuming a download, and for installing, upgrading and uninstalling on
  Windows. They led to two fixes: a connection lost during a download threw away everything downloaded so far, and an
  upgrade left libraries of the older version in place. Checked who can read the log: other websites cannot, and the API
  key is not in it.
- 2026-12-27: Bug check by five Codex jobs, each finding reproduced before fixing. Fixed: a model download closed during
  its final check could never finish; damaged or half-written settings crashed the app or lost the API key; restarting
  OBS erased overlay options; the app window ignored a start or stop made from OBS or the browser panel; a changed
  glossary, note or model kept showing old translations; a quick stop and start could run two translators at once; model
  and speech choices looked changeable while running but did nothing, so they are now locked until Stop.
- 2026-12-25: Project instructions and this workboard added.

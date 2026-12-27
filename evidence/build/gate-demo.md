# Interactive shipping demonstration · Milestone 4

**December 15, 2026 · Asia/Kolkata · Preparation**

The developer accepted [Milestone 3](gate-verification.md) and reported both help commands, structured invalid arguments with exit 2, 18/18 new tests including the production integration scenario, 13 expected files, matching fingerprint, clean whitespace validation and no unexpected staged changes. The earlier 152/152 full regression result was Codex-observed. The developer selected GPT-6.3-Astra / High for this demonstration. Effective runtime configuration remains unknown.

Codex observed a clean initial checkout at `0fa3b0f67a5c9f6446741c028457725c47f71360`. Independent calculation over the 41 committed application, script and test files matched the accepted working-tree fingerprint `3ed08a3d430bc4ba9505733cea6d79c48b719d04f280ea65a2f4d6d58c6a0039`.

## Checkpoint 1 · Developer confirmed pass

The disposable shop charges 499 cents for standard shipping. The proposed change makes standard shipping free for subtotals of 5000 cents or more, keeps the existing charge below the threshold and preserves rejection of negative subtotals. The exact threshold is the regression case.

The [preparation script](../../demo/shipping/prepare.sh) creates a separate tool copy from the M3 commit, a disposable Git repository, private home and isolated recorder store. The fixed verifier requires AI Black Box scripts, real privacy tests and synthetic pack generation in the candidate. The fixture includes those committed files alongside the shop. Only the shop and its tests are the example development task. Codex checked script and embedded Python syntax. The following command documents the original setup.

From the AI Black Box root in Bash, retain the same terminal and keep the temporary directory private.

```bash
DEMO=$(mktemp -d /tmp/aibb-shipping.XXXXXXXX) &&
  time env -i PATH=/usr/bin:/bin bash demo/shipping/prepare.sh "$DEMO"
```

Record the full baseline ID, test count and result, threshold fee, checkout and store status and elapsed time. Setup time is separate from evidence-recording overhead. Capture unexpected behavior and developer feedback only when observed. This is developer self-evaluation. Codex-authored example code, synthetic recorder entries, developer decisions and automated checks have different sources. No private session import is authorized.

### Observed results · December 15, 2026

The developer reported Checkpoint 1 passed. Read-only inspection found baseline `fedf093a180429ea0c7711db1ba4dfc77be2dd18` in both the baseline file and the demo main branch, plus the isolated owner-only recorder database. The successful setup path requires a clean checkout, initialized store and no enrollment. The script defines two shipping tests and a 499-cent fee at 5000 cents. Terminal values were not supplied separately. Actual setup time is unknown pending the original Bash `real` line. No setup or checks were repeated.

## Checkpoint 2 · Awaiting developer execution

Use the existing shop and isolated store. Request the shipping change and boundary tests in a new personal interactive Codex CLI thread. Run only the changed shipping suite. Import only that explicitly approved thread from the separate tool copy at the build stage. Record the focused outcome, import status, run ID and changed files. Revision association, enrollment and review remain pending.

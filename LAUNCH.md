> For January use [Telegram approval](TELEGRAM.md) and [DSA150.md](DSA150.md). The three-post schedule below is a classic example only. Do not schedule both formats together.

# Cognisyntax · Instagram launch

**Release candidate, December 2026.** No token, production approval or live queue is included.
The launch branch is for review. Scheduling starts only on the default branch after a separately authorized merge.

| Episode 001 | Proposed time in Asia/Kolkata | Slides |
| --- | --- | --- |
| Two snacks. One budget. | 1 Jan 2027, 19:00 | 5 |
| How the lookup works | 3 Jan, 19:00 | 8 |
| Python and interview questions | 3 Jan, 20:00 | 6 |

GitHub checks four times per hour at minutes 03, 18, 33 and 48 UTC. Expect delivery on the next available run, with possible delays. This queue covers one episode only. Prepare subsequent episodes before it runs out.

## Before enabling delivery

1. Review all JPEGs and the three captions in [posts.json](review/001-two-snacks/posts.json). The answer key in CAPTIONS.md stays out of Instagram. The repository and its drafts are public. Check the printed handle on every slide. These sample slides carry retired branding. Use the [daily review](TELEGRAM.md) for @cogni_syntax.
2. After authorized integration into main, allow Actions to write queue commits to main. Protect write access. Reviewers with write permission are trusted. Keep the Actions variable BS_LIVE unset or false. Set BS_INSTAGRAM_HANDLE to the expected username. Check BS_IG_API_VERSION against the version available to the Meta app before activation. The project default is v26.0.
3. Run **Offline delivery tests**. From the reviewed main commit copy its full SHA. Run **Approve reviewed Instagram episode** on main with that SHA, the folder name, three future times and the approval box checked. A skipped job has scheduled nothing. Check data/queue.json and run **Instagram delivery → simulate**. Expect three pending entries and 19 validated files. Repeat review after any edit. A queued snapshot remains unchanged until replaced.
4. Only after offline checks, obtain the professional creator account's Instagram Login token with publishing permission. Store it in Actions secret IG_ACCESS_TOKEN. Never commit it or paste it in chat. Run **Instagram delivery → check**. Verify the account and quota. This check cannot prove Meta will accept a real publication.
5. Before enabling, check no item is overdue and confirm the scheduled times. Set BS_LIVE to true only when cleared for real delivery. The scheduled workflow publishes all overdue entries. Manual simulation and account checks never publish. Watch the first run and verify the permalink in the queue and the post in Instagram.
6. Set BS_LIVE to false to stop future runs. For an entry marked publishing or uncertain, check Instagram and the Actions log before editing the queue. Mark a confirmed post published with its media ID. Only restore pending after confirming it was never published. Do not rerun blindly. The workflow saves its intent to Git before the first Instagram upload and the result afterwards.
7. Track token expiry. Optional monthly refresh needs a repository-scoped GH_PAT with secrets write permission and BS_REFRESH_ENABLED=true. Otherwise rotate the secret manually before expiry.

## Local validation

Use Python 3.12 or newer with a virtual environment. Install requirements-post.txt for delivery and the tests. Full requirements.txt adds AI authoring and website rendering. No Claude key is needed for the included episode.

    python -m pip install -r requirements-post.txt
    python -m unittest discover -s tests -v
    python run.py ig queue

The tests copy the episode into temporary folders, use fake responses and disable remote queue writes. For local drafting use only trusted Python solutions in an isolated environment without credentials. The subprocess timeout and minimal environment are not a security sandbox. The online reviewer checks the saved verification report and the exact images and captions without executing lesson code.

For later episodes, render locally, inspect them, then add the numbered folder under review/ with the same structure. Use the review workflow after integration. The roadmap reserves numbers at scheduling. The queue is the publication record. The general LinkedIn, website and story exports remain manual.

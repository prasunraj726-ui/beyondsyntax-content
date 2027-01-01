# Cognisyntax · Telegram review

The daily series runs January 1 to May 30, 2027, India time. The launch branch contains code only. Online delivery needs a separate merge to the default branch, a dedicated Telegram bot, a reviewer list and explicit activation. Instagram has its own switch.

## Try the buttons on Windows first

1. In the official [BotFather](https://t.me/BotFather) chat, send **/newbot**, choose a name and an available username ending in bot. Use a dedicated bot. Keep its token secret. [Telegram instructions](https://core.telegram.org/bots/tutorial)
2. Extract the project to a short path on Windows with Python 3.12 or newer. Run **TEST_TELEGRAM.bat**. It sets up a virtual environment in the project and asks for the token in a hidden prompt. Never paste it into a support chat or commit it.
3. Send the unique /start command shown in the terminal to your new bot privately. The trial shows your numeric reviewer ID locally. Save it privately for GitHub. The bot sends five Day 1 slides, the caption and buttons. Use **Request changes**, send **/title The selfie nobody counted**, then approve the new version. Check the trial result. The test uses temporary storage and cannot post. Repeat from a fresh trial for a second reviewer.
4. Stop the trial before activating the hosted workflow. Running a second client on the same bot can consume decisions. A bot configured with a webhook cannot use polling. See the [Telegram Bot API](https://core.telegram.org/bots/api#getupdates).

## Configure GitHub

Use only the [repository Actions secrets](https://github.com/prasunraj726-ui/beyondsyntax-content/settings/secrets/actions) and [Actions variables](https://github.com/prasunraj726-ui/beyondsyntax-content/settings/variables/actions). Never put tokens, reviewer IDs or raw Telegram messages in public issues or files.

| Setting | Type | Value |
| --- | --- | --- |
| TELEGRAM_BOT_TOKEN | Secret | The BotFather token |
| TELEGRAM_REVIEWER_IDS | Secret | Your numeric private ID. For a second reviewer, use two positive IDs separated by a comma. Each must start the bot first. |
| BS_INSTAGRAM_HANDLE | Variable | `@cogni_syntax` for Cognisyntax. This username also appears on the slides. |
| BS_TELEGRAM_ENABLED | Variable | Start false. Set true after rehearsal to start daily reviews. |
| BS_LIVE | Variable | Keep false until Instagram testing and release approval are complete. |
| IG_ACCESS_TOKEN | Secret | Professional account token, needed only for the Instagram check and delivery |

The agent recognizes the retired username in older repository settings and resolves it to `@cogni_syntax`. The offline GitHub test checks the effective account for the artwork and review. **Instagram delivery → check** separately verifies the token against Instagram.

After authorized integration, allow Actions to write queue commits on the default branch. Restrict write access to trusted maintainers. Use **Instagram delivery → Run workflow**. Manual modes never publish.

- **identify** is an alternative to local pairing. With Telegram polling disabled, send /start privately to the bot and run identify. It replies to pending private /start requests with each sender’s own ID. Only IDs you explicitly configure can review.
- **trial** sends a test Day 1 with Telegram polling disabled. Run trial again after each interaction to process the response. This hosted trial uses a separate test record per date. It never queues a post.
- **poll** runs one real review cycle on the current season day when Telegram is enabled. **simulate** verifies queued files only. **check** verifies the Instagram account and quota with the token.
- **DSA 150 weekly preview only** provides an optional editorial preview. It cannot approve or publish. The classic three-post workflow is disabled while Telegram is enabled.

## Daily review

| Target time IST | Action |
| --- | --- |
| 09:00 | Validate the draft by rendering it |
| 09:05 | Send five images, caption and review buttons |
| 14:00 and 18:00 | Remind reviewers if the draft is still pending or being edited |
| 19:00 | Close unanswered reviews. Publish only an approved matching post when BS_LIVE is true. |
| After delivery | Report the Instagram link, or the media ID if no link is available |

[GitHub scheduled jobs](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule) can be delayed. The bot checks every five minutes during the review window. Act well before 19:00 and wait for the confirmation message. A tap that has not been processed by the cutoff cannot release a post. If an approved run is delayed, delivery is eligible only until the end of the same India date. There is no carryover. Check Actions after a failure. Do not assume a tap succeeded because Telegram displayed it.

**Approve & schedule** records the exact caption, image fingerprints, date, account and reviewer. For multiple reviewers the first valid action applies. **Reject** and **Skip today** are final for that day. **Regenerate** rotates among three opening treatments while keeping the lesson and worked answer. It does not call an AI model.

**Request changes** pauses posting. The requesting reviewer sends one replacement line using /title, /question, /hint, /answer, /twist or /caption. Each change triggers a fresh preview for everyone. Repeat Request changes to edit another field. Changing the question restores the generated caption. Use /preview to return without editing. Only submit wording intended for publication. Check all five slides and the caption again. A revised question may need a revised answer. Send /status during the review window to check the decision.

## Operations

- Switch BS_LIVE off to stop future publishing. Cancel a running job separately if necessary. Avoid switching Telegram off while BS_LIVE remains true because this restores eligibility for approved classic posts. Clear obsolete schedules before changing modes.
- Only the approved public assets and caption are staged for delivery. The repository is public. Bot state including inbox offset, pending edits and reviewer IDs is encrypted in data/review.enc using a key derived from the bot token. Anyone with the token can decrypt that record. Keep bot credentials private. After token rotation, pause delivery and remove the old encrypted record in a reviewed change. Rehearse again and require fresh approval.
- If the queue says publishing or uncertain, inspect Instagram and the workflow run. Reconcile before retrying to avoid a duplicate. No fresh approval, no DSA150 delivery.
- A private Telegram chat is required. The bot does not monitor other chats for approvals. The hosted bot processes a dedicated inbox, so do not share it with other automation.

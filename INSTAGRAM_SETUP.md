# Cognisyntax Instagram connection

The hosted workflows default to Meta Unified Login. Keep the token in the GitHub Actions repository secret `IG_ACCESS_TOKEN` and set `BS_INSTAGRAM_HANDLE` to `@cogni_syntax`. Never put the token into a commit, issue, screenshot or chat. The repository variable `BS_IG_LOGIN` may be omitted or set to `unified`.

Run **Cognisyntax Instagram connection check** on main after changing the token. It uses GET requests to check that the assigned Instagram accounts include exactly one match, the token has `instagram_content_publish`, and quota remains. Before the Day 1 release it also verifies the Telegram approval and compares all five publicly served images with their approved files. The check never publishes or switches on recurring delivery.

For Unified Login, rotate the token through Meta and update the same secret. The legacy refresh action only runs for an explicitly configured direct Instagram login. For the daily approval workflow see [Telegram review](TELEGRAM.md).

## Archived direct Instagram Login instructions

The following setup is separate from Unified Login. It requires `BS_IG_LOGIN=instagram` and a compatible direct Instagram Login token.

> The delivery steps below are historical. For current workflow names, approval, token handling and scheduling follow [LAUNCH.md](LAUNCH.md).

# Instagram auto-posting: one-time setup (about 30 minutes)

After this, posting is hands-free: you schedule an episode, push to GitHub, and GitHub
posts it at the right time, even while your laptop is off.

```
your laptop                         GitHub (free)                     Instagram
───────────                         ─────────────                     ─────────
dsa prompt / import  ─┐
ig schedule          ─┼─ git push ─▶ images in publish/  ◀── downloads ── Instagram API
                      │              every 30 min: "anything due?" ──── posts carousel ──▶ 📱
                      │              monthly: refresh token
```

## If someone else owns the Instagram account

Split the work like this, so the owner never shares the password:

| Who | Does |
|---|---|
| Account owner | Step 1 (professional + public), then Step 2 points 3–5 (Add account, Generate token), then pastes the token into the GitHub secret |
| You (operator) | Step 2 points 1–2 (create the Meta app), add the owner as **Administrator** under *App roles*, Steps 4–5 (GitHub), everything else |

Add the owner as a collaborator on the GitHub repo so they can paste the token as the `IG_ACCESS_TOKEN`
secret themselves; once saved, nobody can read it back. The owner can cut access any time by removing the
app under *Apps and websites* in Instagram's settings.

## What you need

- Your Instagram account set to **Professional** (Creator or Business). Free, reversible.
- A **Meta developer** account (free, uses your Facebook login).
- A **GitHub** account (free).

---

## Step 1: make your Instagram professional (2 min)

Instagram app → Profile → ☰ menu → *Settings and privacy* → *Account type and tools* →
*Switch to professional account* → pick **Creator** (or Business) → choose a category such
as *Education*. Keep the account **public**: Meta only issues dashboard tokens for public accounts.

## Step 2: create a Meta app and get your token (10 min)

1. Go to **developers.facebook.com** → log in → *My Apps* → **Create app**.
2. Use case: choose the one for **managing messaging & content on Instagram**. App type: **Business**.
   Give it a name (e.g. *Cognisyntax Poster*) and your email.
3. In the app dashboard, open **Instagram → API setup with Instagram business login**.
4. Under *Generate access tokens*, click **Add account**, log in with your Instagram, and allow
   the permissions (content publishing must be on).
5. Click **Generate token** next to your account and **copy it**. It's valid for 60 days.

Your app can stay in development mode. You don't need App Review, because the app only posts to
an account you own.

## Step 3: test it on your laptop (2 min)

```bash
cp .env.example .env         # if you haven't already
# open .env and paste:  IG_ACCESS_TOKEN=<your token>   and   BS_INSTAGRAM_HANDLE=@cogni_syntax
python run.py ig check
```

You should see `Connected: @yourhandle (BUSINESS or MEDIA_CREATOR)` and your posting quota.

## Step 4: put the project on GitHub (10 min)

1. On github.com create a **new public repository**, e.g. `beyondsyntax-content`.
   *Public is required*: Instagram downloads the slide images from it.
   (Your `.env` with the token is in `.gitignore`, so it is **never** uploaded.)
2. In the project folder:
   ```bash
   git init
   git add .
   git commit -m "Cognisyntax content agent"
   git branch -M main
   git remote add origin https://github.com/<your-username>/beyondsyntax-content.git
   git push -u origin main
   ```
3. Add your token as a secret: repo → **Settings → Secrets and variables → Actions →
   New repository secret** → Name `IG_ACCESS_TOKEN`, Value = your token.
4. Repo → **Actions** tab → enable workflows if GitHub asks.

## Step 5 (recommended): automatic token refresh (5 min)

Tokens die after 60 days. To have GitHub refresh it every month:

1. github.com → your avatar → **Settings → Developer settings → Personal access tokens →
   Fine-grained tokens → Generate new token**.
2. *Repository access*: only `beyondsyntax-content`. *Permissions → Repository → Secrets*: **Read and write**.
   Set the expiry to the longest allowed.
3. Copy it and add it as another repo secret named `GH_PAT`.

Without this, run `python run.py ig refresh-token` every ~50 days and paste the new token into
the `IG_ACCESS_TOKEN` secret and your `.env`.

---

## Every episode from now on

```bash
python run.py dsa prompt                 # 1. paste prompts/next_prompt.md into claude.ai
python run.py dsa import reply.json      # 2. tests the code, renders all slides
#    → look at output/dsa/<episode>/ ; read CAPTIONS.md
python run.py ig schedule output/dsa/<episode>      # 3. challenge tomorrow 7pm, walkthrough +2 days
git add publish data && git commit -m "Schedule #003" && git push   # 4. done
```

Custom times: `python run.py ig schedule output/dsa/<episode> --at "2026-12-10 19:00" "2026-12-12 19:00" "2026-12-12 20:00"`

Check the schedule any time: `python run.py ig queue`, or look at `data/queue.json` on GitHub.
A manual run (also tests the token and shows the account name in the log): repo → Actions → *Post to Instagram* → **Run workflow**.

**Announcing winners:** the walkthrough is rendered when you schedule it. Before its post time, run
`python run.py dsa winners output/dsa/<episode> --first @a --clearest @b`, then
`ig schedule` that episode again (with the same times), then push.

## Good to know

- **Timing:** GitHub's scheduler can run 5–30 minutes late at busy times, so a 7:00 post may go out around 7:15.
- **Limits:** at most 10 slides per carousel through the API (the agent splits long walkthroughs into
  two posts), JPEG only, and at most 50 API posts per 24 hours. You'll never get near that.
- **Not possible through the API:** Story stickers (polls, quizzes) and music. Post Stories by hand
  from `output/` if you want them.
- **If a post fails**, it's retried on the next two runs, then marked `failed` with the reason in
  `data/queue.json`. Fix the cause, change its `status` back to `pending`, and push.
- **Inactive repos:** GitHub pauses scheduled workflows in repos with no activity for 60 days. The
  bot's queue commits count as activity while you're posting; if you take a long break, re-enable the
  workflow in the Actions tab.
- **Private repo instead?** Possible, but then images must be hosted elsewhere (for example, a
  separate public repo or an image CDN). Set `BS_IMAGE_BASE_URL` to that location.

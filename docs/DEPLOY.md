# Putting the IPO Desk online: step by step

This takes about 15 minutes. Nothing here costs money. You will:

1. put the folder on GitHub,
2. connect GitHub to Netlify, so the site goes live at multiverse-ipo-desk.netlify.app,
3. switch on the daily price refresh.

The project is already saved as a local Git repository with one commit. Nothing has been uploaded anywhere yet.

## 1. Put the project on GitHub

1. Go to **github.com**, sign in, click **+** (top right), then **New repository**.
2. Name it `multiverse-ipo-desk`. Choose **Public**, since a recruiter needs to see it. Do **not** tick "Add a README" (one already exists). Click **Create repository**.
3. GitHub shows a page with a URL ending in `multiverse-ipo-desk.git`. Copy it.
4. Open Terminal and paste these one at a time, swapping in your URL:

```bash
cd ~/Documents/multiverse-ipo-desk
```

```bash
git remote add origin https://github.com/YOUR-USERNAME/multiverse-ipo-desk.git
```

```bash
git push -u origin main
```

If it asks for a password, GitHub wants a **personal access token**, not your normal password. Make one at github.com → Settings → Developer settings → Personal access tokens → Tokens (classic) → Generate. Tick `repo` and `workflow`, then paste the token when Terminal asks for the password.

Refresh the GitHub page. You should see `index.html`, `data/`, `docs/` and the other files.

## 2. Let the daily refresh save its work

The refresh runs on GitHub's computers and needs permission to save the new prices back into the repository.

1. On the repository page, go to **Settings → Actions → General**.
2. Scroll to **Workflow permissions** and choose **Read and write permissions**. Click **Save**.
3. Open the **Actions** tab. If GitHub asks, click **I understand my workflows, go ahead and enable them**.
4. Click **Daily price refresh** on the left, then **Run workflow**. After about a minute you should see a green tick.
   - A red cross means the run found a problem and deliberately saved nothing. Click into it, and the last lines say which stock or number failed. Your live site keeps showing the last good data.

After this, it runs automatically at 7:30 am IST, Tuesday to Saturday, picking up the previous trading day's closing prices.

## 3. Connect Netlify

1. Go to **app.netlify.com** and sign in with GitHub.
2. Click **Add new site → Import an existing project → GitHub**, and pick `multiverse-ipo-desk`.
3. Netlify reads `netlify.toml` from the repository, so leave the build settings as they are. The build command is empty and the publish directory is the repository root. Click **Deploy**.
4. When it finishes, go to **Site configuration → Change site name** and type `multiverse-ipo-desk`. The site is now at **https://multiverse-ipo-desk.netlify.app**.

From now on, every time the daily refresh saves new prices to GitHub, Netlify republishes the site within about a minute. You don't need to do anything.

## 4. Updating the data by hand

- **New IPO:** copy one record in `data/ipos.json`, fill in the fields (leave anything unverified as `null` and add a line to `flags`), then commit and push. The refresh fills in prices the next morning, or you can run it from the Actions tab straight away.
- **Pipeline:** edit `data/pipeline.json` and bump its `as_of` date.
- **Data as-of date:** this is `as_of` at the top of `data/ipos.json`. Change it whenever you edit records. The price date updates itself.

## If something breaks

- **Blank page locally:** the page must be served, not double-clicked. Run `python3 -m http.server 8765` in the folder and open localhost:8765.
- **Refresh keeps failing on one stock:** that stock's Yahoo symbol has probably changed. Set `"yahoo_symbol"` on that record, for example `"NSDL.BO"`, and the script will use it.

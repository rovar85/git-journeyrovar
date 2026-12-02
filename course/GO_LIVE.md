# Going live: plan for the course website and app

This is the plan to turn the course into a public website and installable app that can earn money. It says what already exists, what was built for launch, what only you can do (accounts, money, legal), and the order to do it in.

## Launch runbook (December 2026): from this repository to a live site that can earn

Follow the phases in order. Everything up to phase 4 costs ₹0. Each step says where to click or what to type.

### Phase 0. Decisions and clean-up (30 minutes)

1. **Make the repository private** (GitHub: the repository, Settings, General, Danger zone, Change visibility, Private). It holds study transcripts and the full course; Cloudflare Pages still builds private repositories for free.
2. **Fill in your details** in `course/site.config.json`: `owner.name` (your name or business name), `owner.email` (a support address), `owner.address` (postal address; Razorpay and AdSense both ask for one). Have the generated privacy, terms and refund pages reviewed before taking money.
3. Done: the example product in every lesson is now the neutral, made-up "Acme MailArchive" (servers MA01 to MA03); no real product name remains.
4. Merge the branch `claude/llm-agent-transcripts-jhz2nq` into `main` on GitHub (Pull requests, New, compare, Merge).

### Phase 1. Put the site online for free (1 hour)

1. Create a free account at Cloudflare, open **Workers & Pages**, **Create**, **Pages**, **Connect to Git**, and choose the repository.
2. Production branch `main`. **Build command** `python3 course/build_site.py`. **Build output directory** `course/site`. **Environment variable** `PYTHON_VERSION` = `3.11`. Save and deploy.
3. The site goes live at `https://<project>.pages.dev`. Open it on your phone and laptop: home page, a track, a lesson, the lab, a quiz.
4. Put that address in `"domain"` in `site.config.json` and push; the site rebuilds by itself within a few minutes on every push.
5. Turn on **Cloudflare Web Analytics** (free, no cookies, no consent banner needed) for the project so you can see visitors per page.

### Phase 2. Get found (week 1, then weekly)

1. **Google Search Console** (free): add the site, verify it (Cloudflare can add the DNS or HTML record), submit `sitemap.xml` (473 pages, one per lesson and track).
2. **Bing Webmaster Tools**: import from Search Console in one click.
3. Share: one LinkedIn post per week showing one lesson (a 20-second screen recording of the lab or a track animation works well), college and bootcamp groups, Reddit and Discord communities for DevOps and AI careers. Link to a specific lesson, not only the home page.
4. Watch in analytics: which tracks people open, how far they read, and how many reach the interview banks. Those numbers decide phases 3 and 4.

### Phase 3. Ads with your existing AdSense account

**Publisher ID: done.** `ca-pub-3438637420878205` is saved as `adsense_client` in `site.config.json`; the build writes `ads.txt` from it once `mode` is `ads` or `hybrid`. You still need a new ad unit (slot) for this site, step 3 below.

(Original note, kept for reference.) **Find your AdSense IDs in the masalaspin folder.** This session could not read that folder (your PC does not offer it to cloud sessions). In PowerShell on your PC, run:

```
Get-ChildItem -Path $HOME -Recurse -Directory -Filter masalaspin -ErrorAction SilentlyContinue | ForEach-Object { Get-ChildItem $_.FullName -Recurse -File -ErrorAction SilentlyContinue | Select-String -Pattern 'ca-pub-\d{10,20}','data-ad-slot="\d+"' -AllMatches } | ForEach-Object { $_.Matches.Value } | Sort-Object -Unique
```

It prints the publisher ID (`ca-pub-` followed by digits) and any ad-slot numbers. The publisher ID belongs to your AdSense **account**, so it is reused; the slot belongs to a specific ad unit, so create a new one for this site.

**If that search prints nothing** (the ID may live only in a hosting dashboard or a site builder, not in local files), any one of these gives the same ID:

1. **AdSense itself:** sign in at adsense.google.com, open **Account**, **Settings**, **Account information**. The **Publisher ID** is shown there (`pub-` and 16 digits; write it as `ca-pub-...` in `site.config.json`).
2. **The live masalaspin site:** open it in a browser and add `/ads.txt` to the address (for example `https://your-masalaspin-domain/ads.txt`). The line reads `google.com, pub-XXXXXXXXXXXXXXXX, DIRECT, f08c47fec0942fa0`.
3. **The page source:** on any masalaspin page press Ctrl+U and search for `ca-pub-`.
4. **A wider search on your PC**, all drives, for the bare `pub-` form too:

```
Get-PSDrive -PSProvider FileSystem | ForEach-Object { Get-ChildItem -Path $_.Root -Recurse -File -Include *.html,*.htm,*.js,*.jsx,*.ts,*.tsx,*.php,*.json,*.txt,*.env,*.yml -ErrorAction SilentlyContinue | Select-String -Pattern 'ca-pub-\d{16}','pub-\d{16}' -AllMatches -ErrorAction SilentlyContinue } | ForEach-Object { $_.Matches.Value } | Sort-Object -Unique
```

1. **Buy a domain** (often under ₹200 for the first year, about ₹700 to ₹1,200 a year after). AdSense works with sites you own at the root domain; shared `*.pages.dev` addresses are not accepted in practice. In Cloudflare Pages, **Custom domains**, add it; Cloudflare sets up HTTPS. Update `"domain"` in `site.config.json`.
2. In **AdSense**, **Sites**, **Add site**, enter the new domain. Paste the publisher ID into `"adsense_client"` in `site.config.json`.
3. In AdSense, **Ads**, **By ad unit**, **Display ads**, create a responsive unit named for this site and paste its number into `"adsense_slot"`.
4. Set `"mode": "ads"`. Push. The build writes `ads.txt` and places an ad at the end of each lesson in the app, on every static lesson page and on each track page.
5. In AdSense, **Privacy & messaging**, create the **European regulations** consent message (Google's free consent tool) so visitors from the EU, UK and Switzerland are asked first.
6. Request review. Approval usually takes days to a few weeks. Ads appear by themselves once approved.

### Phase 4. Charge ₹99 for the interview answers (when visitors are engaged)

**When:** once analytics show steady traffic (for example over 2,000 visitors a week) and a good share of them opening the interview banks.

**What is built:** with `"question_paywall": {"enabled": true}` in `site.config.json`, the DevOps bank (453 questions) and the AI bank (521 questions) show **10 curated free questions each**, chosen to cover the most asked topics (CrashLoopBackOff, zero-downtime deploys, CI/CD, GitOps, Terraform state, secrets, CPU triage, Git, FinOps, an outage story; agents, retrieval or fine-tuning, determinism, evaluation, LoRA, latency, prompt injection, agent loops). Every other question still shows its title, level, the question itself and the "how to answer it" hint, so visitors can see exactly what they would unlock; the answer, examples and what to say are locked. One payment of **₹99** unlocks every answer on that device, removes ads, and can be restored with the payment ID. All lessons stay free. Change the free list in `question_paywall.free_questions` or use `free_per_track` for "the first N".

**Which payment platform:** **Razorpay**. It accepts UPI, cards, net banking and wallets, settles in rupees to your bank, an individual can sign up with a PAN and bank account (as an unregistered business), the checkout opens on the page without leaving the site, and the integration is already built and tested (order, signature check, licence). Alternatives: Cashfree (similar, would need the worker changed), Instamojo (simplest sign-up, but the per-sale fee bites harder at ₹99 and it redirects away), Gumroad or Lemon Squeezy (international, fees far too high for ₹99). Fees: Razorpay's standard rate is about 2% plus GST per payment, roughly ₹2.30 on ₹99; check the current pricing page before launch.

**Steps (about 2 hours plus Razorpay's approval time):**

1. Sign up at Razorpay, complete KYC (PAN, bank account, website URL; the site's About, Contact, Privacy, Terms and Refund pages are already generated and linked in the footer).
2. In Razorpay, **Account & Settings**, **API keys**: generate **test mode** keys first.
3. On your computer: `npm install -g wrangler`, then `wrangler login`.
4. `cd course/server`, then `node keygen.mjs`. Copy the PUBLIC key into `"license_public_jwk"` in `site.config.json`. Keep the PRIVATE key for the next step only.
5. `wrangler secret put RAZORPAY_KEY_ID`, `wrangler secret put RAZORPAY_KEY_SECRET`, `wrangler secret put LICENSE_PRIVATE_JWK` (paste each value when asked). In `wrangler.toml` set `ALLOWED_ORIGIN` to your site address (prices are already set: `PRICES = '{"course": 9900, "resume": 4900}'`, ₹99 for the interview answers and ₹49 for resume downloads; one worker serves both).
6. `wrangler deploy`. Copy the worker URL it prints into `"api_base"` in `site.config.json`.
7. Set `"question_paywall": {"enabled": true, ...}` and push.
8. Test with Razorpay's **test** UPI or card details: open a locked question, pay, check that all answers unlock, reload, and try "I already paid" with the payment ID.
9. Switch Razorpay to **live** keys (`wrangler secret put` both again), `wrangler deploy`, and make one real ₹99 payment yourself, then refund it from the Razorpay dashboard to test refunds.

**Honest limit:** the answer text is still delivered to the browser and hidden until a licence is present, so a technical person could read it without paying. At ₹99 with no server costs that is a reasonable trade. If sales grow, move the locked answers behind the payment worker so they are only sent after a valid licence.

### Phase 4b. The resume builder (live from day one)

**What is built:** `/resume/` is a separate page, linked from the app header and every footer. Visitors pick one of 6 role samples (fresher DevOps or cloud, DevOps, cloud on AWS, senior SRE, data engineer, AI engineer), edit with a live A4 preview in 3 single-column templates, and get a free ATS check: a score out of 100, 12 checks (contact details, headings, action verbs, numbers in bullets, weak phrases, pronouns, dates, length, symbols) and a keyword match against a pasted job description. **Downloads cost ₹49 once** on that device: a text-based PDF (real text, standard fonts, A4) and an editable Word file with real headings and bullet lists. Anyone who paid ₹99 for the interview answers gets downloads included. Nothing the visitor types leaves the browser.

**Needs:** the same worker and licence key as Phase 4 (steps 1 to 6). Until `api_base` and `license_public_jwk` are set, the builder and the ATS check work and the download button says payments are not set up yet.

**Price check:** several Indian builders charge ₹9 to ₹30 per download (for example ReadyResume ₹9, Resume10 ₹10, EasyResume ₹30), and a few are free with no watermark. ₹49 is at the top of that range; it is justified by the samples, the ATS check and getting both PDF and Word, but watch the conversion rate in the Razorpay dashboard and try ₹29 if few visitors pay (`resume_price_inr` in `site.config.json` and `"resume"` in `PRICES` in `wrangler.toml`; change both).

**Honest limit:** as with the answers, the preview is visible in the browser, so a determined visitor could screenshot it. Printing the page shows the resume only after unlocking.

### Phase 5. Keep improving (monthly)

- Look at which free questions lead to payments and which locked questions people click; swap the free list to the ones that convert.
- Add a track a month from the list in section 7; each new track is new search traffic.
- Answer every support email within two working days; it is what turns buyers into people who recommend the site.

## 0. December 2026: review results, free hosting and ads

### What the full review checked and fixed

| Check | Result |
|---|---|
| Every recorded command (all lessons) | 54 non-zero exits reviewed; most are deliberate (lessons that teach errors). Real faults fixed where the tools exist here; see "still needs you" for three Kubernetes lessons |
| Lab engine replay (`node tools/labtest.js`) | 354 match, 60 known small differences, unchanged |
| Lab challenges (`node tools/challengetest.js`) | 18 of 18 pass |
| Payment server (`node server/test.mjs`) | 16 of 16 pass |
| Lesson structure (418 files): front matter, quizzes, fences, blocks | Clean |
| Links and layout, desktop and phone, all 444 lessons | No broken links, no sideways scroll |
| **Start-up speed** | **Fixed.** It took about 7 s on a fast computer and about 63 s on a typical phone processor, because all lessons were built on load. Lessons now ship as data and are built when their track opens: 0.75 s and 3.5 s |
| Direct links to a lesson (`#aws-3`) | **Fixed.** The page never scrolled to the lesson (an older bug) |
| Public site | **Fixed.** Lesson pages built from full content; new page per track (`/learn/<track>/`); sitemap now 473 URLs |
| cloudsenior-8 recorded output | **Fixed.** "Permission denied" from stale `/tmp` files; re-recorded with real Terraform |
| Quiz data | Escaped so an answer containing `</script>` cannot break the page |
| Private details in the public build | Your first name and phrases such as "your Acme MailArchive notes" are replaced in the public site |
| Repository | 38 Python package files (14 MB) committed by mistake were removed |

### What still needs you

1. **The repository is public, including `transcripts/`** (other people's words, kept only as study material). Recommended: make the repository private (GitHub: Settings, General, Danger zone, Change visibility). Cloudflare Pages works with private repositories on the free plan. Removing the folder from Git history is possible too, but rewrites history, so decide first.
2. **Three Kubernetes lessons** (kubernetes-2, kubernetes-4, cloudsenior-13) show failures from a broken lab cluster at recording time (for example `wget: bad address 'web'` in the Services lesson). Re-recording needs a Kubernetes cluster in the build machine; installing one was blocked by the session's safety settings. Allow it (or run `tools/lab-up.sh` on a machine with the lab) and they can be re-recorded in minutes.
3. **"Acme MailArchive" as the example product** appears in 39 lessons. Personal phrasings are already replaced; decide whether to keep the product name (it is a real trademark) or switch to a neutral "archive service".
4. **Fill in `site.config.json`**: your name or business name, support email, postal address, and the domain once you have it. The legal pages are templates; have them reviewed before taking money.
5. Two test files at the repository root, `one.txt` and `two.txt`, are not part of the course; delete them if they are not yours to keep.

### Free hosting: Cloudflare Pages (cost ₹0)

Why Cloudflare Pages: free plan with unlimited bandwidth, 20,000 files per site (this site has about 480) and 25 MiB per file (the app is 13.7 MB), and it builds from a private repository. GitHub Pages is also free, but only for public repositories on the free plan. Check the live limits page before launch; limits change.

1. Merge this branch into `main` (or choose this branch as the production branch below).
2. Create a free Cloudflare account, open **Workers & Pages**, **Create**, **Pages**, **Connect to Git**, and pick the repository.
3. Build settings: **Build command** `python3 course/build_site.py`, **Build output directory** `course/site`, environment variable `PYTHON_VERSION` = `3.11`. The build uses only Python's standard library and the recorded outputs in the repository; it was tested from a clean copy as a normal user.
4. Deploy. The site appears at `https://<project-name>.pages.dev`. Every push to the production branch rebuilds it.
5. Put that address in `"domain"` in `site.config.json` and push, so canonical links and `sitemap.xml` are correct.
6. Add the site to **Google Search Console** (free), submit `sitemap.xml`, and check indexing over the following weeks.

If you keep the repository public, the existing GitHub Pages workflow (`.github/workflows/deploy-site.yml`) also works: Settings, Pages, Source: GitHub Actions, then merge to `main`.

### Can it earn money from ads?

Yes, eventually, but not entirely for free and not quickly.

- **A domain is effectively required.** AdSense works with sites you own at the root domain and an `ads.txt` file there. Shared addresses such as `*.pages.dev` or `*.github.io` are not your root domain, and developers report rejections for them. Plan on a domain: often under ₹200 for the first year and about ₹700 to ₹1,200 a year after, depending on the name and registrar. Hosting stays free.
- **Approval needs**: original content (this course has plenty), a privacy policy and contact page (generated), enough real pages (473), and you must be 18 or older. Visitors from the EU, the UK and Switzerland must see a certified consent message; Google's own consent tool in AdSense is free.
- **What it pays**: published estimates for Indian technology and education pages vary widely, from about ₹40 to over ₹800 per 1,000 page views. Plan with about ₹100 per 1,000 page views and measure your own rate. Visitors from the US and Europe pay several times more than Indian ones.

| Monthly page views | At ₹100 per 1,000 |
|---|---|
| 10,000 | about ₹1,000 |
| 100,000 | about ₹10,000 |
| 1,000,000 | about ₹1,00,000 |

New sites usually take three to six months to get meaningful search traffic.

**Recommended path**

1. **Now (₹0):** launch in `free` mode on Cloudflare Pages, submit the sitemap, and share lessons where learners are (LinkedIn posts, short videos of the lab, college groups, Reddit and Discord communities for DevOps and AI).
2. **At about 20,000 to 30,000 page views a month:** buy a domain, switch `"mode"` to `"ads"` (or `"hybrid"`, where ₹49 removes ads), set `adsense_client` and `adsense_slot`, and apply to AdSense. The site already places ads at the end of each lesson in the app, on every static lesson page and on track pages, and writes `ads.txt`.
3. **In parallel:** the ₹49 one-time unlock (section 4) usually earns more per visitor than ads; it needs Razorpay KYC and the payment worker on Cloudflare Workers (also free at this scale).

Sources checked in December 2026: Cloudflare Pages limits (developers.cloudflare.com/pages/platform/limits), AdSense ads.txt guidance (support.google.com/adsense/answer/9785052), and published Indian RPM estimates (upgrowth.in, ranktracker.com). Re-check them before launch.

## 1. Short answers to your questions

| Question | Answer |
|---|---|
| Can it be a live environment where students try steps? | It already is. The **Lab** button opens a Linux-like terminal in the browser, and green **Run in lab** buttons run a lesson's commands. Python runs in the browser too. It is a simulation, so Docker, Kubernetes and Terraform still need a real machine (see section 8 for ways to add that). |
| Website or app? | **Website first**, built as an installable app (a PWA): students can "Add to Home screen" on Android and iPhone and it works offline after the first visit. A Play Store listing can come later (section 9). |
| Ads or one-time ₹49? | Both are built and switchable with one setting. **Recommendation: one-time ₹49 with free previews**, no ads at launch (section 4). |
| 3D motion graphics? | Built as animated, 3D-style (isometric) interactive explainers: six so far. They are step-through diagrams with moving packets, not film-quality 3D animation (section 3). |
| What else is in demand? | See section 7: SQL practice, coding-interview practice, system design, security, AWS hands-on, and others, ranked. |

## 2. What exists today

- **444 lessons in 33 tracks** (434 in 32 on the public site, which leaves out the lecture notes): Linux, networking, Git, Python, Docker, Jenkins, Ansible, Terraform, Kubernetes, monitoring, cloud, AWS hands-on, Windows, security and DevSecOps, data engineering, SQL practice, system design, databases and distributed systems, AI agents, AI deep dives, AI and agent security, coding-interview practice, question banks and scenarios.
- **In-browser practice lab** with about 110 commands, practice files, challenges with automatic checking, and Python.
- **Quizzes, flashcards with spaced repetition, notes, study maps and round-up lessons.**
- Commands shown with "Real output" were actually run and recorded.

## 3. What was built for launch (in this repository now)

| Piece | Where | Status |
|---|---|---|
| Progress panel: XP, levels, day streak, daily goal, 13 badges, "continue where you left off" | `src/js/w_game.js` | Tested in a browser |
| Printable certificate of completion per track (student types their name; saved as PDF by the browser) | `src/js/w_game.js` | Built; states clearly it is not an accredited qualification |
| Six animated explainers: web request, `kubectl apply`, CI/CD to production, data pipeline, streaming with a consumer crash, RAG | `src/js/w_viz.js` | Tested on desktop and phone widths, light and dark |
| Quiz fix: 56 lessons had quizzes that showed as plain text; they are now interactive (207 quizzes, was 151) | `tools/mdconv.py` | Fixed |
| Website builder | `build_site.py`, `site.config.json` | Tested: app loads, works offline on reload, no script errors |
| 348 search-friendly lesson pages + index + sitemap + robots.txt | `site/learn/...` | Tested: pages render, links resolve, no sideways scroll on a phone |
| Installable app: manifest, icons, service worker for offline use | generated into `site/` | Service worker registers and serves the app offline |
| About, privacy, terms, refund and contact pages | generated from `site.config.json` | **Templates. Fill in your details and have them reviewed** |
| One-time payment unlock (free previews, locked lessons, pay, restore purchase, licence key) | `src/js/w_site.js` | Locking and licence checks tested in a browser, including a forged licence being rejected |
| Payment server (Razorpay orders, signature check, signed licences) | `server/worker.js` | 16 automated tests pass **against a simulated Razorpay**. Not yet run against the real Razorpay |
| Ad slots (Google AdSense) and "pay to remove ads" | `src/js/w_site.js` | Slots and removal tested; real ads need an approved AdSense account |
| Automatic publishing with GitHub Pages | `.github/workflows/deploy-site.yml` | Written, not run (it starts when merged to `main` and Pages is enabled) |

Build the site yourself at any time:

```
cd course
python3 build_site.py        # writes course/site/, prints warnings for anything not configured
node server/test.mjs         # payment server tests
```

## 4. How to charge: recommendation and the numbers

> **Updated December 2026:** the current plan is the ₹99 question paywall in the launch runbook (phase 4) at the top of this file, with all lessons free. The analysis below was written for the earlier ₹49 whole-course model and is kept for reference.

The setting `"mode"` in `site.config.json` chooses the model:

| Mode | What students get | When to use it |
|---|---|---|
| `free` | Everything open, no ads | Soft launch, collecting feedback |
| `paid` | First 3 lessons of every track free; one payment of ₹49 unlocks all | **Recommended** |
| `ads` | Everything open, ad slots at the end of each lesson | Only with large traffic |
| `hybrid` | Everything open with ads; ₹49 removes the ads | A middle path to test later |

Why paid with free previews:

- **You keep about ₹47.80 of each ₹49.** Razorpay's standard fee is about 2% plus GST on the fee, roughly ₹1.16 per sale. Check Razorpay's current pricing page before launch; fees change.
- **Ads pay little per visitor.** As an illustration only, with an assumed ₹50 earned per 1,000 page views, one ₹49 sale equals about 1,000 page views. Real rates for Indian technical audiences vary and I cannot verify a figure; treat this as a way to compare, not a forecast.
- **Ads need approval and traffic first.** AdSense reviews the site before showing anything, and ads interrupt study. They make sense once you have steady search traffic.
- **₹49 is an impulse price.** The free lessons and the 348 public lesson pages do the selling.

A simple target to judge by: 1,000 sales is about ₹47,800 before tax. At a 2% conversion of visitors who reach a locked lesson, that needs about 50,000 such visitors. The 2% is an assumption to plan with; measure your real rate in the first month.

**Honest limit of the payment lock:** lesson text is delivered to the browser and hidden until a valid licence is present. A technical person could read it without paying. At ₹49 that is an acceptable trade for a site with no server and no running cost. If the price rises later, move the locked lessons behind the payment server (section 10).

## 5. Rights and legal checks before any money is taken

I am not a lawyer; these are the issues I found in the material, for you to decide or get advice on.

1. **`lectures` track (Stanford CME 295 transcripts).** Built closely from lecture transcripts. It is **left out of the public site by default** (`exclude_tracks`). Publish it commercially only with permission.
2. **AI and Python tracks** draw on public talks (listed in the page footer). They teach the ideas in new words with new code, which is normal for teaching, but read them once with a commercial eye and keep the credits.
3. **DevOps question bank:** CC BY 4.0. Commercial use is allowed with attribution; the attribution and licence notice are in its first lesson. Keep them.
4. **AI question bank:** MIT licence; the notice is in its first lesson. Keep it.
5. **roadmap.sh:** its licence forbids reusing its content. Nothing was copied. I used only the names of topics to see what the course lacks. Linking to roadmap.sh is allowed.
6. **"Acme MailArchive"** appears in about 95 places as the running example. It is a real product name. Using a product as an example is common, but consider a neutral example for a public course, and avoid anything from your employer's internal systems.
7. **Privacy:** progress stays in the student's browser. Payments share an email and payment ID with you through Razorpay. The privacy page describes this; adjust it if you add analytics.
8. **Business and tax:** Razorpay needs KYC (PAN, bank account, and a website showing contact, terms, privacy and refund pages; these pages are generated). Income is taxable. Whether you need GST registration depends on your turnover; confirm with an accountant.
9. **Certificates** say they are not accredited. Keep that wording.

## 6. Go-live steps

**Phase A. Publish free (1 to 2 days).**

1. Choose a name and buy a domain. "Agent School" is the working name; check that the name and domain are free to use.
2. Edit `course/site.config.json`: `name`, `tagline`, `domain`, and the `owner` block (name, support email, postal address).
3. Run `python3 build_site.py` and fix every warning it prints.
4. Host the `course/site` folder. Two free options:
   - **Cloudflare Pages (recommended, because the payment server also runs on Cloudflare):** connect the GitHub repository, build command `python3 course/build_site.py`, output folder `course/site`, then add your domain.
   - **GitHub Pages:** merge this branch to `main`, then Settings → Pages → Source: GitHub Actions. The included workflow builds and publishes on every push.
5. Open the site on a phone. Check a lesson, the lab, a quiz, the progress panel, an animated explainer, and "Add to Home screen". Turn on aeroplane mode and reopen it.
6. Add the site to Google Search Console and submit `sitemap.xml`.
7. Add privacy-friendly analytics (for example Plausible, Umami or Cloudflare Web Analytics) so you know which lessons bring visitors.

**Phase B. Turn on payments (2 to 4 days, mostly waiting for KYC).**

8. Create a Razorpay account and complete KYC. Stay in **test mode** for now.
9. Create the licence keys: `cd course/server && node keygen.mjs`. Put the PUBLIC key in `site.config.json` as `license_public_jwk`. Keep the PRIVATE key secret; never commit it.
10. Deploy the payment server: install Cloudflare's `wrangler`, set `ALLOWED_ORIGIN` in `server/wrangler.toml` to your site address, run `wrangler deploy`, then `wrangler secret put` for `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET` (test keys first) and `LICENSE_PRIVATE_JWK`.
11. In `site.config.json` set `"mode": "paid"` and `"api_base"` to the worker's address. Rebuild and publish.
12. **Test with Razorpay's test cards and test UPI:** pay, confirm the lessons unlock, clear the browser data, restore with the payment ID and email, try a wrong email (must be refused), and refund a payment in the dashboard then try to restore it (must be refused).
13. Switch the two Razorpay secrets to live keys. Make one real ₹49 payment yourself and refund it.

**Phase C. Grow (ongoing).**

14. Share individual lesson pages (they are complete, readable pages) on LinkedIn, Reddit, Telegram and WhatsApp groups for DevOps and data learners.
15. Watch three numbers weekly: visitors to lesson pages, share who open a locked lesson, share who pay.
16. Consider AdSense only when traffic is steady; then try `hybrid`.

**Costs:** a domain (roughly ₹800 to ₹1,500 a year depending on the name; check your registrar). Cloudflare Pages and Workers have free tiers that cover a new site. Razorpay charges per transaction. Nothing else is required.

## 7. What to add next, by demand

roadmap.sh publishes learning paths for about 90 roles and skills. Comparing its topic names with this course (names only, nothing copied), the course is strongest in DevOps, Kubernetes, Terraform, data engineering and AI engineering. The gaps that matter for paying learners in India, in the order I would build them:

| # | Track to add | Why | Interactive part |
|---|---|---|---|
| 1 | **SQL practice** (50 to 100 graded problems) | Asked in almost every data, backend and analyst interview; the data track teaches it but has few drills | A query box that runs SQL in the browser and checks the result |
| 2 | **Coding interview: data structures and algorithms in Python** | The largest demand among students and freshers | Run code against hidden test cases in the browser |
| 3 | **System design patterns** (caching, queues, API gateways, CQRS, event sourcing, rate limiting) | Senior interviews; extends the distributed-systems track | More animated explainers; capacity calculators |
| 4 | **DevSecOps and security basics** (OWASP risks, secrets, supply chain, cloud security) | Security is in every DevOps job description | Find-the-flaw exercises |
| 5 | **AWS hands-on** (IAM, VPC, EC2, S3, RDS, Lambda), aimed at the Solutions Architect exam | Certification is a strong buying reason | Architecture puzzles; a simulated `aws` command |
| 6 | **Backend APIs with FastAPI** (auth, REST design, testing, caching) | Completes the developer side | Run a small API in the lab |
| 7 | **Prompt engineering and building agents, practical** | Fast-growing interest | Needs a model API, so it costs money per use |
| 8 | **Data analyst path** (Excel, SQL, Power BI concepts, statistics) | Large beginner audience | Chart and query exercises |

Paths by role (for example "DevOps engineer in 12 weeks", "Data engineer in 16 weeks") would sell better than a list of tracks. They need no new lessons, only an ordered route through the existing ones with a progress bar and a certificate.

## 8. More interactivity and engagement

Already live: XP, streaks, daily goal, badges, certificates, flashcards, challenges, animated explainers.

Next, roughly in order of value for effort:

1. **More animated explainers** (each is a short job now that the engine exists): DNS resolution, TCP handshake, Git branching and merging, Docker image layers, Terraform plan and apply, a transformer's attention step, a rolling update with a failed health check.
2. **Role paths** with a visible map (see section 7).
3. **Daily challenge:** one lab task or SQL problem a day, feeding the streak.
4. **Real machines for Docker and Kubernetes:** link each such lesson to a free hosted scenario (Killercoda, iximiuz Labs, Play with Docker), or pay for an embedded sandbox provider. Running your own sandboxes costs money per student and needs abuse controls; not sensible at ₹49.
5. **Accounts and sync across devices:** needs a small backend and a login. Until then, progress lives in one browser; the licence can be restored on any device with the payment ID and email.
6. **Leaderboards and study groups:** need accounts first.
7. **An AI tutor** ("explain this error", "quiz me"): very engaging, but every question costs money, so it belongs in a higher-priced tier.
8. **Hindi and other Indian-language versions** of the beginner tracks.

## 9. Android and iPhone apps

- **Now:** the site installs from the browser ("Add to Home screen" / "Install the app") and works offline. No store needed.
- **Play Store later:** the site can be wrapped as a Trusted Web Activity (tools: Bubblewrap or PWABuilder). Google charges a one-time developer registration fee.
- **Important:** Google Play and Apple generally require their own in-app billing, with a service fee, for digital content sold inside an app. Read the current store policies before listing a paid version. The simplest path is to keep selling on the website and decide about store listings once there is traction.

## 10. Known limits and risks

| Risk | Effect | Mitigation |
|---|---|---|
| The app is one large page: about 11 MB, about 3 MB when compressed by the host | Slow first load on a weak phone connection; fast afterwards (cached) | Lesson pages under `/learn/` are small and load fast. Later: load each track on demand |
| The payment lock can be bypassed by a technical user | Some unpaid use | Acceptable at ₹49. Later: serve locked lessons from the payment server after checking the licence |
| Payment flow not yet run against real Razorpay | Possible surprises on first test | Phase B step 12 is a full test in Razorpay test mode before going live |
| Progress is stored per browser | A student who clears data loses progress (not the purchase) | Accounts and sync, later |
| Python in the browser lab could not be tested from the build machine | A lesson may behave differently in the browser | Try the data-engineering lessons in the lab on the live site; report any that fail |
| Legal pages are templates | May not fit your situation | Have them reviewed; fill every placeholder |
| Tools change quickly | Lessons go stale | Each lesson already tells students to check official docs; plan a review every 6 months |

## 11. Launch checklist

- [ ] Name and domain chosen; `site.config.json` filled in; build prints no warnings
- [ ] Rights review done (section 5); `lectures` stays excluded unless permission is obtained
- [ ] Site published; tested on an Android phone and an iPhone; installs; works offline
- [ ] Search Console set up; sitemap submitted
- [ ] Legal pages reviewed
- [ ] Razorpay KYC complete; test-mode purchase, restore and refund all behave correctly
- [ ] Live keys set; one real payment made and refunded
- [ ] Analytics in place; weekly numbers written down from day one

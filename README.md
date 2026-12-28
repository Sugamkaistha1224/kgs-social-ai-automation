# KGS Social AI Automation

Free-tier-first, faceless Hindi educational media pipeline. Generate two short reels and one image each day (08:00, 13:00, 20:00 Asia/Kolkata). No paid AI/video APIs are necessary: Pillow + FFmpeg create branded animated-card reels, and eSpeak NG provides offline Hindi narration. Optional Gemini hook generation is limited to public educational facts; default is deterministic and free. Narration is synthetic, and these are motion graphics, not photorealistic generative video. No copyrighted music is included. Topics repeat after the curated catalog cycles; expand data/topics.json using verified public facts.

## Before connecting
- Create a **private** GitHub repository (recommended for owner privacy) and upload the contents of this folder, including .github. Review default branch permissions and allow GitHub Actions. Set an Actions budget with stop usage enabled and disable paid overages. The 12-minute job cap × 90 monthly slots is a maximum 1,080 minutes before manual runs, but check your actual shared included quota. A public repository can use free standard runners, but exposes ownership and workflow logs.
- Vercel-ready dashboard is in dashboard/. Open index.html locally or host it on an appropriate plan. Vercel Hobby is personal/non-commercial only; do not deploy brand/business operations on Hobby. For zero subscription use the local dashboard. It reads an imported status.json file for private repos, or public GitHub API logs, and links to Actions and settings. No credentials are sent from the dashboard.
- Create a public Instagram professional account and authorize your own app at https://developers.facebook.com/. Use the currently supported login flow for new apps (Unified Login, Instagram Login, or Facebook Login depending on your dashboard), publishing permissions, and token for your own Instagram account. Confirm required app role/review/verification with Meta. Use the supported Graph version shown in your app. Tokens can expire; rotate in GitHub Secrets. Never paste your token into chat, source code, or the dashboard.
- Create a free Cloudinary account, no credit card or paid plan. Public HTTPS media URLs allow Meta to import assets. The code checks 25-credit or lower usage ceiling and stops at 75% where an actual credit limit can be verified. Consult your account's billing dashboard; if quota data isn't available the program refuses to publish. Media is removed after confirmed publication, with unresolved items requiring review.
- Optional Gemini API key: use a free-eligible text model only and never enable paid billing. It supplies an optional hook; the program falls back on the curated template on any error. It does not send private research or user names to Gemini.

## GitHub configuration
Settings → Secrets and variables → Actions → **Secrets**
- INSTAGRAM_ACCESS_TOKEN
- INSTAGRAM_ACCOUNT_ID (optional numeric override; Unified Login automatically discovers the authorized @kaisthagroups account)
- CLOUDINARY_URL (recommended single secret in the form cloudinary://API_KEY:API_SECRET@CLOUD_NAME; replace all placeholders with actual values)
- Alternatively, CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY, CLOUDINARY_API_SECRET (used when CLOUDINARY_URL is not configured)
- GEMINI_API_KEY (optional)

**Variables**
- INSTAGRAM_EXPECTED_USERNAME (optional override; defaults to kaisthagroups)
- META_API_VERSION (optional override; defaults to v27.0 for current Unified Login documentation, use a supported version)
- META_GRAPH_HOST (optional override; defaults to graph.facebook.com for Unified Login)
- GEMINI_MODEL (optional free-eligible model identifier)
- GEMINI_FREE_CONFIRMED = true only if you verified free model/key with no paid billing
- GENERATE_ENABLED = false to pause scheduled generation; otherwise enabled by default
- PUBLISH_ENABLED = false initially
- FREE_TIER_CONFIRMED = false initially; only turn true after checking all accounts and Actions spending limits

Run Actions → Check Instagram connection → Run workflow to verify the authorized account and Cloudinary quota without uploading media or publishing. No token value or numeric account ID is printed. A successful connection check does not guarantee publishing permissions; a single controlled publish test is still required.

Workflow schedules now generate previews by default, unless GENERATE_ENABLED is false. Publishing remains disabled unless PUBLISH_ENABLED and FREE_TIER_CONFIRMED both equal true and credentials are available. First run Actions → KGS Social AI → Run workflow, choose a slot, leave Publish unchecked. Download the media artifact and review audio, text, privacy, and logo. Repeat for afternoon and evening. Test publishing a single approved preview only after the Instagram account is authorized; set FREE_TIER_CONFIRMED and PUBLISH_ENABLED true, then select Publish. Once successful, enable GENERATE_ENABLED. The system is designed to run without daily prompts. GitHub schedule can be delayed, and public repos can be disabled after 60 days of inactivity. Fix any branch protection preventing safe log commits before enabling publishing; the workflow fails before publication if it can't persist its intent.

## Security and operations
No secrets committed. Never log provider requests or tokens. Identity check validates account ID and expected username. State is stored in data/status.json; per-day/slot published or ambiguous publish_pending rows cannot automatically re-post. If publish_pending remains, verify Instagram manually and reconcile the record before retrying; do not blindly reset. Repeated failed runs are not auto retried. Only confirmed publish receipts mark a record published. Run generation and publication serially to avoid duplicates.
 
Instagram captions include the requested company and portfolio links; the personal portfolio itself can disclose name/photo, even if reels are faceless. Remove PORTFOLIO in kgs.py if anonymity must also cover destination pages. Instagram captions may not display clickable URLs. The official logo is taken from the KGS website. No claims of viral results, research conclusions or free tool access are invented. Review and refresh the catalog; future/rapidly changing facts are intentionally not generated by the fallback.

## Run locally
Install Python 3.12, ffmpeg/ffprobe, espeak-ng, Noto Sans Devanagari, and libraqm. Font paths match Ubuntu. Install requirements then `python kgs.py --slot morning`. Without --publish, it only creates a preview. For visual-only QA (silent media, never publishable): `python kgs.py --slot morning --visual-test`. Run `python -m unittest discover -s tests`.

## Status
The repo is designed for dry-run and production gating. It does not create an Instagram account, provision credentials, enable a paid plan or guarantee a specific API acceptance. Before deployment, verify the applicable terms and current permissions:
- https://developers.facebook.com/documentation/instagram-platform/content-publishing
- https://docs.github.com/en/actions/concepts/billing-and-usage
- https://cloudinary.com/pricing
- https://ai.google.dev/gemini-api/docs/pricing
- https://vercel.com/docs/plans/hobby

## Free project dashboard via GitHub Pages
This public repository includes the same token-free static dashboard in `docs/`. To enable it, go to Settings → Pages → Build and deployment → Deploy from a branch → `main` and `/docs`, then Save. It displays the public status log and links to the workflow. Do not publish secrets. Anyone can see the public repository identity and status rows; choose private hosting and import the log locally if that is not acceptable. The `dashboard/` folder remains Vercel-ready for an appropriate plan.

# StackOverHack Round 2 submission package

Team ID: **TM-CF2EE972EFB**  
Team Name: **StackOverHack**  
Prepared from the current local repository on **1 December 2026**.

The package is in `TM-CF2EE972EFB_StackOverHack/`. It is a **review draft**, not a complete competition submission. The official sample was not provided. Folder and file choices other than `links.txt`, `raw_capture`, `capture_log.csv`, and `web_app` are provisional.

## Included files

```text
TM-CF2EE972EFB_StackOverHack/
  abstract.pdf                  # Five pages; member details pending on page 1
  links.txt                     # Empty until the six official keys are supplied
  narrated_video.mp4             # Four-minute SILENT master for human voice-over
  raw_capture/
    README.md                   # Original-file handling and pending evidence
    capture_log.csv             # Proposed header; no invented data rows
  web_app/                      # Runnable current working-tree snapshot
    README.md
    package.json
    package-lock.json
    LICENSE
    THIRD_PARTY_NOTICES.md
    next.config.mjs
    src/
    public/scenes/
    tests/fixtures/
    scripts/
    docs/
```

The `web_app` copy includes the current local model updates, not just the last Git commit. `web-app-manifest.json` records hashes outside the submission folder. Do not call the current hosted site or remote branch an exact match until those versions have been compared.

## Mandatory items still pending

| Requirement | Current status | Required to finish |
| --- | --- | --- |
| Team folder name | Correct local folder name; connector draft folder created | Upload the full final package to the intended Drive account |
| Drive access | Folder created; public access not yet verified | Set the folder and every file to Anyone with the link / Viewer; check signed out |
| Exact sample layout | Sample not received | Check all paths and filenames against the sample |
| links.txt | Empty placeholder | Supply the six exact official keys; fill one KEY=URL per line and nothing else |
| Abstract | Five-page technical draft generated | Add every member's Name, College, Current Year, and Programme; regenerate |
| Raw capture | Awaiting original videos | Add unedited phone files and complete the log using the official schema |
| Narrated video | Four-minute silent master | Add a team member's actual voice; review timing and audibility |
| Hosted app | Public HTML page responds at the linked Vercel URL | Verify all final model assets and interactions on that deployment |
| Public repository | Public GitHub page observed | Publish the intended Round 2 snapshot and use its explicit branch URL |
| Setup/dependencies/data/credits | Present in source and web_app | Keep them in the final public branch |
| API keys | Limited tracked-text pattern scan found no matches | Repeat against the final source and history before publication |

The [connector Drive draft](https://drive.google.com/drive/folders/18uvXVoPO0QyWt2zNBGn09r3Vlzflp6Ng) has the correct name and an initial abstract upload. It is private and is not the complete package. The signed-in Chrome accounts tested could not access it. The local abstract was updated after that initial upload, so use the local package as the current version. The connector cannot grant public folder access. Chrome folder upload also requires the ChatGPT extension's file-URL access, which was not enabled. The complete local folder and ZIP are the authoritative deliverables until a full upload and permission check succeed.

## Fill team metadata

Edit `team.json`. Each `members` entry needs `name`, `college`, `current_year`, and `programme`. Put the six exact sample keys in `official_link_keys`, in sample order. Put their URLs in `links` with matching keys. Set `round2_branch` to the actual submitted branch only after it exists remotely. Never invent sample keys or URLs.

`links.txt` is deliberately empty rather than populated with guessed keys. It is not valid for submission yet.

## Human voice-over

Use `narration-script.md` for the four-minute silent cut. Its timings match the technical cards and app footage. The recording shows the current local production build; it is not raw capture footage. Record the spoken narration in a team member's own voice. No AI/TTS audio is included.

## Rebuild

The generation scripts need Python with ReportLab, Pillow, pypdf, and pypdfium2. Video recording needs Playwright, Chrome, FFmpeg, and a running production app. These are submission-authoring tools, not application runtime dependencies.

```bash
python3 submission/build-submission.py
node submission/record-walkthrough.mjs
python3 submission/assemble-video.py
python3 submission/validate-submission.py
```

The recorder defaults to `http://localhost:3100`; set `NAMMA_RECORD_URL` to change it. Install Playwright locally, or set `NAMMA_PLAYWRIGHT_ROOT` to the directory containing its package. Start the production server with `npm run start -- --port 3100` after a build. The builder exports `video-work/round2/floor.json` from the current navigator for the diagram. The package builder and recorder can recreate the review assets, but the team must supply the missing identity and original media.

## Verification

The original checkout passed 33 tests, with 3 legacy placement tests skipped. The production build passed. A bounded scan of 77 tracked text files found no common credential-pattern matches and no tracked `.env` file. This is not a proof that the entire repository history has no secret. Runtime code was not changed to prepare the package.

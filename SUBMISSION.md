# DoraHacks BUIDL submission pack — Megicula Sentinel

Hackathon: https://dorahacks.io/hackathon/hskchainseoul/detail
Deadline: **Wed 3 Dec 2026, 11:00 WIB** (13:00 KST). Registration + submission
close at the same moment — register first, then submit the BUIDL immediately.

## BUIDL form fields (paste-ready)

- **Project name:** Megicula Sentinel
- **Track:** Track 1 — AI Agent Trading
- **Tagline:** A risk-caged AI trading agent on HSK Chain: the agent proposes,
  the on-chain vault disposes. Per-trade cap, daily cap and a −10% stop-loss
  are enforced by contract, not by the agent's own code.
- **Description:** (use README.md, sections "Why this design" + "Proof it works")
- **GitHub repo:** (insert after the repo is created — see steps below)
- **Demo video:** demo/demo.mp4 (upload to YouTube as Unlisted, paste the link;
  same flow as the Nightwatch demo)
- **Networks:** HSK Chain Testnet (chainId 133); mainnet deploy only if
  selected/win, per the rules.

## Kakang's personal steps (one action per step)

Tonight (Tue 1 Dec) — two short jobs:

1. **Claim testnet HSK (2 min, phone browser):** open
   https://faucet.hskchain.net/faucet
2. Paste this address into the faucet field:
   `0x58506d95D926A05A30775AB3F66EaAa106fb9bf7`
   (this is Muse's testnet burner for this project — NOT your wallet)
3. Solve the captcha, tap **"Send Me 1 HSK"**. Tell Muse "faucet done".
   → Muse then deploys everything to the real HSK testnet, runs a live
   agent session there, and updates the README with real contract
   addresses + explorer links.

Tomorrow morning (Wed 3 Dec, before 11:00 WIB):

4. **Upload the demo video:** YouTube → upload `demo/demo.mp4` (Muse sends
   the file) → visibility **Unlisted** → copy the link, send it to Muse.
5. **Open the hackathon page:** https://dorahacks.io/hackathon/hskchainseoul/detail
6. Log in to DoraHacks (the same account used for the Reactive BUIDL).
7. Tap **Register** for this hackathon and confirm.
8. Open **Submit BUIDL** and fill the form using the paste-ready fields
   above (Muse will send the final GitHub link + video link in chat —
   paste those two in).
9. Choose track **AI Agent Trading**, review once, tap **Submit**.
10. Screenshot the submitted BUIDL page and send it to Muse for the record.

## What Muse still does after step 3

- `forge build` → `python scripts/deploy.py` against https://testnet.hsk.xyz
- Live agent + market session on testnet; save log; update README +
  deployments.json with addresses and https://testnet-explorer.hskchain.net links
- Create the public GitHub repo `megicula-sentinel` via the browser route
  (GitHub App cannot create repos) and push this folder (`.keys/` excluded)
- Send kakang the repo link + final BUIDL text for step 8

## Claim-time note (NOT tonight)

If the project is demo-selected or wins, the rules require deploying the
contracts to **HSK Chain mainnet** to claim. That needs a small amount of
real HSK for gas — a separate decision for kakang at that time. Nothing
real-money happens tonight.

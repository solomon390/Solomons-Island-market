# SOLOMON'S ISLAND MARKET: Supply & Survival

<img src="game/assets/aftermarket-mark.svg" width="100" alt="Aftermarket logo" align="right">

The economy is the gameplay: gather, craft and run a business among merchants that run out of cash, close, and reopen when a player invests. The current chain implementation targets Ethereum Sepolia: items are ERC-1155 tokens held by managed in-game EVM identities, and the operator relayer pays gas. Email and guest play require no seed phrases or gas prompts; optional MetaMask sign-in uses `personal_sign`. The contract is deployed at [`0x1DCc53Ed7286c818DF071CE54202D7350d0263Db`](https://sepolia.etherscan.io/address/0x1DCc53Ed7286c818DF071CE54202D7350d0263Db); Etherscan source verification is still pending.

**[Play locally → 127.0.0.1:8080](http://127.0.0.1:8080)** · Run `npm start`, then choose **Enter development island**. No signup or wallet needed.

![The hosted Aftermarket island and exchange, showing merchant stock, cash, price explanations and a week of economic activity](docs/images/island-exchange-live.png)

*Actual hosted game, November 13. The exchange shows what merchants own, what they can afford and why their prices change. [Screenshot verification](docs/SCREENSHOT_EVIDENCE.json).*

## Verify the Sepolia chain

The OpenZeppelin ERC-1155 contract is [`contracts/SolomonIslandEconomy.sol`](contracts/SolomonIslandEconomy.sol), with Hardhat build, deployment and Etherscan verification tooling. It is deployed on Sepolia at `0x1DCc53Ed7286c818DF071CE54202D7350d0263Db` (deployment transaction [`0xbc9a2e…ff3e7`](https://sepolia.etherscan.io/tx/0xbc9a2e323d358af05626d26882cf053d071683e6d1c846e1d60b1a71a24ff3e7)); source verification is still pending. Read-only checks use Sepolia (chain ID `11155111`):

```sh
npm ci
npm run contract:build
npm run test:contract
npm run sepolia:preflight
npm run sepolia:items -- <address> [world-id]
```

Successful settlement receipts link to `https://sepolia.etherscan.io/tx/<transaction-hash>`. The previous [NEAR deployment evidence](docs/TESTNET_EVIDENCE.json), [hosted core-loop evidence](docs/DEMO_CHECK_EVIDENCE.json) and [hosted job evidence](docs/LIVE_JOB_EVIDENCE.json) are **historical only**: they are not Sepolia proof, and old NEAR assets and receipts are not bridged.

## Try it in 60 seconds

**Terminal first, for screeners without a browser or email.** Once the local service runs in connected mode with Supabase and Sepolia, run from a fresh clone:

```sh
npm ci
BASE_URL=http://127.0.0.1:8080 npm run demo:check
```

Against a configured Sepolia service, the checker creates an isolated guest through the API, gathers three timber, crafts furniture, runs the seven-day preview and verifies a final ERC-1155 item balance with a matching mint receipt. It prints the owner, item, Sepolia Etherscan link and before/after prices, and exits non-zero on failure. This complete check takes several minutes, including the one-minute preview and asynchronous settlement. No successful hosted Sepolia run is claimed yet. [PowerShell syntax and optional sale check](docs/OPERATIONS.md#browser-free-screener-check).

**In the browser, start the loop in about a minute:**

1. Open [127.0.0.1:8080](http://127.0.0.1:8080) after `npm start` and choose **Enter development island**. Open **Phone → Playbook** for controls and the first-sale guide.
2. **Phone → Map → Forest** marks your destination. Walk beside a tree and gather three timber. Use WASD/arrows or the touch joystick; F interacts, G performs the secondary action.
3. Walk to **Oak & Iron** (24, 7). **Phone → Business → Craft furniture** consumes three timber and $2 game credits; production takes eight island seconds.
4. **Phone → Marketplace → Sell** exchanges furniture for game credits, subject to merchant cash and capacity. Or accept a **Jobs** delivery first, bring its goods to the employer and collect the reserved wages.
5. Open the island exchange and start **Seven days. One minute.** Watch prices, stock, cash and trade counts change. Recovery investment pays a closed merchant's arrears and restores working capital.
6. In the exchange, scroll to **Inventory → Verify on-chain → Refresh verified inventory**. Ownership and receipts are optional details; recent actions may still be awaiting settlement. The headless checker retains its item; selling consumes it and produces a separate receipt.

<p align="center">
  <img src="docs/images/merchant-jobs-mobile-live.png" width="260" alt="Hosted phone Jobs app: merchant shortages, delivery goods and wages">
  <img src="docs/images/playbook-mobile-live.png" width="260" alt="Hosted phone Playbook explaining movement and the game loop">
</p>

*Earn wages from merchant shortages, then build toward your own Trading Post. The phone also holds messages, tracking, in-game text calls, inventory and the Playbook. These are real hosted screenshots in a mobile-sized viewport, not physical-device performance evidence.*

**Build a business worth returning to.** Phone → **Regulars** lets merchants reserve
funded orders, collect from your shelves and return on later island days. Paid
collections build relationships and larger budgets; the shop report records
sales and earnings while you are away. Phone → **Town** adds three paid community
projects with visible market improvements and an announced festival/harvest
calendar that changes real prices. [Rules, controls and verification](docs/RETENTION.md).

## Track 9: Games With Real Economies

| Track example / game loop | Where to verify | Status |
|---|---|---|
| Economy drives play | [30-second / five-minute / session loop](docs/GAME_LOOP.md); finite stock, production, expenses and player decisions | Implemented; historical hosted gather/craft/sell and week checks |
| NPC wallets and inventories | [Settlement](server/evm.cjs), [on-chain inspector](scripts/onchain-items.cjs); distinct merchant owner in [historical NEAR evidence](docs/DEMO_CHECK_EVIDENCE.json) | Managed EVM identities implemented; Sepolia balances require deployment |
| Autonomous merchants | [Shared simulation](shared/core.js), [readable merchant rules](shared/merchant-rules.js); NPC procurement, production and trade | Rule-based economy; optional bounded Groq proposals |
| Prices from stock and demand; explain decisions | `shared/merchant-rules.js`; exchange quote reasons/tooltips | Implemented; hosted week changes all six recorded quotes |
| Bankruptcy and investment recovery | Merchant cash, bills, arrears and closure rules | Engine/browser verified; not a new hosted recovery receipt |
| Player-owned market | Trading Post stock, pricing, capital and upgrades; [historical NEAR licence evidence](docs/LIVE_GAME_EVIDENCE.json) | Soulbound ERC-1155 licence implemented; separate island per player; Sepolia deployment pending |
| Repeat customers, construction and economic events | [Retention loop](docs/RETENTION.md), `server/retention.cjs`, readable calendar/budget rules | Implemented; local browser, API and database checks; hosted proof is recorded separately |
| ERC-1155 items in one contract | [Solidity contract](contracts/SolomonIslandEconomy.sol) and Hardhat commands above | Implemented; not yet deployed or source-verified on Sepolia |
| Social **or email** sign-in, invisible chain | Supabase email links through Resend, managed in-game EVM wallets and optional MetaMask `personal_sign`; [live email proof](docs/EMAIL_VERIFICATION.json) | Hosted email send, provider delivery, actual link return, reload and guest verified; Google disabled; Sepolia deployment pending |
| One week in about a minute; offline evolution | [Elapsed-time scheduler](server/simulation.cjs), same fixed-step rules at 49× | Hosted preview verified; idle islands catch up when loaded |

The [track prompt](https://github.com/nearai/near-hackathon-prompt-examples/blob/main/tracks/09-games.md) and [live organizer rules](https://nearhackathon.com/HACKATHON.md) are the historical source of this mapping. The full [requirements checklist](HACKATHON_REQUIREMENTS.md) distinguishes implementation from verification. The current Sepolia migration is a new ledger, not a claim that historical NEAR deployment evidence now proves Sepolia operation.

## How Ethereum Sepolia is used

Each merchant has its own managed EVM address and ERC-1155 inventory in `SolomonIslandEconomy`, not a separately funded Ethereum account. The relayer-only `settleWorld` function applies ordered world revisions; item IDs `0..7` cover cash, timber, furniture, ore, gold, maize, cassava and milk.

| System | On-chain | Off-chain / trust boundary |
|---|---|---|
| Items | ERC-1155 timber, furniture, ore, gold and farm goods | Server validates actions; ordered checkpoints mint/burn net changes |
| Player wallet | Stable managed EVM address and confirmed token balances | Address derived from the user ID, actor and server-held `EVM_WALLET_MASTER_KEY`; custodial, not MPC |
| Merchants | Distinct per-island managed EVM addresses and token balances | Server-managed identities; autonomous rule-based merchants, not independently signing accounts |
| Credits | `cash` ERC-1155 token mirrors integer game cents | Non-redeemable game credits; no ETH/fiat backing |
| Business | Soulbound licence whose token ID hashes `trading-post:<world-id>` | Server validates acquisition, investments, prices and upgrades |
| Fees | Operator relayer pays Sepolia gas | Email/guest players manage no keys or gas; MetaMask is an authentication option |
| Persistence | Confirmed ownership and replay-protected world revisions | Supabase `commit_game` and durable `chain_outbox`; asynchronous settlement |

Groq dialogue and bounded merchant proposals use the owner's configured `openai/gpt-oss-20b` model. The owner reports it working; automated provider tests use mocks. AI cannot calculate authoritative balances, bypass trade validation or change the deterministic pricing rules. [Agent boundaries](docs/MERCHANT_AI.md).

## Baseline, hackathon work and AI disclosure

Available history starts with a [November 9 import](https://github.com/investorVOU/Aftermarket/tree/957283d) of the earlier Claude-generated v0.6 game. That import already contains backend/contract work; it is not an untouched pre-hackathon baseline. The island, characters, camera, phone and original local simulation are disclosed as baseline.

Persistent server economy, atomic saves/outbox, the original NEAR settlement, the screener checker, merchant jobs, repeat customers, town projects and guest recovery were developed during the hackathon. The current chain implementation replaces NEAR settlement with Ethereum Sepolia; historical NEAR assets are not bridged. [Published main branch](https://github.com/investorVOU/Aftermarket/tree/main) · [import-to-main diff](https://github.com/investorVOU/Aftermarket/compare/957283d...main) · [history limitations](docs/BASELINE.md). Historical tags are not presented as the final release.

AI use: baseline generated with Claude; backend, historical NEAR work and subsequent improvements developed with Codex assistance. Libraries include Three.js, Supabase JS, Postgres.js, ethers, OpenZeppelin contracts, Hardhat, esbuild, PGlite and jsdom. Project code is [MIT](LICENSE); third-party licences remain with their authors. No Sepolia deployment, NEAR Intents integration or NEAR Auth/MPC login is claimed.

## Architecture and commands

```text
Three.js island + phone → authenticated server intents → deterministic economy
                                                       ↓
                              atomic Supabase save + transactional outbox
                                                       ↓
                             sponsored Ethereum Sepolia settlement
```

Local movement is predicted immediately and reconciled with authoritative state. Economy, inventory and ownership remain server-authoritative. [Architecture](docs/ARCHITECTURE.md), [merchant jobs](docs/JOBS.md), [operations and local setup](docs/OPERATIONS.md), [Resend email setup](docs/EMAIL_DELIVERY.md), [claim audit](docs/README_CLAIMS.md).

Island lighting follows the persisted clock through dawn, day, dusk and night,
with warm windows and lamps. The right-side **Camera** tab contains zoom, orbit,
tilt and reset controls. **Your next move** collapses to a compact objective and
remembers its state on this browser. [Layout and lighting checks](docs/NIGHT_SIDEBAR_VERIFICATION.json)
use local desktop/mobile Chrome; [clock-cycle verification](docs/CLOCK_CYCLE_VERIFICATION.json)
uses the actual development week preview.
The [November 14 hosted follow-up](docs/SMOOTH_HOSTED_VERIFICATION.json) verifies
public guest entry at the live 200-account quota and the real hosted clock cycle.

[Feature brief for the narrated demo](docs/AFTERMARKET_FEATURES_FOR_VOICEOVER.md) includes gameplay facts, footage suggestions and the boundaries a voice-over should preserve.

```sh
npm ci
npm run build
npm run lint
npm test
npm run contract:build
npm run test:contract
```

### Known limitations

- Hosted email delivery was confirmed by Resend and the actual verification link returned to a persistent island. Physical inbox placement and a second physical device remain unverified. Guest entry is a separate demo convenience. Google is disabled; adding OAuth is optional.
- Each player has a separate persistent island. There is no shared multiplayer/P2P market; one backend instance is supported.
- New guest accounts have a rolling 24-hour creation quota. The Blueprint defaults to 200; existing Render services must update the older explicit value of 30. Email sign-in remains a separate path. [Guest capacity settings](docs/OPERATIONS.md).
- The Sepolia contract has not been deployed. No local `.env`, funded relayer, contract address, transaction hash, Etherscan source verification or live Sepolia proof is supplied.
- Custodial managed EVM identities and a privileged settlement relayer; no MPC, managed-key export or external-transfer indexer. Pending settlement can delay final ownership. Old NEAR receipts remain historical and are not bridged.
- Short accelerated Chrome samples do not establish physical-phone FPS or universal smoothness. Render cold starts and upstream service latency affect entry and confirmations. [Measured performance](docs/PERFORMANCE.md).
- Phone loans have local financial/API/browser verification; no hosted loan receipt is claimed. Groq live operation is owner-reported, not independently reverified here.
- A local gameplay overview is recorded; public video and X demo-post URLs have not been provided. The public repository and hosted game alone do not complete the organizer's final submission process.

# AFTERMARKET operations

Email delivery and exact Resend/Supabase SMTP configuration are in
[EMAIL_DELIVERY.md](EMAIL_DELIVERY.md). SMTP is configured on Supabase; adding a
Resend key to Render alone does not enable email sign-in delivery.

## November 13 publication and guest recovery

The owner authorized publication to main and the review branch. No force push or
default-branch change was needed. The phone credit system needs no new database migration: debt and lender cash
use the existing atomic snapshot/outbox save. Its Sepolia settlement still needs
verification after deployment. Configure and back up `EVM_WALLET_MASTER_KEY` for
the new managed EVM identities; historical NEAR identities are not carried over.

See [performance and connection evidence](PERFORMANCE.md) for the measured guest
timeout, hosted/client comparison and Render guidance. The current Blueprint's
free service may sleep; choosing an always-on instance is an owner action and was
not performed here. No Supabase setting change was identified as necessary to fix
the observed client timeout. Personal email/Google callbacks remain unverified.

Optional Groq setup is in [MERCHANT_AI.md](MERCHANT_AI.md). Add `GROQ_API_KEY` only
to private server environment variables. A server key enables the integration
unless `GROQ_AGENTS_ENABLED=false` is explicitly set. Use that flag to disable it.

The faster guest route now prefetches availability (without creating accounts),
reuses the identity verified by password sign-in, skips an impossible prior save
for a new guest and sends its atomically saved island in the guest response.
The client can enter when that saved response arrives, while the Supabase SDK persists the session;
it no longer needs an extra world request or a warm-up read after fresh config.
No anonymous-auth setting change is required. Cold starts and upstream latency
remain outside this code's control; performance claims need live measurements.

Guest preparation keeps at most one unused private session ready while the
welcome page opens. Claimed identities are never shared. Preparation counts
toward the daily demo account cap and can be disabled with
`DEMO_GUEST_PREWARM=false`. It creates no on-chain assets until a player claims
and saves the island. The prewarm slot is in memory, not a shared demo login.

The browser retries transient configuration reads automatically. Guest POSTs
carry a private random request ticket; one retry recovers the same response
instead of creating another identity. The server caches tickets for five minutes,
within one process. A restart discards this cache. Never log ticket/session values.
Validation and capacity errors are not automatically retried. For judging traffic,
review `DEMO_GUEST_DAILY_LIMIT` (maximum 200); the Blueprint and unset-value
default now use 200. Existing Render services can retain the older explicit value
30: change that environment variable to 200 and save/redeploy. A Git push does not
automatically replace manually configured Render environment variables. The cap
counts real demo identities created during the preceding rolling 24 hours, not
calendar-day midnight. Failed public entry at the cap does not mean a database
outage. Do not delete existing players to reset it. `/api/config` reports the
effective `guestDailyLimit` without listing accounts or exposing their data.
An always-on Render instance is still required to avoid free-tier spin-down waits.

[Merchant delivery jobs](JOBS.md) use the existing JSON snapshot and transactional
outbox. No database migration is needed for jobs. Preserve the EVM wallet master
key after Sepolia cutover: the `jobdesk` reserve is another managed EVM identity.

The normal screener command retains the crafted item. For an additional real
sale and matching burn receipt check:

```powershell
$env:BASE_URL='https://aftmarket.xyz'
$env:DEMO_CHECK_SELL='true'
npm run demo:check
```

The optional run writes `docs/DEMO_SALE_CHECK_EVIDENCE.json`; it does not replace
the historical NEAR retained-item proof. Against a configured Sepolia service, it creates
a real guest and uses relayer-paid Sepolia gas. Configuration/guest requests allow
60 seconds for service startup, and failures still exit non-zero. No hosted
Sepolia sale has been verified yet.

Connected chain settlement is **Sepolia-only**. Never put EVM private keys,
Supabase secret keys, database credentials, refresh tokens, credential-bearing RPC
URLs or the wallet master key in Git, screenshots or public logs. The deployment
key and admin configuration are local-only and are not needed by the web server.

## Local modes

A fresh clone runs without credentials using `npm ci` and `npm start` on Node
22.14 or newer. It uses SQLite in `.local/`, a local identity, and no on-chain
assets. The UI says LOCAL DEVELOPMENT. Do not copy a development identity or
SQLite database into a public service.

For connected play, create a private `.env` from `.env.example`. No local `.env`
currently exists. Supply your own Supabase credentials, deployed Sepolia contract
address and relayer/master keys; no funded account is provided. After deployment
and configuration, the UI's guest path uses real Supabase Auth and Sepolia
settlement. It requires the server-only Supabase secret key; Google configuration
is not needed for it.

## Environment variables

| Variable | Connected Sepolia deployment |
|---|---|
| `GAME_MODE` | `connected` |
| `HOST` | `0.0.0.0` on Render; `127.0.0.1` locally |
| `PORT` | Render supplies it; local default 8080 |
| `SUPABASE_URL` | `https://ytfioiujcitikvgbfxwg.supabase.co` for this project |
| `SUPABASE_PUBLISHABLE_KEY` | Project publishable/anon key; may reach the browser |
| `SUPABASE_SECRET_KEY` | Server only; required for HTTPS persistence and guest provisioning |
| `DATABASE_TRANSPORT` | `rest` for HTTPS RPC; `postgres` for direct Postgres.js |
| `DATABASE_URL` | Needed for migrations and optional direct SQL transport; percent-encode the password |
| `EVM_NETWORK` | `sepolia`; settlement/deployment commands reject other networks |
| `EVM_SETTLEMENT_ENABLED` | `true` for connected Sepolia settlement |
| `SEPOLIA_RPC_URL` | Primary Sepolia JSON-RPC endpoint; keep credential-bearing URLs private |
| `EVM_FALLBACK_RPC_URL` | Optional private Sepolia fallback JSON-RPC endpoint |
| `EVM_CONTRACT_ADDRESS` | Actual deployed `SolomonIslandEconomy` address; currently unset pending deployment |
| `EVM_RELAYER_PRIVATE_KEY` | Server-only relayer key; its account must hold Sepolia ETH for gas |
| `EVM_WALLET_MASTER_KEY` | Backed-up 32-byte hex key; derives stable managed player/merchant EVM addresses |
| `EVM_CONFIRMATIONS` | Required receipt confirmations; default `1`, constrained by the relayer to 1–12 |
| `EVM_CONFIRMATION_TIMEOUT_MS` | Confirmation wait budget; default `120000` |
| `EVM_DEPLOYER_PRIVATE_KEY` | Local deployment only, **omit from Render**; relayer key is the deployer fallback |
| `EVM_ADMIN_ADDRESS` | Local deployment/verification role check; defaults to deployer, **omit from Render** |
| `ETHERSCAN_API_KEY` | Local Etherscan source verification/preflight only; not a browser value |
| `DEMO_GUEST_ENABLED` | `true` to expose the isolated guest entry path |
| `DEMO_GUEST_DAILY_LIMIT` | Default 30; quota checked against real Auth users, creation serialized by the single server |
| `SUPABASE_GOOGLE_ENABLED` | `true` only after Google OAuth is configured in Supabase |
| `APP_ORIGIN` | Exact HTTPS custom-domain origin, or omit on Render to use `RENDER_EXTERNAL_URL` |

After Sepolia cutover, do not change `EVM_WALLET_MASTER_KEY` for existing islands:
it derives different managed EVM addresses, and the server rejects a mismatch with
an already saved wallet. Sepolia identities use a new derivation domain and do not
inherit historical NEAR accounts. Keep one backend instance; distributed island
leases are not implemented.

## Database

The four migrations in `supabase/migrations/` were applied to this project.
Use a complete reachable URI from Supabase's Connect panel for a new database:

```sh
npm run db:check
npm run db:migrate
npm run db:verify
```

The migration runner uses transactions and private `app_internal.migrations`
checksums. Do not edit applied migrations or apply these files through a second
migration runner. Public game tables have RLS; clients read only their own rows
and cannot write balances or invoke privileged commits. `commit_game` atomically
writes the snapshot, durable command ID, history and settlement outbox.

HTTPS RPC calls use the same PostgreSQL transaction function as direct SQL.
`DATABASE_TRANSPORT=rest` avoids requiring a persistent TCP pooler connection on
the web host. Direct SQL remains available for migrations and local operations.

## Authentication

Configure Supabase Auth Site URL and allowed redirects to the deployed app's
exact origin. Configure SMTP for reliable real email delivery. For Google,
configure its OAuth client in Supabase and enable `SUPABASE_GOOGLE_ENABLED`.
Google was disabled when checked; real inbox/Google callbacks have not been
verified. The server verifies access tokens using `auth.getUser`.

Guest entry is a demo convenience: the server creates an isolated, preconfirmed
Supabase account at a generated `.invalid` address and signs it in with a random
server-generated password. No email is sent. Only its session tokens are returned
to that browser. The admin client is separate from the signed-in client. Guest
accounts have the same own-player RLS isolation, and their demo origin is stored
in server-controlled `app_metadata`. They are not proof of a verified email or
Google identity. Signing out or losing the browser session loses guest access.

The server caps creation to prevent unbounded demo signup. With REST transport,
it stops guest creation at 1,000 total Auth users pending an operator quota review.
No shared demo password, server key or private managed-wallet key reaches the browser.
Optional MetaMask sign-in remains: the server issues a one-time nonce, MetaMask
uses `personal_sign`, and the server recovers the signer for a wallet-scoped session.
This is authentication only; the relayer still signs and pays for settlement.
NEAR Auth/MPC is not used by this release.

## Sepolia deployment and verification

The Solidity/OpenZeppelin ERC-1155 implementation and Hardhat tooling are present,
but **no real Sepolia deployment has occurred and no local `.env` exists**. No
contract address, deployment transaction, funded account, Etherscan source
verification or live Sepolia evidence is claimed. Historical NEAR accounts,
receipts and evidence files do not establish a Sepolia deployment and are not
bridged.

Create the private operator environment, leave `EVM_CONTRACT_ADDRESS` unset for a
new deployment, and fund the deployer with Sepolia ETH. Then run:

```sh
npm run contract:build
npm run test:contract
npm run contract:deploy
# Set the command's actual output address as EVM_CONTRACT_ADDRESS first:
npm run contract:verify
npm run sepolia:preflight
```

Deployment refuses to create a replacement ledger when `EVM_CONTRACT_ADDRESS` is
already configured. It checks chain ID `11155111`, deploys with separate admin and
relayer roles, waits for the deployment receipt and records the actual result in
`.deployments/sepolia.json`. Keep the deployer key local. `contract:verify`
compares deployed bytecode with the Hardhat artifact, submits the source to
Etherscan, performs a real checkpoint and replay, checks the ERC-1155 balance, and
records a Sepolia receipt only if those steps succeed. These are instructions for
a future operator run, not evidence that one happened.

`sepolia:preflight` is read-only: it signs and deploys nothing. It checks the
network, configuration, chain ID, finalized bytecode, admin/relayer roles, relayer
Sepolia ETH and public explorer configuration. With `ETHERSCAN_API_KEY`, it also
checks verified source. A missing deployment, key, role, balance or verification
is a failed prerequisite, not something to bypass.

The relayer pays Sepolia gas and serializes settlement. Supabase `commit_game`
commits the authoritative intent and durable `chain_outbox` first; pending inventory
is not a confirmed on-chain balance. Strictly increasing world revisions make
retrying a checkpoint safe. The relayer-only `settleWorld` can mint/burn ERC-1155
resources and non-redeemable game credits; disclose that trust boundary. Each
merchant has its own managed EVM address and contract-held inventory, not a
separately funded Ethereum account. Managed-key export is not offered.

Read items and, optionally, a world's soulbound trading-post licence without a
signer:

```sh
npm run sepolia:items -- <address> [world-id]
```

`npm run verify:live` is an **opt-in live integration check** for an already
deployed and configured Sepolia service. It creates a real guest, walks via normal
movement intents, gathers, crafts and sells, then checks final ERC-1155 balances
and matching receipt events. It writes session material only to ignored
`.local/qa/` and spends relayer Sepolia ETH, never mainnet funds. Do not run it as
a default unit test or before the deployment prerequisites pass. No live Sepolia
verification result is claimed yet.

If the connected server is already running, set `VERIFY_BASE_URL` to its origin
before running the verifier. This tests the existing service and avoids starting
a second worker against the same outbox. Without it, stop other connected server
instances before running the self-hosted verifier. `sepolia:preflight` compares
final deployed bytecode with the actual local Hardhat artifact rather than
assuming every compiler build is byte-for-byte identical.

Set `VERIFY_BUSINESS=true` to include First Trade, harvesting for a real workshop
contract and Trading Post acquisition, then verify the soulbound licence's actual
mint event and balance on a configured Sepolia deployment. This is a longer
progression check than the short gather/craft/sell walkthrough; its earlier NEAR
completion is historical, not a completed Sepolia check.

## Existing-world cutover

Sepolia is a new ledger, not a token bridge. For an existing NEAR-backed database,
stop the live worker, back up Supabase configuration/state, and drain or archive
pending historical NEAR outbox jobs so they cannot be submitted to Sepolia. Deploy
and source-verify the new contract first, configure its relayer and confirm that
the relayer has Sepolia ETH.

Run the one-time maintenance command only within that controlled cutover. Its
explicit flag confirms that every live worker is stopped:

```sh
npm run sepolia:migrate -- --confirm-worker-stopped
```

The migration reconstructs each saved economy into a full-state EVM checkpoint,
assigning new managed EVM addresses while preserving gameplay balances and
licences. It drains the EVM outbox and audits every migrated world's revision,
ERC-1155 balances and licence against Supabase. If settlement remains incomplete,
keep gameplay closed and rerun the same migration command to resume and audit;
use `npm run settlement:drain` only for the separate operator-recovery procedure
below. Existing NEAR receipts remain on NEAR and must not be represented as
Sepolia transactions. This cutover has not been performed.

## Render

Deploy the single Node Web Service described in `render.yaml` after the owner
approves pushing the local branch. Build: `npm ci && npm run build`. Start:
`node server/index.cjs`. Health: `/api/health`. Do not use a static-site service.
Render supplies `PORT`; the server binds `0.0.0.0` and defaults to connected mode.
An explicitly configured hosted development mode is rejected.

Set the secret variables from the table. The Blueprint includes public IDs and
Sepolia settings, not secrets; its contract address remains empty until a real
deployment supplies one. Its free plan was chosen to avoid spending real hosting
funds. Free services can sleep and cold-start; timestamp catch-up advances their
economy on resume. This is not an uptime guarantee. To keep a continuously warm
demo through **2026-11-18** (ideally November 25), the owner must select and fund
an appropriate always-on plan or accept free-tier cold starts. No paid plan was
created or funded by the agent.

After Sepolia deployment and Render configuration, verify `/api/health` reports
configured `sepolia`, guest login, a saved trade after refresh, a Sepolia Etherscan
receipt, and reopening the same email account on another device. Replace the
README's demo/video/X placeholders only with actual public URLs. Live Sepolia
Render verification remains pending the actual contract deployment and operator
configuration; local successful binding is not a deployed demo.

## Failures and recovery

- Pending settlements: inspect the ordered outbox, relayer Sepolia ETH balance,
  relayer role, contract address, confirmations and RPC health. A failed head job
  delays later jobs. Never mark a failed job confirmed manually. The UI's inspector
  reads the latest confirmed RPC state.
- Lost connection: reload confirmed state; durable command IDs and optimistic
  revisions protect atomic writes. Do not restore only one side of a DB/chain pair.
- Free-tier sleep: expect catch-up; offline time uses the same simulation rules.
- Multiple servers: unsupported for the same island; keep a single instance.
- External token transfers: ERC-1155 item transfer methods exist, but trading-post
  licences are soulbound and external item-transfer indexing back into gameplay is
  not implemented. This demo does not expose managed-key or asset export.

## Publication and submission

The repository was already public when checked read-only. The local branch/tag
plan is in `BASELINE.md`. No push, visibility change, paid action, mainnet call,
social post or hackathon submission is authorized by this document.

Before November 14, 23:59 UTC, the owner must approve the exact Git publication,
record the video, publish the X post and confirm the final submission payload.
The agent must not create the mainnet prize-payout account on the owner's behalf.

## Browser-free screener check

With a private configured local `.env`:

```sh
npm ci
npm run demo:check
```

The check starts the real server on an available loopback port when needed. It
reuses a running connected server on `PORT`/8080 to avoid a second relayer. Do not
run multiple connected server instances against the same island/database.

After the hosted demo has actually been migrated and configured for Sepolia, use
it from a fresh clone without operator keys:

```sh
BASE_URL=https://aftmarket.xyz npm run demo:check
```

PowerShell:

```powershell
$env:BASE_URL='https://aftmarket.xyz'
npm run demo:check
```

The HTTPS custom domain and actual guest/session requests were verified on
November 12. `DEMO_BASE_URL` remains a supported alias. `DEMO_RPC_URL` selects a
Sepolia RPC for independent receipt queries. The default is the configured
`SEPOLIA_RPC_URL`/public Sepolia endpoint, and the RPC must report chain ID
`0xaa36a7` (`11155111`).
Development/off-chain targets fail explicitly. Movement uses collision-checked
`/api/sync`; gathering/crafting use normal validated actions, without teleporting
or changing balances directly. Allow roughly 2–3 minutes; a settlement backlog
or unavailable RPC can exceed that time and fail verification. Successful public
evidence goes into `docs/DEMO_CHECK_EVIDENCE.json`, without credentials or sessions.
Evidence written before this migration is historical NEAR evidence, not a live
Sepolia result.

`POST /api/guest` with JSON `{}` returns a real isolated session and managed EVM
address after saving the initial world. Keep its access/refresh tokens private.
Use Bearer authorization for gameplay endpoints. The client needs no email,
CAPTCHA, Supabase admin key or EVM private key; the server needs its private
operator configuration and available guest capacity.

The normal relayer now drains up to eight consecutive checkpoints per cycle,
stopping at the first failure and preserving original receipts on replay. It
refreshes a stale relayer nonce and retries the same protected checkpoint at most
twice. Operator recovery uses:

```sh
npm run settlement:drain
```

Prefer stopping the normal server first, then restarting it after recovery.
Recovery validates Sepolia and processes at most 250 stored checkpoints or ten
minutes. It does not change simulation balances, skip failed jobs or invent
confirmations. A retiring relayer can still cause nonce contention; stop that
process rather than starting more workers. Windows may protect a process started
outside this agent session; its owner must restart that terminal to load the new
server code and `.env` values.

## Phone and movement

NPC dialogue now persists in phone threads, capped at 100 messages per contact.
Messages and in-game text calls read the deterministic NPC state. Tracking follows
live positions without teleporting. Calls do not connect to real phone numbers or
voice services.

Presentation movement predicts collision-checked steps between server responses,
reconciles snapshots above a 0.65 m error and stops predicting after one second without an update. Server
position/range checks, inventory and all economic mutations stay authoritative.
Close walls raise the camera; a minimum-distance overhead fallback avoids placing
it inside the player's head. Browser viewport checks with added network delay
are recorded in `PLAYABILITY_EVIDENCE.json`; physical-device frame rate is unverified.

## aftmarket.xyz deployment handoff

The earlier hosted `/api/config` returned connected testnet with `configured:true`
and `guestEnabled:true`, and an actual guest session loaded with
`Origin: https://aftmarket.xyz`. That was the historical NEAR configuration; it
does not establish a current Sepolia deployment or guest chain check.

For the Sepolia cutover, keep Render `APP_ORIGIN=https://aftmarket.xyz`,
`GAME_MODE=connected` and `DEMO_GUEST_ENABLED=true`; set `EVM_NETWORK=sepolia` and
`EVM_SETTLEMENT_ENABLED=true`. Populate `EVM_CONTRACT_ADDRESS` only from the actual
deployment, and configure the Sepolia RPC/fallback and confirmation settings.
Keep relayer, EVM wallet-master and Supabase secrets private. Deployer/admin and
Etherscan credentials stay local. Use the prepared publication plan before
redeploying the candidate; no Git push, default-branch change or Render settings
change is performed by these file edits.

For personal email/Google login, the operator must set Supabase Site URL and
allowed redirect URLs to `https://aftmarket.xyz` (and configure SMTP/Google if
offered). These callbacks remain unverified; Google is disabled in observed
hosted config. Do not enable its button until the provider works end to end.

After approved publication, an actual Sepolia deployment and a passing preflight,
deploy the reviewed commit in Render and rerun:

```powershell
$env:BASE_URL='https://aftmarket.xyz'
npm run demo:check
```

The checker slows near route waypoints based on measured HTTP latency so it does
not repeatedly overshoot them on a distant server. This uses ordinary bounded
movement input, not a teleport or balance bypass. Its complete route/week/chain
result is distinct from guest authentication alone; see `README_CLAIMS.md`.

The candidate removes synchronous persistence from movement responses. A single
background save captures a snapshot, then permits simulation while its database
commit is pending; financial actions still queue behind it and remain exclusive.
Autosaves are not enqueued repeatedly while a save is active. Snapshot revisions,
outbox checkpoints and command deduplication retain their existing atomic commit.

## Sepolia RPC fallback

Set `SEPOLIA_RPC_URL` to the primary Ethereum **Sepolia** JSON-RPC endpoint and,
optionally, `EVM_FALLBACK_RPC_URL` to a private fallback in the local `.env` and
Render secret environment. A credential-bearing URL must never be placed in
browser code, README examples, screenshots or Git. No separate provider-management
API key is required by the RPC router.

Both contract reads and ethers transaction transport use the same bounded router.
Each provider must return `eth_chainId` `0xaa36a7` (`11155111`) before receiving
queries or signed transactions. A failed provider cools down for 30 seconds;
transport retries reuse identical JSON-RPC parameters, including exactly the same
signed transaction bytes. Deterministic nonce or contract errors are not disguised
as network failover. Endpoint URLs and upstream response bodies are excluded from
error messages and public config.

Use Ethereum JSON-RPC methods such as `eth_call`, `eth_getTransactionReceipt` and
`eth_sendRawTransaction`; NEAR `status`, `block` and `query` methods are not part
of the current adapter. The old `QUICKNODE_VERIFICATION.json` result is historical
NEAR fallback evidence, not verification of a Sepolia fallback. Set the secret
`EVM_FALLBACK_RPC_URL` in Render only with an actual Sepolia endpoint, then
redeploy. Keep relayer and EVM wallet-master credentials unchanged and private.

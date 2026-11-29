# Current architecture

The original Three.js renderer is preserved. The simulation is now a shared factory module and the browser sends authenticated intents to a Node server.

```text
Browser: Three.js world + phone + onboarding/market/map
    | intents, movement, snapshots
Node: isolated islands + fixed-step simulation
    | atomic optimistic-revision saves
Supabase/Postgres: snapshots + profiles/history + settlement outbox
    | ordered sponsored settlement worker
Ethereum Sepolia: ERC-1155 items + soulbound business licences
```

`shared/core.js` owns economic state, NPCs, logistics, farming, player gathering and production. Instances have independent seeded randomness. `shared/world.json` stores collisions, roads, homes, schedules and resources. The preserved renderer builds geometry with a fixed seed; its collision manifest was compared to the server's and matches.

`shared/merchant-rules.js` owns stock/demand quotes, explanations, financial states and price/shortage history. Core transfers validate quantities, cash and capacity. `server/world.cjs` exposes only whitelisted intents; client balances and positions are never accepted. Movement is normalized and collision-checked on the server; the browser interpolates toward snapshots.

`server/simulation.cjs` uses a fixed 0.1-second economic step for real time, offline catch-up and 49× previews. Loaded islands run without browser tabs. Evicted/restarted islands catch up from persisted wall timestamps. This is elapsed-time simulation, not a claim that a sleeping serverless process runs continuously.

Supabase writes use server credentials or server-only Postgres.js. `commit_game` checks the expected revision and atomically saves state/outbox. A trigger stores normalized profiles, trades, prices and events. RLS allows only own-player reads; browser writes and privileged RPC execution are denied. Local development uses SQLite and never generates chain receipts.

Command IDs persist in the database's `game_commands` table, with a 100-command in-memory shortcut. Requests serialize per island. Revision guards prevent silent concurrent overwrites. A failed save evicts uncertain in-memory state. Horizontal scaling still needs distributed island leases.

The Node/ethers relayer queues item deltas, not movement or individual NPC decisions. `contracts/SolomonIslandEconomy.sol` is an OpenZeppelin ERC-1155 contract: relayer-only `settleWorld` checks world/wallet association, strictly increasing world revisions and item balances while applying atomic mint/burn deltas. Item IDs are `0..7`; each world can issue one soulbound trading-post licence. Confirmed Sepolia Etherscan links require successful receipts and the configured confirmation count. External item-transfer indexing remains open; see AUTH_AND_CHAIN.md.

Managed player and merchant EVM addresses are derived from stable user/actor identities with `EVM_WALLET_MASTER_KEY`. Derived private keys are not exposed to browsers, merchants do not need funded Ethereum accounts, and the relayer submits and pays for settlement. Hardhat builds, tests, deploys and verifies the Solidity source; no real Sepolia deployment or source verification has occurred yet. Sepolia is a new ledger: historical NEAR assets and receipts are not bridged.

Limitations: separate islands, discrete navigation, headless verification, single-instance outbox worker (a failed head job delays later jobs). Offline restoration restarts pedestrian planning while preserving carried goods, vehicle cargo and production jobs. Browser and live Sepolia verification remain necessary after deployment.

## Sepolia migration status

GuestAuth creates isolated real Supabase demo sessions using a separate admin client; server verification and own-user RLS still apply. MetaMask authentication also remains: a one-time server nonce is signed with `personal_sign`, then the server recovers and checks the Ethereum address. Neither flow requires the player to sign settlement transactions. Persistence supports HTTPS RPC (recommended on Render) as well as direct Postgres.js. Economic operating costs, arrears and closure/recovery live with readable merchant pricing.

After configuration and deployment, the inspector queries finalized ERC-1155 `balanceOfBatch` state for a managed player or merchant address. Each merchant has its own managed EVM identity and contract-held inventory, not a separately funded Ethereum account. Idempotent replay checkpoints cannot overwrite original receipts. The live verifier can target the running service with `VERIFY_BASE_URL` to avoid starting a second worker. Settlement and deployment commands accept only Sepolia (chain ID `11155111`). The contract address, relayer funding and live receipts remain operator deployment prerequisites, not existing facts. See AUTH_AND_CHAIN.md for custody and external-transfer limitations.

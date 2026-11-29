# Migrate Solomon's Island Market to Sepolia

## Context

The game currently settles its authoritative economy through a Rust/NEAR NEP-245 contract. Sepolia is an Ethereum testnet, so the existing contract cannot be deployed there directly. The user chose a **full migration**: the existing website and gameplay will remain, but blockchain settlement, ownership reads, deployment tooling, and public chain information will use Ethereum Sepolia (chain ID `11155111`). The website will continue to run on its current host; Sepolia hosts only the smart contract.

The existing server-authoritative simulation, Supabase saves, `commit_game`, durable `chain_outbox`, revision checks, and MetaMask sign-in will be preserved. Sepolia will be a new ledger; old NEAR assets and receipts are not bridged.

## Implementation

### 1. Add the Solidity economy contract

- Add `contracts/SolomonIslandEconomy.sol` using OpenZeppelin ERC-1155, supply tracking, and role-based access control. Use a non-upgradeable contract with separate admin and settlement relayer roles.
- Implement the equivalent of the existing `settle_world` as `settleWorld(worldId, revision, changes, licenceOwner)`:
  - Only the settlement relayer can call it.
  - Accept at most 100 changes and world IDs of 1–64 bytes.
  - Use item IDs `0..7` for cash, timber, furniture, ore, gold, maize, cassava, and milk, preserving the existing integer units.
  - Apply signed mint/burn deltas atomically, enforce sufficient balances, bind each managed wallet to one world, and require strictly increasing world revisions.
  - Return no applied event for a replay; emit a `WorldSettled` event containing the world hash and revision when applied.
  - Issue one unique, non-transferable trading-post licence token per world, derived from a domain-separated hash of `trading-post:<worldId>`.
- Expose standard ERC-1155 balance/supply reads plus `worldRevision`, `walletWorld`, `businessOwner`, and licence token ID views needed by the game.
- Add `hardhat.config.cjs` and focused contract tests under `test/`. Use Hardhat for compilation, local EVM tests, deployment, and Etherscan source verification.

### 2. Replace the NEAR server adapter with an EVM adapter

- Replace `server/near.cjs` with `server/evm.cjs`, retaining the existing `Chain.wallet`, `balances`, `payload`, `settle`, `view`, and `publicConfig` boundaries so `save()` in `server/index.cjs` remains structurally unchanged.
- Derive stable managed EVM addresses for players and merchants using the existing HMAC identity approach, with a new domain and `EVM_WALLET_MASTER_KEY`. Never expose derived private keys. The relayer submits and pays for all economy transactions; players do not need Sepolia ETH.
- Convert item names to ERC-1155 token IDs and managed identities to checksummed EVM addresses. Keep symbolic item names in `/api/ownership` responses to avoid changing inventory presentation.
- Implement settlement with the installed `ethers` library: pre-check the world revision, estimate gas, submit through the relayer, require a successful receipt, and verify `WorldSettled`. Return the applied transaction hash or `null` for an idempotent replay, matching current behavior.
- Rewrite `server/rpc-router.cjs` for Ethereum JSON-RPC, validating `eth_chainId` as `0xaa36a7`, retaining bounded timeouts, sanitized errors, fallback RPC support, and identical-request retries.
- Update `server/settlement.cjs` only for EVM nonce handling and confirmation waits. Keep ordered head-of-line processing and never mark a failed settlement confirmed. Contract revisions prevent duplicate minting if a timeout causes a retry.

### 3. Update application configuration and ownership UI

- In `server/index.cjs`, select the EVM chain with `EVM_SETTLEMENT_ENABLED`, recognize `sepolia` in saved-network checks, validate saved EVM wallet addresses, and serve `contractAddress`, `chainId: 11155111`, relayer address, and Sepolia explorer URLs from `/api/config`.
- Replace the NEAR `mt_batch_balance_of` ownership query with finalized ERC-1155 `balanceOfBatch` reads. Keep MetaMask nonce + `personal_sign` authentication unchanged.
- Update `game/client.entry.js` and `game/aftermarket.html` for “Confirmed on Sepolia” and `https://sepolia.etherscan.io/tx/<hash>` links, then regenerate `game/client.bundle.js` with the existing build script.
- Update `.env.example` and `render.yaml` with `EVM_NETWORK=sepolia`, RPC/fallback URLs, contract address, relayer key, wallet master key, and confirmation settings. Deployment keys and RPC credentials remain server/local-only secrets.

### 4. Replace deployment and maintenance tooling

- Rework the existing contract build/deploy/verify/preflight/item-inspection/live-verification scripts for Hardhat and Sepolia rather than maintaining parallel NEAR commands.
- Update `package.json` scripts and dependencies: add Hardhat, its test/tooling support, and OpenZeppelin contracts; remove NEAR runtime dependencies only after all imports and scripts are migrated.
- Update relevant README and operations/chain documentation. Retire obsolete NEAR runtime adapters and Fast-Auth files after parity is verified; do not alter game simulation rules.

### 5. Preserve current game progress during cutover

- Add a one-time `scripts/migrate-sepolia.cjs` maintenance command. Before cutover, stop the live worker, back up Supabase configuration/state, and drain or archive pending NEAR outbox jobs so they cannot be submitted to Sepolia.
- Deploy and source-verify the new contract first. Configure its relayer role and confirm the relayer has Sepolia ETH.
- For each existing Supabase save, reconstruct the economy with the existing `world(saved.snapshot)` logic, generate a full-state EVM payload with no NEAR prior balances, and enqueue it through the existing persistence path. This preserves current gameplay balances and licences while assigning new EVM managed addresses.
- Run the settlement drain, then audit every migrated world’s revision and balances against Supabase before reopening gameplay. Existing NEAR receipts remain available on NEAR; they are not represented as Sepolia transactions.

## Deployment prerequisites

A real deployment requires a Sepolia RPC endpoint and a deployer/relayer account funded with Sepolia ETH. These will be read from the local `.env`; private keys must not be pasted into chat, committed, or placed in browser configuration. An Etherscan API key is needed only for source verification. If credentials or funds are absent, implementation and local EVM verification can still be completed, and deployment will pause at the preflight step.

## Verification

1. Run Hardhat tests for relayer authorization, mint/burn and supply conservation, insufficient balances, 100-change limit, wallet/world binding, revision replay, licence uniqueness, and ERC-1155 reads.
2. Run the existing lint, build, simulation, API, and persistence suites; add adapter tests for stable addresses, payload conversion, wrong-chain rejection, successful receipts, replay/no-op receipts, RPC failures, and stale nonce retries.
3. Start the game locally in development mode and confirm gathering, crafting, trading, reset, and MetaMask sign-in still work.
4. Run the Sepolia preflight: chain ID, bytecode, verified source, admin/relayer roles, relayer balance, and public configuration.
5. Execute a real Sepolia checkpoint and replay it; confirm one `WorldSettled` application, correct balances/supplies/revision, and a working Sepolia Etherscan receipt link.
6. Perform the guest gather/craft/sell flow and ownership read against the deployed game, migrate/audit existing saves, restart the single worker, and confirm no outbox job is double-applied.

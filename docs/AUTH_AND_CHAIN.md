# Authentication and asset ownership

## Current implementation and deployment status

Supabase email magic-link / optional Google remains an application identity flow.
The backend verifies bearer tokens with `auth.getUser`. Each Supabase user ID and
actor maps deterministically to a managed EVM address derived with the server-held
`EVM_WALLET_MASTER_KEY`. With an unchanged key, the same authenticated account
returns to the same island and ledger identity. Guest entry creates an isolated
real Supabase Auth session without sending email. Earlier guest signup and live
API balance checks used the historical NEAR release; they are not Sepolia proof.
Google was disabled when checked. Actual inbox delivery and Google callbacks are
not yet verified; configuring a provider is not the same as verifying its login.

MetaMask sign-in also remains. The server issues a short-lived, one-time nonce;
MetaMask signs the exact challenge with `personal_sign`, and the server recovers
and checks the Ethereum address before creating a wallet-scoped session. This
authenticates the `wallet:<address>` island. It does not ask the player to sign a
settlement transaction or pay gas, and it does not replace managed EVM custody.

The current contract is the OpenZeppelin ERC-1155
`contracts/SolomonIslandEconomy.sol`; Hardhat provides build, deployment and
Etherscan source-verification tooling. **No real Sepolia deployment has occurred and
no local `.env` exists.** There is therefore no contract address, deployment
transaction, verified source, funded relayer or live Sepolia mint to claim.
`TESTNET_EVIDENCE.json` and `LIVE_GAME_EVIDENCE.json` contain historical NEAR
evidence only; those assets and receipts were not bridged.

## Managed EVM identities, not MPC

The server derives managed EVM addresses from user/actor identities and a backed-up
32-byte `EVM_WALLET_MASTER_KEY`. Derived private keys are not exposed to players
or browsers. Email and guest play ask for no seed phrase or gas prompt; optional
MetaMask `personal_sign` is authentication, not a settlement signature. This is
custodial server-managed ownership, **not NEAR Auth/MPC** or user key export.

Each merchant has its own managed EVM address and ERC-1155 inventory in the
contract, not a separately funded Ethereum account. Only the operator relayer
submits economy transactions and needs Sepolia ETH. No funded relayer is asserted
before deployment.

After configuration, `npm run sepolia:items -- <address> [world-id]` uses confirmed
ERC-1155 `balanceOfBatch` reads without a signing key. Successful receipts are
available on Sepolia Etherscan; their ERC-1155 transfer events, `WorldSettled`
events and final contract reads are the ownership evidence.

## Settlement and its limits

The client sends whitelisted intents, never balances or inventories. Supabase
`commit_game` atomically writes validated state, a durable command ID and the
durable `chain_outbox`. The Node/ethers relayer applies net item/game-credit deltas
on Sepolia; an ordered worker waits for `EVM_CONFIRMATIONS` within
`EVM_CONFIRMATION_TIMEOUT_MS` and records successful transaction hashes. Pending
gameplay is not a confirmed chain balance. The inspector reads the latest confirmed RPC state
rather than echoing a local number.

Only the contract's `SETTLER_ROLE` can call `settleWorld`. The contract binds
managed wallets to islands, checks item IDs `0..7`, and requires strictly increasing
world revisions. A replay applies no changes and emits no new `WorldSettled` event;
it cannot replace the original mint receipt. If a checkpoint is confirmed without
its original receipt after recovery, the UI says so and offers a final balance
query instead of inventing a receipt.

This is a permissioned game: the relayer can settle mint/burn inventory and credits.
The `cash` ERC-1155 token mirrors non-redeemable integer game cents; it is not ETH,
a stablecoin or a redeemable cash claim. The operator must fund relayer gas with
Sepolia ETH. Daily operating expenses burn game credits, not real money.

Standard ERC-1155 item transfer methods exist, but external transfers are not
indexed into the simulation, so this game does not offer managed-key export or a
public external marketplace. Each trading-post licence is bound to its island and
is soulbound: ordinary licence transfers revert. Custody, indexing and export would
require further work before a public transferable-asset release. Settlement and
deployment tooling rejects networks other than Sepolia (chain ID `11155111`).

## Historical NEAR boundary

The previous NEP-245 deployment and its receipts remain historical NEAR evidence,
not current-release chain activity. Sepolia is a new ERC-1155 ledger with new
managed EVM addresses. Existing gameplay state may be reconstructed into full-state
Sepolia checkpoints during the controlled migration, but NEAR tokens, transaction
hashes and receipts are not bridged or represented as Sepolia transactions. No
NEAR Intents swap or NEAR Auth/MPC login is claimed; the only deployed-chain
evidence described here is historical NEAR evidence, not a Sepolia deployment.

Operational configuration and key handling: [OPERATIONS.md](OPERATIONS.md).

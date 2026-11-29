# -*- coding: utf-8 -*-
"""Part 4: smart contract, development process."""

BLOCKS = [
    ("h1", "8 Smart Contract Design"),
    ("h2", "8.1 State model"),
    ("p", "The contract is a permissioned multi-token economy. It stores five collections: token supplies, balances "
          "keyed by account and token, the last applied revision per world, the world that owns each wallet, and the "
          "business licence per world. It also tracks storage deposits per account so that the sponsorship accounting "
          "can be reported. Each collection uses a distinct storage prefix, which avoids key collisions and makes the "
          "layout inspectable with ordinary NEAR tooling."),
    ("p", "The eight economy token classes are fixed in the contract as a compile-time array. This is a deliberate "
          "constraint: the contract is not a general-purpose token factory, and an unknown token identifier is "
          "rejected rather than created. The licence token is the one dynamic class, named `trading-post:` followed by "
          "the world identifier, and it can be minted at most once per world. A balance entry only exists for a "
          "registered account, and registration happens either through an explicit storage deposit or implicitly when "
          "the controller first settles a change for that account."),
    ("h2", "8.2 The settlement entry point"),
    ("p", "`settle_world` is the only function that can change game balances. It is payable because the controller "
          "attaches a storage deposit, and it begins by asserting that the predecessor is the controller. It then "
          "validates the world identifier, rejects more than one hundred changes, and compares the supplied revision "
          "with the stored revision for that world. If the supplied revision is not greater, the call returns false "
          "without changing state or consuming the attached deposit beyond the cost of the call. This single check is "
          "what makes at-least-once delivery safe."),
    ("p", "For each change the contract verifies the token identifier, ensures that the account is either new or "
          "already bound to the same world, and parses the delta as a signed integer. Positive deltas mint, negative "
          "deltas burn, and both paths use checked arithmetic and panic on overflow or insufficient balance. Each "
          "mutation emits an `mt_mint` or `mt_burn` event with the owner, token, amount and a memo identifying the "
          "source as a validated game checkpoint. After the changes, an optional licence owner is validated against "
          "the world binding and either checked against an existing licence or minted once. Finally the revision is "
          "recorded and a checkpoint event is logged."),
    ("p", "The ordering inside the function matters. World binding happens before the first balance mutation for an "
          "account, so a wallet cannot be used in two worlds even within the same batch. The revision is written "
          "last, which means that a panic in the middle of a batch rolls back the entire call, including the "
          "revision. The alternative, writing the revision first, would allow a partially applied checkpoint to be "
          "marked as complete. Because NEAR contract calls are atomic, the rollback is guaranteed."),
    ("code", "pub fn settle_world(&mut self, world_id: String, revision: u64,\n"
             "                    changes: Vec<Change>, licence_owner: Option<AccountId>) -> bool {\n"
             "    assert_eq!(env::predecessor_account_id(), self.controller, \"Controller only\");\n"
             "    assert!(!world_id.is_empty() && world_id.len() <= 64, \"Invalid world\");\n"
             "    assert!(changes.len() <= 100, \"Checkpoint too large\");\n"
             "    if revision <= self.revisions.get(&world_id).unwrap_or(0) { return false; }\n"
             "    for change in changes {\n"
             "        assert!(ITEMS.contains(&change.token_id.as_str()), \"Unknown item\");\n"
             "        if let Some(assigned) = self.wallet_world.get(&change.account_id) {\n"
             "            assert_eq!(assigned, world_id, \"Wallet belongs to another world\");\n"
             "        } else { self.wallet_world.insert(&change.account_id, &world_id); }\n"
             "        let delta: i128 = change.delta.parse().expect(\"Invalid delta\");\n"
             "        /* checked mint or burn, emitting an event per change */\n"
             "    }\n"
             "    self.revisions.insert(&world_id, &revision);\n"
             "    true\n"
             "}", "Listing 1 Abridged settlement entry point (error handling and event bodies elided)"),
    ("h2", "8.3 Idempotency and ordering"),
    ("p", "The contract's correctness argument rests on three facts. First, a checkpoint is identified by a pair of "
          "world and revision, and a revision is only accepted if it is strictly greater than the stored one. Second, "
          "the server assigns revisions monotonically from the database, one per committed save. Third, the worker "
          "delivers jobs in revision order. Together these facts make the settlement sequence a monotone stream per "
          "world, which means a duplicate delivery has no effect and an out-of-order delivery is rejected rather than "
          "silently reordered."),
    ("p", "The argument has one gap that the implementation addresses outside the contract: a revision could be "
          "skipped if the worker permanently failed a job. The contract would then accept a later revision and the "
          "skipped ownership change would never be applied. The server prevents silent skipping by marking a failed "
          "job and halting the queue for that world, so a human can intervene. This is a deliberate availability "
          "trade-off: the system prefers a visible stall to an invisible divergence between the snapshot and the "
          "chain."),
    ("h2", "8.4 NEP-245 surface"),
    ("p", "The contract implements the metadata, balance, supply, transfer and transfer-call methods required by "
          "NEP-245, with registrations and storage deposits. Transfers reject the approval extension explicitly "
          "rather than exposing an unimplemented path, and transfer calls require at least eighty teragas for the "
          "receiver callback. The game itself does not need transfers, but exposing them makes the assets legible to "
          "wallets and explorers and allows a player to move an item to another account outside the game. Such an "
          "external move is not re-indexed into the simulation, which is a documented limitation of the current "
          "single-player scope."),
    ("t", "Table 10 Contract interface",
     ["Method", "Kind", "Purpose", "Access"],
     [["new(controller)", "init", "Store the controller account", "Deployment only"],
      ["settle_world(world, revision, changes, licence)", "payable mutate", "Apply net deltas and optional licence", "Controller only"],
      ["world_revision(world)", "view", "Last applied revision", "Public"],
      ["business_owner(world)", "view", "Licence holder for a world", "Public"],
      ["mt_balance_of / mt_batch_balance_of", "view", "Account balances", "Public"],
      ["mt_supply / mt_batch_supply", "view", "Circulating supply per class", "Public"],
      ["mt_token / mt_metadata_*", "view", "Class and token metadata", "Public"],
      ["mt_transfer / mt_batch_transfer", "payable mutate", "Owner-initiated transfer, no approvals", "Registered holders"],
      ["mt_transfer_call / mt_batch_transfer_call", "payable mutate", "Transfer with receiver callback (80 Tgas minimum)", "Registered holders"],
      ["mt_resolve_transfer", "callback", "Reverse unaccepted transfer amounts", "Self"],
      ["storage_deposit / storage_balance_of", "payable / view", "Registration and reported balance", "Public"]],
     [2.15, 0.85, 2.1, 1.0]),
    ("h2", "8.5 Storage and gas economics"),
    ("p", "Settlement is payable, and the controller attaches a storage deposit on every call. The contract measures "
          "storage usage before and after the mutation and asserts that the attached amount covers the difference; it "
          "then records the resulting cost against the controller's storage balance. This makes the sponsorship "
          "visible rather than implicit: an operator can query how much storage the game economy occupies. Because a "
          "checkpoint is netted, routine play usually adds few new keys after the first settlement, so the marginal "
          "cost is dominated by the call itself rather than by storage growth."),
    ("p", "The settlement call is issued with one hundred and fifty teragas, which is well above the requirement for "
          "a batch of at most one hundred balance updates and leaves headroom for event emission. The worker waits "
          "for finality rather than optimistic execution, because a receipt that could still be reverted must not be "
          "presented as confirmed ownership. The resulting latency is acceptable precisely because settlement is "
          "asynchronous and gameplay does not wait."),
    ("h2", "8.6 Threat model"),
    ("p", "Table 11 enumerates the threats considered and the mitigation actually implemented. Two deserve comment. "
          "A compromised browser can forge an intent, but it cannot forge a balance because the server revalidates "
          "funds, inventory, distance and capacity. A compromised server can forge balances, because it holds the "
          "controller key; this is the accepted custodial boundary, and it is why the contract exposes revision and "
          "licence views that let an external observer detect inconsistencies after the fact rather than trusting the "
          "operator's word."),
    ("t", "Table 11 Threat model and mitigations",
     ["Threat", "Vector", "Mitigation", "Residual risk"],
     [["Forged purchase", "Modified client intent", "Server validates cash, stock, capacity and distance", "Low"],
      ["Teleport to resource", "Spoofed coordinates", "Claim accepted only within 80 units of the server position", "Low"],
      ["Duplicate sale", "Network retry", "Command identifier primary key; duplicate raises", "Low"],
      ["Stale overwrite", "Two concurrent requests", "Per-island serial queue plus revision guard", "Low"],
      ["Replayed settlement", "Worker retry", "Revision must strictly increase; duplicate returns false", "Low"],
      ["Cross-world wallet use", "Crafted settle call", "Wallet-to-world binding asserted on every change", "Low"],
      ["Fake receipt", "UI or API client", "Receipt hash only stored from a confirmed transaction", "Medium if operator lies"],
      ["Operator misappropriation", "Controller key", "Disclosed custody, public views, testnet only", "High, accepted"],
      ["Signature replay", "Captured wallet signature", "Single-use nonce with five-minute expiry", "Low"],
      ["Resource exhaustion", "Rapid requests", "Per-session request budget and 20-island cap", "Medium"]],
     [1.15, 1.25, 2.7, 1.05]),
    ("h2", "8.7 Contract limitations"),
    ("p", "Three limitations are structural rather than incidental. The first is the permissioned controller: a "
          "genuinely decentralised game would require per-player authority or a threshold signature scheme. The "
          "second is that off-chain transfers are not reconciled, so an item sent to an external wallet remains in "
          "the simulation until the next checkpoint overwrites the balance. The third is the absence of approvals, "
          "which simplifies the security surface but prevents marketplace-style delegated trading. Each limitation "
          "follows from the project's scope: a single-player economy with verifiable provenance, not a decentralised "
          "exchange."),

    ("h1", "9 Development Process"),
    ("h2", "9.1 Method"),
    ("p", "Development proceeded in vertical slices rather than horizontal layers. Each slice delivered a playable "
          "path from input to persisted state: first walking and gathering, then selling and crafting, then the "
          "business purchase, then jobs and credit, then retention, then settlement, then wallet login. This order "
          "meant that every economic rule was exercised through a real interface before it was tested in isolation, "
          "and it kept the project shippable at every intermediate point. The repository contains an architecture "
          "note, an authentication and chain note, a game-loop note, a deployment checklist and a performance "
          "baseline, each written when the corresponding slice was completed."),
    ("p", "The slicing was driven by a rule that a feature was not done until it had three artefacts: a server-side "
          "rule with validation, a client surface that exposed the rule, and a test that failed if the rule was "
          "removed. That rule is the reason the repository contains more integration tests than unit tests. It also "
          "created a useful discipline during refactoring: if a change broke no test, either the change was "
          "cosmetic or the test suite had a gap worth filling."),
    ("p", "AI-assisted code generation was used as a development aid for scaffolding, documentation and repetitive "
          "UI markup. All generated code was reviewed, and the economic rules, validation logic, schema and contract "
          "were specified and verified by the author. The paper reports measured behaviour from the repository's test "
          "and telemetry evidence rather than from model output."),
    ("h2", "9.2 Milestones"),
    ("t", "Table 12 Development milestones",
     ["Milestone", "Deliverable", "Exit criterion"],
     [["M1 Foundations", "World manifest, renderer, deterministic core, movement", "Player walks the island at 60 fps"],
      ["M2 First economy", "Gathering, crafting, merchant buy and sell, prices", "Timber to furniture loop conserves cash"],
      ["M3 Persistence", "Snapshots, revision guard, autosave, offline catch-up", "Reload restores the exact island"],
      ["M4 Business", "Trading post purchase, stock, price control, capital moves", "Player-owned shop sells while away"],
      ["M5 Liquidity", "Daily costs, arrears, closure, investment, lender", "A closed merchant reopens only after debt clears"],
      ["M6 Employment", "Job board, escrow, delivery, expiry, reputation", "Jobs pay once and expire correctly"],
      ["M7 Retention", "Repeat customers, town projects, calendar, reports", "Festival price factors apply on schedule"],
      ["M8 Settlement", "Chain adapter, outbox worker, NEP-245 contract", "Revision replay returns false; receipt stored"],
      ["M9 Identity", "Email, guest and wallet sessions, derived wallets", "Same account returns to the same wallets"],
      ["M10 Hardening", "Performance work, accessibility, reset flows, docs", "322 tests pass; browser checks clean"]],
     [1.25, 3.35, 1.85]),
    ("h2", "9.3 Testing strategy"),
    ("p", "The test suite is layered by the kind of failure it is designed to catch. Unit tests exercise pure rules: "
          "pricing, closure, loan fees, conservation, codec round trips. Integration tests drive the HTTP server with "
          "a request helper, covering authentication, action validation, persistence and settlement behaviour. "
          "Database tests run the real SQL against an in-process Postgres-compatible engine, which allows the "
          "revision guard, command deduplication, triggers and row-level security to be tested without a hosted "
          "instance. End-to-end suites exercise the complete action surface through the server, including the "
          "settlement worker with a simulated contract adapter."),
    ("p", "The current suite contains 322 automated checks across nine end-to-end groups and several unit and "
          "database groups. The contract has its own Rust test module covering settlement, replay rejection, cross-"
          "world wallet rejection, overflow protection, licence issuance and transfer callbacks. Browser verification "
          "is performed separately with an automated agent that logs in, walks, interacts, opens the phone and checks "
          "the console for errors; the screenshots in this section were captured that way."),
    ("t", "Table 13 Test layers and representative coverage",
     ["Layer", "Runner", "Representative cases", "Count"],
     [["Economic rules", "node:test", "Quotes, demand decay, daily costs, arrears, reopening, loan fees, conservation", "—"],
      ["State codec", "node:test", "Round trip, missing fields, version tolerance, carry-over remainders", "—"],
      ["HTTP integration", "node:test", "Auth, whitelist, funds, capacity, distance, duplicate commands", "—"],
      ["Database", "node:test + PGlite", "Revision guard, command dedup, triggers, RLS, settlement snapshots", "—"],
      ["End-to-end", "node:test", "Nine suites covering entry, trade, business, jobs, credit, retention, settlement, wallet, reset", "—"],
      ["Contract", "cargo test", "Settlement, replay, binding, overflow, licence, transfers", "—"],
      ["Browser", "automation", "Login, movement, harvest, shop dialogue, phone apps, console cleanliness", "—"],
      ["Total automated checks", "npm test", "All of the above", "322"]],
     [1.45, 1.35, 3.1, 0.55]),
    ("h2", "9.4 Debugging case studies"),
    ("p", "Four defects are documented here because each illustrates a different class of integration failure. The "
          "first is the harvest rejection. Players standing beside a tree saw the harvest prompt but received "
          "\"walk closer to an available resource\". The cause was a split between the client's predicted position and "
          "the server's authoritative position, which advanced only on the simulation tick and the sync interval. The "
          "fix sends the predicted coordinates with distance-sensitive actions, but the server accepts them only "
          "within eighty units of its own last position and never writes them into the authoritative player. That "
          "preserves both responsiveness and the anti-teleport property."),
    ("p", "The second is the swallowed key. After entering the island, F and G did nothing while the mouse still "
          "worked. Focus remained on the welcome form's submit button, and the form's key handler stopped "
          "propagation for every key. The fix restricted key capture to text inputs and cleared focus when the island "
          "opened. The lesson is that input handling must be scoped by element type, not by container."),
    ("p", "The third is the clock direction. A playtest request to reverse the displayed day produced a naive "
          "negation of the sun's horizontal position, which made the sky move clockwise while the numeric clock still "
          "counted up. The corrected change inverted the clock increment itself and left the lighting model reading "
          "the same clock value, so all consumers remained consistent. This is a small example of the value of a "
          "single source of truth for derived state."),
    ("p", "The fourth is wallet detection. The MetaMask button failed for a user whose extension injected the "
          "provider later than the page's load event. The handler now checks both common injection points, waits up "
          "to three seconds for late injection, and surfaces a specific remedy for each failure mode instead of a "
          "generic error. The general lesson is that browser-extension integration must treat provider availability "
          "as an asynchronous condition rather than a boolean fact."),
    ("h2", "9.5 Deployment and operations"),
    ("p", "The application deploys as a single Node service. Configuration is environment-only: Supabase URL, "
          "publishable key, service key, the chain switch, the contract account, the controller account, the "
          "derivation master key and the optional inference key. Missing required values fail at startup with a named "
          "error rather than at the first request. A deployment manifest describes the build and start commands, a "
          "health endpoint reports liveness and configured services, and the chain deployment command refuses any "
          "network other than testnet."),
    ("p", "Operations are documented as runbooks: how to verify the contract, how to inspect the outbox, how to "
          "reconcile a failed settlement, how to rotate the derivation key for a new season, and how to wipe a test "
          "island. The outbox and receipt columns make the settlement state observable from SQL, which is often faster "
          "than adding logs. The health endpoint reports whether settlement is configured without exposing keys, so "
          "an external monitor can distinguish a gameplay outage from a chain outage."),
]

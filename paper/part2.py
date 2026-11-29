# -*- coding: utf-8 -*-
"""Part 2: requirements, architecture, technology stack."""

BLOCKS = [
    ("h1", "3 Requirements and Design Goals"),
    ("h2", "3.1 Deriving requirements from the design thesis"),
    ("p", "The central thesis, that the economy is the gameplay, constrains the requirements more than a generic "
          "game specification would. If prices are the content, then the player must be able to observe them "
          "frequently and understand them. If cash is finite for every merchant, then every sale must debit a real "
          "counterparty rather than mint currency from nothing. If a business can close, then closure must be "
          "reversible through an action the player can afford, and the conditions must be visible before the player "
          "commits. These are functional consequences of a design position, not features collected from a "
          "competitor analysis."),
    ("p", "A second source of requirements is the ownership model. Because the system claims that items are real "
          "tokens, it must never present a balance that the contract cannot eventually support. That rules out "
          "optimistic local mutation of inventory, and it requires an explicit pending state in the interface. It also "
          "requires that a retry cannot double-apply a delta, because a duplicated checkpoint would create items that "
          "no player action produced."),
    ("p", "A third source is the intended audience. The game is a browser game that a course examiner, a friend or a "
          "hackathon judge may open without preparation. Therefore entry must be one click, the first objective must "
          "be visible without reading documentation, and the controls must work on a keyboard and on a touch viewport. "
          "These usability requirements are as important as the chain requirements, because a technically verifiable "
          "system that nobody can start fails its purpose."),
    ("t", "Table 2 Functional requirements",
     ["ID", "Requirement", "Acceptance condition"],
     [["FR-1", "Frictionless entry", "A guest session reaches the island in one click, with no email, password or wallet"],
      ["FR-2", "Guided first loop", "The objective panel names the next action; gathering, crafting and selling are reachable without documentation"],
      ["FR-3", "Server-authoritative economy", "Client intents cannot set balances, prices or positions directly"],
      ["FR-4", "Finite merchant liquidity", "Every purchase debits merchant cash; a merchant with insufficient cash refuses the trade"],
      ["FR-5", "Dynamic quotes", "Prices respond to stock and demand and expose a human-readable reason"],
      ["FR-6", "Insolvency and recovery", "Unpaid daily costs create arrears; a closed merchant reopens only after investment clears them"],
      ["FR-7", "Offline evolution", "Elapsed wall-clock time advances the same simulation when an island is reloaded"],
      ["FR-8", "Accelerated preview", "One island week can be simulated in about one minute with identical rules"],
      ["FR-9", "On-chain ownership", "Net item changes settle as NEP-245 balances with a verifiable receipt"],
      ["FR-10", "Idempotent settlement", "A replayed revision returns false and cannot replace an original receipt"],
      ["FR-11", "Progression", "Jobs, repeat customers, town projects and a purchasable business licence provide medium-term goals"],
      ["FR-12", "Reset", "A player can wipe the island and start from a clean state"]],
     [0.55, 1.6, 3.9]),
    ("p", "Table 3 states the non-functional requirements. The performance targets were chosen from the measured "
          "behaviour of the hosted deployment rather than from aspiration: the renderer sustains 60 frames per second "
          "on integrated graphics, and the median sync round trip on the hosted service is in the 350 to 450 "
          "millisecond range, which is acceptable for an economy game but not for a shooter. The architecture is "
          "designed around that latency rather than pretending it does not exist."),
    ("t", "Table 3 Non-functional requirements",
     ["ID", "Quality attribute", "Target"],
     [["NFR-1", "Frame rate", "60 fps on desktop with integrated graphics; p95 frame interval below 17 ms"],
      ["NFR-2", "Interaction latency", "Local movement feedback within one frame; authoritative action result typically under one second"],
      ["NFR-3", "Durability", "No acknowledged action may be lost after a process restart"],
      ["NFR-4", "Consistency", "No duplicate economic effect under client retry or worker retry"],
      ["NFR-5", "Security", "Players may read only their own rows; the browser never holds a signing key"],
      ["NFR-6", "Operability", "Single process deployable to a managed host with environment-only configuration"],
      ["NFR-7", "Observability", "Health, settlement history and diagnostics are queryable without a debugger"],
      ["NFR-8", "Portability", "Runs locally with SQLite and in production with Supabase without code changes"]],
     [0.55, 1.4, 4.1]),
    ("h2", "3.2 Design principles"),
    ("p", "Four principles guided implementation decisions when requirements conflicted. The first is "
          "\\'authority before convenience\\': if a shortcut would let the client assert state, it is rejected even "
          "when it would remove a round trip. The second is \\'one rule set, three clocks\\': live play, offline "
          "catch-up and accelerated preview all call the same `advance` function with different time budgets. The "
          "third is \\'settlement is a queue, not a call\\': no gameplay path waits for a chain confirmation. The "
          "fourth is \\'explain the number\\': every price, closure and refusal carries a reason string that the "
          "interface can display."),
    ("p", "The principles have visible costs. \\'Authority before convenience\\' means that gathering requires a "
          "server round trip before timber appears, which is perceptible on a slow connection. \\'One rule set\\' means "
          "that the preview cannot use a simplified model, so it must simulate the full economy at 49 times real time. "
          "\\'Settlement is a queue\\' means that ownership can lag gameplay by seconds or minutes, and the interface "
          "must communicate that honestly. \\'Explain the number\\' means that the pricing module must generate text as "
          "well as values, which adds strings to a hot path. These costs were accepted because each one protects a "
          "property that the project claims."),
    ("h2", "3.3 Constraints and assumptions"),
    ("p", "The implementation assumes a single backend instance. Islands are held in an in-memory map and serialised "
          "per player; horizontal scaling would require distributed leases that are explicitly out of scope. The "
          "contract and controller are named testnet accounts, and the deployment tooling rejects any network other "
          "than testnet. Wallet keys are derived from a server-held master key, which makes the operator a custodian. "
          "The settlement worker is a single ordered queue, so a failed head job delays later jobs; this is a "
          "deliberate simplicity trade-off rather than an oversight."),
    ("p", "On the client, the game targets evergreen desktop and mobile browsers with WebGL. It does not claim "
          "physical-device frame rates: the performance evidence was gathered in desktop Chrome and in mobile-sized "
          "viewports, which is sufficient to validate layout and interaction but not to certify thermal behaviour on a "
          "phone. The optional merchant dialogue integration depends on an external inference provider and is disabled "
          "by default in local configuration; when disabled, the deterministic rule-based merchants remain fully "
          "functional."),

    ("h1", "4 System Architecture"),
    ("h2", "4.1 Layered structure"),
    ("p", "The system is organised into four tiers with explicit responsibilities and explicit failure modes. The "
          "presentation tier renders the island and collects input. The application tier owns the simulation and "
          "validates every intent. The persistence tier stores snapshots and the settlement queue. The settlement "
          "tier applies net deltas to the contract. A tier may fail without collapsing the others: if settlement "
          "stops, gameplay continues and ownership is marked pending; if persistence fails, the server evicts the "
          "in-memory island rather than serving an unverifiable state."),
    ("f", "architecture.png", "Figure 1 Four-tier architecture. Solid arrows show the request path; the dashed arrow shows confirmed receipts being written back to the outbox record.", 6.1),
    ("p", "The separation is not merely conceptual. The browser bundle contains no signing key and no service "
          "credential; it receives a public chain configuration and a bearer token. The server contains the master "
          "key but no rendering code. The database enforces row-level security so that even a leaked publishable key "
          "cannot read another player's snapshot. The contract enforces that only the controller may settle and that "
          "a wallet belongs to exactly one world. Each boundary is enforced by a different mechanism, so a mistake in "
          "one layer does not automatically compromise the others."),
    ("h2", "4.2 Component responsibilities"),
    ("p", "Table 4 lists the principal modules and their responsibilities. The most important structural decision is "
          "that the economic core is a shared module rather than a server-only module. The browser loads it for "
          "optimistic presentation of non-economic state and for the local preview of the island, the server loads it "
          "for authority, and the tests load it directly. Because the same file executes in all three contexts, a "
          "rule cannot silently differ between them."),
    ("t", "Table 4 Principal components and responsibilities",
     ["Component", "Location", "Responsibility"],
     [["Economic core", "shared/core.js", "World geometry helpers, merchants, logistics, farming, gathering, crafting, dialogue, clock and fixed-step update"],
      ["Pricing rules", "shared/merchant-rules.js", "Quotes, reason strings, daily costs, arrears, closure, calendar and regular-customer policy"],
      ["State codec", "shared/state.js", "Snapshot capture and restore with version tolerance"],
      ["HTTP client", "shared/http-client.js", "Authenticated requests, retries, error normalisation"],
      ["Movement view", "shared/movement-view.js", "Predicted player position and reconciliation helpers"],
      ["NPC view", "shared/npc-view.js", "Delayed-timeline interpolation of confirmed NPC positions"],
      ["World registry", "server/index.cjs", "Authentication, routing, per-island serialisation, ticker, autosave, settlement worker"],
      ["Action surface", "server/world.cjs", "Whitelisted intent names, argument validation, distance checks"],
      ["Simulation clock", "server/simulation.cjs", "Fixed 0.1 s advance, chunked offline catch-up"],
      ["Chain adapter", "server/near.cjs", "Wallet derivation, balance diffing, settlement call, views"],
      ["Retention", "server/retention.cjs", "Repeat customers, shop stock and pricing, town projects, reports"],
      ["Employment", "server/employment.cjs", "Job board, escrow reservation, delivery validation, expiry"],
      ["Credit", "server/credit.cjs", "Lender capital, loans, fees, arrears, conservation checks"],
      ["Renderer", "game/aftermarket.html", "Three.js scene, island geometry, camera, HUD, phone interface"],
      ["Client entry", "game/client.entry.js", "Session bootstrap, intent queue, sync loop, login and wallet flows"],
      ["Contract", "contracts/economy/src/lib.rs", "NEP-245 balances, world binding, revision guard, licences"]],
     [1.2, 1.75, 3.1]),
    ("h2", "4.3 Data flow for a player action"),
    ("p", "Consider a player pressing F beside a tree. The client already knows the tree identifier and its own "
          "predicted position. It posts an intent containing the action name, the resource identifier and the "
          "predicted coordinates. The server resolves the session to a user, loads or creates the island, and enters "
          "the per-island serial queue. Inside the queue it checks that the action name is whitelisted, that the "
          "resource exists and is available, and that the claimed position is consistent with the server's last known "
          "position. If the claim is implausible, the server ignores it and validates against its own coordinates."),
    ("p", "On success the core begins a harvest job, which completes after a number of simulation seconds. The "
          "server saves the resulting snapshot, increments the revision, records the command identifier and appends a "
          "settlement payload containing net deltas relative to the last checkpoint. The response contains the new "
          "state, the revision and any queued events. The client applies the state, and the settlement worker later "
          "drains the payload to the contract. Figure 2 shows the six stages and where each guarantee is enforced."),
    ("f", "lifecycle.png", "Figure 2 Lifecycle of an action, from input to settlement. Validation and commit are serialised per island; settlement is asynchronous and ordered.", 6.1),
    ("p", "Two details in this flow are worth isolating. First, the client's predicted position is used only for the "
          "one-shot distance check and never mutates the authoritative player object. The server accepts the claim "
          "only if it is within 80 world units of its own last known position, roughly thirteen seconds of maximum "
          "movement, and otherwise falls back to its own coordinates. That rule fixed a real defect: players walking "
          "to a distant forest were told to move closer because the server's position lagged the client's predicted "
          "position by the sync interval."),
    ("p", "Second, the settlement payload is computed as a difference against the last checkpoint rather than as a "
          "list of transaction events. If a player harvests three timber and crafts one furniture between "
          "checkpoints, the payload contains a positive timber delta and a smaller positive furniture delta, not four "
          "separate records. Differencing keeps the contract call small, bounds it well below the 100-change limit, "
          "and makes retries naturally idempotent because the same revision produces the same absolute target."),
    ("h2", "4.4 Concurrency and failure handling"),
    ("p", "Each island has a promise-chained serial queue. Requests for the same player are processed in arrival "
          "order, so two rapid purchases cannot interleave inside the economy. Different players proceed in parallel "
          "because they are independent worlds. The registry holds at most twenty islands; beyond that it returns a "
          "retryable busy response rather than exhausting memory. Islands are evicted on save failure, because an "
          "in-memory state that could not be persisted must not be served again."),
    ("p", "The background ticker advances every loaded island by the elapsed wall-clock time, capped to avoid a "
          "pathological catch-up after a long pause. Autosave runs every ten seconds when the island is idle. When an "
          "island is loaded after being absent, the server computes the elapsed interval, runs the catch-up in "
          "ten-second chunks, yields to the event loop between chunks, and reports progress through the session "
          "response so that the client can display an honest loading state. The accelerated preview temporarily "
          "advances the same island at 49 times real time and then restores normal pacing."),

    ("h1", "5 Technology Stack"),
    ("h2", "5.1 Selection criteria"),
    ("p", "The stack was selected against four criteria: the ability to share code between browser and server, the "
          "availability of a mature three-dimensional renderer, a relational store with row-level security, and a "
          "contract language with a well-specified multi-token standard. The project deliberately avoids large "
          "frameworks. The server uses Node's built-in HTTP module rather than Express, and the client uses the DOM "
          "directly rather than React. This is not a rejection of frameworks in general; it reflects the size of the "
          "team and the value of keeping the request path legible. A reader can trace a request from socket to "
          "economy in three files."),
    ("t", "Table 5 Technology stack and rationale",
     ["Layer", "Technology", "Version", "Rationale"],
     [["Rendering", "Three.js", "0.128", "Mature WebGL renderer with a small API surface; sufficient for a stylised island"],
      ["Client language", "JavaScript (ES modules)", "ES2022", "No build-time type system required; shared with Node"],
      ["Bundling", "esbuild", "0.28", "Fast single-command bundle with no configuration"],
      ["Server runtime", "Node.js", "22.14+", "Built-in HTTP, crypto and test runner; one language across tiers"],
      ["Database", "Supabase Postgres", "Managed", "Row-level security, transactional functions, managed auth"],
      ["Local database", "SQLite (node:sqlite)", "Bundled", "Zero-install development that never emits chain receipts"],
      ["Auth", "Supabase Auth", "2.x", "Email magic links and guest sessions with server-verified tokens"],
      ["Chain SDK", "near-api-js", "7.x", "Account abstraction, function calls, finality control"],
      ["RPC", "Public NEAR RPC plus QuickNode fallback", "—", "Router fails over on rate limits or upstream errors"],
      ["Contract", "Rust with near-sdk", "5.x", "Typed storage, NEP-245 events, deterministic execution"],
      ["Wallet login", "EIP-1193 provider, EIP-191 signature", "—", "MetaMask personal signing without extra SDKs"],
      ["AI dialogue", "Groq OpenAI-compatible API", "gpt-oss-20b", "Optional, bounded merchant proposals in JSON mode"],
      ["Testing", "node:test, jsdom, PGlite", "—", "Fast unit, DOM and SQL tests without external services"]],
     [1.05, 1.75, 1.0, 2.25]),
    ("h2", "5.2 Why a shared core rather than duplicated rules"),
    ("p", "The alternative to a shared core is to implement the economy on the server and a simplified mirror on the "
          "client for display. That approach is common and it fails in a specific way: the mirror drifts. A price "
          "shown locally differs from the price charged; a progress bar completes before the server agrees. The shared "
          "core removes that class of defect, but it imposes discipline. The core cannot depend on browser globals or "
          "on Node-only modules. Time must be passed in rather than read from a clock. Randomness must be seeded and "
          "serialisable. The result is a module that behaves identically in three hosts, which is also what makes the "
          "accelerated preview trustworthy."),
    ("h2", "5.3 Why Supabase rather than a bespoke backend"),
    ("p", "Supabase provides three properties that would otherwise have to be built: authentication with verified "
          "bearer tokens, row-level security expressed in SQL, and transactional functions that can atomically update "
          "a snapshot and enqueue an outbox row. The application never trusts a client-supplied user identifier; it "
          "calls `auth.getUser` on every request. The service role key exists only on the server. Anonymous and "
          "authenticated roles are granted select on their own rows and nothing else, while the commit function is "
          "executable only by the service role."),
    ("p", "Local development replaces Supabase with SQLite and a development authentication store. That path is "
          "intentionally incapable of generating chain receipts: it has no signer. This prevents an accidental claim "
          "that local testing proved on-chain behaviour, a distinction the project maintains throughout its evidence "
          "records."),
    ("h2", "5.4 Why NEAR and NEP-245"),
    ("p", "NEAR offers low, predictable fees, named accounts, and first-class support for multi-token contracts. The "
          "NEP-245 standard allows one contract to hold balances for many token classes with batch operations, which "
          "matches the eight resource classes used here and keeps a checkpoint within a single call. The contract is "
          "written with near-sdk, which provides typed collections, JSON events and storage accounting. The "
          "controller account pays gas and storage, so players never need a funded native account [21]."),
    ("p", "The trade-off is that NEAR's asynchronous cross-contract calls introduce complexity that a simple "
          "single-contract game avoids. The implementation therefore keeps settlement to one call into the economy "
          "contract and implements the standard transfer methods without approvals. Cross-contract receiver "
          "callbacks are implemented and tested, but the game itself does not use them, which keeps the settlement "
          "path deterministic."),
    ("h2", "5.5 Optional language-model merchants"),
    ("p", "An optional integration with Groq allows three named merchants to produce dialogue and one constrained "
          "proposal per inference. The model receives current stock, treasury, goal and public pricing explanations. "
          "It does not receive keys, tokens or other players' data. The proposal is restricted to holding, restocking "
          "timber or selling surplus produce, and the deterministic rule module chooses the item, quantity, price and "
          "counterparty, then revalidates cash, capacity and closure. The model cannot mint, set a price or move "
          "funds. Inference runs outside the simulation lock with a seven-second timeout, one request at a time and a "
          "daily cap, so a slow provider cannot stall gameplay [24]."),
]

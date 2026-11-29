# -*- coding: utf-8 -*-
"""Part 1: abstract, introduction, related work."""

BLOCKS = [
    ("h1", "Abstract"),
    ("p", "Blockchain games promise verifiable digital ownership, but most implementations expose players to seed "
          "phrases, transaction fees and confirmation delays before they can perform a single in-game action. This "
          "paper documents the design, implementation and evaluation of Solomon's Island Market, a browser-based "
          "trading and survival game in which a persistent island economy is simulated on an authoritative server "
          "and item ownership is checkpointed to a NEP-245 multi-token contract on the NEAR testnet. The game is "
          "built around a single thesis: the economy itself should be the gameplay. Six autonomous merchants hold "
          "finite cash, inventory and storage capacity; they quote prices from stock and demand, pay daily operating "
          "costs, accumulate arrears, close when they become insolvent, and reopen only when a player invests capital. "
          "Players gather timber and ore, craft furniture, accept delivery jobs, build a customer book, invest in "
          "town projects and eventually purchase a business licence that is itself a bound on-chain token.\n"
          "The contribution described here is not the token standard but the integration. A shared deterministic "
          "simulation core runs identically in the browser, on the server and during accelerated previews, so that a "
          "week of island time can be replayed in about one minute without divergence. Every player action is "
          "expressed as a whitelisted intent; the server validates distance, funds, inventory and capacity before it "
          "mutates state. State is committed with optimistic revision guards, durable command identifiers and a "
          "transactional outbox, and an ordered settlement worker converts net balance changes into replay-protected "
          "contract checkpoints. Wallet identity is derived deterministically from the authenticated account, so "
          "players never manage keys or pay gas. An optional MetaMask sign-in path uses a server-issued nonce and "
          "EIP-191 personal signing to bind an Ethereum address to a session.\n"
          "The system is implemented in JavaScript, Rust and SQL: a Three.js renderer, a dependency-light Node.js "
          "server, a Supabase Postgres schema with row-level security, and a near-sdk contract deployed on testnet. "
          "The paper reports the architecture, the economic rules, the persistence and settlement pipeline, the "
          "contract's invariants, the development process, and the evaluation evidence gathered through 322 automated "
          "tests, browser checks and measured frame and network profiles. It concludes with the trust boundaries that "
          "remain, namely custodial keys, a permissioned controller and single-instance settlement, and with the "
          "engineering lessons that generalise to other games that want blockchain ownership without blockchain "
          "friction."),
    ("p", "Keywords: blockchain games; NEP-245; NEAR protocol; authoritative simulation; deterministic economy; "
          "transactional outbox; optimistic concurrency; client-side prediction"),

    ("h1", "1 Introduction"),
    ("h2", "1.1 Background"),
    ("p", "Digital games have always contained economies, but for most of their history those economies were "
          "closed. Currency, items and progress lived inside a publisher's database and had no existence outside it. "
          "The introduction of programmable blockchains changed the technical possibility: a token contract can record "
          "ownership in a way that any client can verify, and a transfer can settle without the original operator's "
          "permission [1], [2]. A generation of games subsequently experimented with player-owned assets, tokenised "
          "currencies and play-to-earn reward structures. The results were mixed. Ownership became verifiable, but the "
          "player experience often degraded: a new player had to install a browser extension, protect a seed phrase, "
          "acquire the network's native currency, and approve several transactions before reaching the first "
          "meaningful decision."),
    ("p", "This paper starts from the opposite direction. Rather than asking how to add a blockchain to a game, it "
          "asks what a game would look like if on-chain ownership were treated as an infrastructural detail, in the "
          "same category as a database or a content delivery network. The result is Solomon's Island Market, a "
          "single-player persistent trading game whose items are real NEP-245 tokens on the NEAR testnet [4]. The "
          "player never sees a key, a gas estimate or a confirmation modal during normal play. Ownership is still "
          "verifiable, still settles to a public contract, and still produces receipts that can be inspected "
          "independently. The friction is removed by custody and sponsorship, not by pretending the chain is absent."),
    ("p", "The second design commitment is that the economy is not a reward layer bolted onto a movement game. It is "
          "the game. The island contains six businesses with finite working capital, and each one can run out of the "
          "goods it sells or the cash it needs to buy. Prices respond to stock and demand. Daily operating costs "
          "create bankruptcy risk. A closed merchant stays closed until someone invests enough to clear its arrears and "
          "restore working capital. The player is therefore never solving a combat puzzle; the player is reading a "
          "market, choosing what to produce, and deciding when a struggling business is worth saving. This framing "
          "follows a long line of work on virtual economies as designed systems rather than incidental side effects "
          "[10], [11]."),
    ("h2", "1.2 Problem statement"),
    ("p", "Three concrete problems motivated the implementation. The first is the ownership problem: if items exist "
          "only in a server database, players must trust the operator to preserve them, and the operator must trust "
          "every client not to forge them. The second is the consistency problem: a browser game with a persistent "
          "economy must reconcile a locally predicted player position with an authoritative server position, without "
          "duplicating purchases when a network retry occurs. The third is the time problem: an economy that only "
          "advances while a tab is open cannot support offline businesses, and an economy that advances differently in "
          "preview mode than in real time cannot be trusted as a forecast."),
    ("p", "These problems interact. A naive solution to ownership is to let the client sign transactions, which "
          "reintroduces wallet friction and makes cheating easy if the client is compromised. A naive solution to "
          "consistency is to save after every action, which turns a 0.1-second simulation step into a database round "
          "trip and creates partial states when the process dies mid-write. A naive solution to time is to run a "
          "background job per player, which does not scale beyond a single machine and still drifts from the client's "
          "model. The design presented here addresses all three with one mechanism: a single deterministic core whose "
          "state transitions are pure functions of elapsed time and validated intents, persisted atomically, with "
          "chain effects expressed as an ordered queue of net deltas."),
    ("h2", "1.3 Objectives and contributions"),
    ("p", "The project pursued five objectives. First, a player should reach the first meaningful economic decision "
          "within one minute of opening the page, without installing anything or creating a password. Second, all "
          "economic state must be server-authoritative, with the client restricted to intent submission and "
          "presentation. Third, item ownership must be checkpointed to a public contract with replay protection, and "
          "the checkpoint must be idempotent under retries. Fourth, the same simulation must drive live play, offline "
          "catch-up and an accelerated week preview, with no separate \"preview rules\". Fifth, the game must remain "
          "playable when the chain is unavailable: settlement may lag, but gameplay must not block."),
    ("p", "The contributions reported in this paper are: (i) an architecture that separates gameplay truth, "
          "persistence and settlement into three explicitly bounded layers; (ii) a deterministic economic core with "
          "seeded randomness that is shared verbatim between browser, server and test harness; (iii) an atomic "
          "commit protocol combining optimistic revision checks, durable command identifiers and a transactional "
          "outbox; (iv) a permissioned NEP-245 contract whose settlement entry point is idempotent by revision and "
          "which binds wallet identities to a single world; (v) an identity scheme that derives managed chain wallets "
          "from authenticated accounts and optionally links an Ethereum address through a signed nonce; and (vi) an "
          "evaluation of the resulting system through automated tests, browser verification and measured performance."),
    ("h2", "1.4 Scope and terminology"),
    ("p", "The system described is a single-player game with one persistent island per account. There is no shared "
          "multiplayer market and no peer-to-peer trading; the contract supports transfers, but external transfers are "
          "not indexed back into the simulation. Settlement targets the NEAR testnet and the deployment command "
          "rejects mainnet. \\'Credits\\' refers to non-redeemable integer game currency stored in cents; the token "
          "identifier is `cash`, but it is not native NEAR, a stablecoin or a claim on fiat. \\'Items\\' refers to the "
          "eight NEP-245 token classes used by the economy. \\'World\\' refers to one player's island, identified by the "
          "authenticated account and used as the contract's replay domain. \\'Snapshot\\' refers to the serialised "
          "economic and simulation state persisted in `game_saves`."),
    ("p", "The term \\'authoritative\\' is used in the strict sense: the server owns the only state that can produce "
          "lasting effects. The client may predict movement for responsiveness, but it cannot assert a balance, an "
          "inventory count or a position that the server will accept without its own validation. The term "
          "\\'settlement\\' means the asynchronous application of net item deltas to the contract; it is explicitly not "
          "a prerequisite for gameplay, and the interface distinguishes pending from confirmed ownership."),
    ("h2", "1.5 Organisation of the paper"),
    ("p", "Section 2 reviews related work on blockchain ownership, virtual economies and networked game "
          "synchronisation. Section 3 derives functional and non-functional requirements. Section 4 presents the "
          "overall architecture and the lifecycle of an action. Section 5 justifies the technology stack. Section 6 "
          "describes the game and its economic rules in detail, including pricing, bankruptcy and retention loops. "
          "Section 7 covers implementation: the shared core, the server, the client, persistence, settlement and "
          "identity. Section 8 analyses the smart contract. Section 9 documents the development process, tooling and "
          "testing strategy, including four debugging case studies. Section 10 evaluates the system against its "
          "requirements. Section 11 discusses trade-offs and lessons, and Section 12 concludes. Appendices reproduce "
          "the API surface, schema and configuration reference."),

    ("h1", "2 Related Work and Technical Background"),
    ("h2", "2.1 Programmable blockchains and digital ownership"),
    ("p", "Bitcoin demonstrated that a replicated ledger could establish ordering without a central authority [1]. "
          "Ethereum generalised the idea with a virtual machine that can execute arbitrary state transitions [2], "
          "[3], which made token contracts possible. Token standards then standardised interfaces: fungible tokens, "
          "non-fungible tokens and, on NEAR, the multi-token standard NEP-245, which allows one contract to manage "
          "many token classes with batch operations [4], [5]. A game with several resource types benefits from the "
          "multi-token model because a single checkpoint can update timber, furniture, ore, gold, crops and currency "
          "in one call, and because metadata can be queried per class rather than per contract."),
    ("p", "The literature on blockchain games has concentrated on two questions: whether ownership changes player "
          "behaviour, and whether token incentives can sustain participation. Both questions matter, but they tend to "
          "obscure an engineering question that determines whether any of it works in practice: how does a real-time "
          "client interact with a ledger whose confirmation latency is measured in seconds? The system in this paper "
          "takes the position that the ledger should be a settlement layer, not an interaction layer. Gameplay reads "
          "and writes a fast authoritative simulation; the ledger receives periodic, ordered, netted checkpoints. This "
          "is analogous to how financial systems separate an operational database from a clearing and settlement "
          "system, a pattern documented in distributed-systems literature [14], [16]."),
    ("h2", "2.2 Virtual economies as designed systems"),
    ("p", "Castronova's early empirical work on a virtual world showed that player economies develop prices, "
          "specialisation and inequality even when designers did not intend them [10]. Lehdonvirta and Castronova "
          "later formalised virtual economy design around sources, sinks, faucets and drains [11]. Solomon's Island "
          "Market follows that tradition deliberately: every item has a source (gathering, farming, mining, import), "
          "a sink (crafting inputs, consumption by merchants, delivery obligations), and a price that is a function of "
          "observable state rather than a global constant. The design also borrows the idea that player-facing "
          "explanations matter: every quote carries a reason string, so a price change can be attributed to stock, "
          "demand, closure or a seasonal event rather than appearing arbitrary."),
    ("p", "Game design frameworks such as MDA separate mechanics, dynamics and aesthetics [9], and Bartle's player "
          "types highlight that different players seek different kinds of satisfaction [8]. The project does not claim "
          "to satisfy every player type; it optimises for players who enjoy reading systems and making incremental "
          "investments. That focus is a design constraint, not an accident, and it is reflected in the interface: the "
          "exchange panel exposes stock, target, cash, capacity and the textual reason behind each quote, rather than "
          "presenting a single buy button."),
    ("h2", "2.3 Authoritative servers, prediction and reconciliation"),
    ("p", "Networked action games have long used client-side prediction with server reconciliation to hide latency "
          "[12], [13]. The standard pattern is that the client simulates locally, the server periodically sends an "
          "authoritative state, and the client replays unacknowledged inputs from the corrected state. This project "
          "adopts a deliberately weaker form. Player movement is predicted locally for rendering only; the server "
          "normalises input, applies collision and speed limits, and publishes a corrected position. Economic actions "
          "are never predicted: the client sends an intent and waits for the authoritative result. That asymmetry is "
          "appropriate because movement errors are visually tolerable and self-correcting, whereas duplicating a sale "
          "or minting an item is not."),
    ("p", "Presentation of non-player characters uses a different technique. Instead of exponential smoothing toward "
          "the newest snapshot, which stalls between sparse updates, the client plays a bounded buffer of confirmed "
          "positions on a delayed timeline [20]. The delay adapts to recent packet spacing, the timeline cannot rewind, "
          "and it never extrapolates beyond confirmed data. Measured on the hosted service, this reduced the share of "
          "frames in which a visibly moving NPC appeared nearly stationary from roughly 62% to about 2%, without "
          "changing server decisions or sync frequency."),
    ("h2", "2.4 Consistency, idempotency and outbox patterns"),
    ("p", "Optimistic concurrency control is the standard alternative to holding a lock across a network round trip: "
          "a writer states the version it expects, and the store rejects the write if the version has moved [15]. "
          "Idempotency is the complementary technique for retries: a request carries a unique identifier, and the "
          "receiver records it so that a duplicate produces the original outcome rather than a second effect [16]. "
          "The transactional outbox pattern addresses the dual-write problem: state and the intent to perform an "
          "external effect are written in one local transaction, and a separate worker performs the effect later. All "
          "three patterns appear in this system, and Section 7.4 explains how they combine."),
    ("p", "These patterns are well known in enterprise systems but less commonly applied to games. Their relevance "
          "here is direct: a player action must change the island state and must eventually change on-chain balances, "
          "but those two systems cannot participate in one distributed transaction. The outbox turns the problem into "
          "an ordered local queue, and the contract's revision check turns at-least-once delivery into exactly-once "
          "effect."),
    ("h2", "2.5 Positioning of this work"),
    ("p", "Compared with fully on-chain games, this system keeps the expensive, high-frequency part of the simulation "
          "off-chain and uses the chain for ownership and provenance. Compared with conventional multiplayer games, "
          "it adds a verifiable ownership layer without asking players to become wallet operators. Compared with "
          "play-to-earn designs that emit tokens as rewards, it models an economy with finite cash and real "
          "insolvency, so that the player's income depends on serving demand rather than on holding an asset. Table 1 "
          "summarises the resulting position."),
    ("t", "Table 1 Positioning relative to three common architectures for game economies",
     ["Architecture", "Where state lives", "Ownership proof", "Player friction", "Fit for this project"],
     [["Fully on-chain game", "Contract state; every action is a transaction", "Native and immediate", "High: keys, gas, latency", "Rejected: too slow for a 0.1 s simulation"],
      ["Conventional server game", "Operator database only", "None outside operator", "Low", "Rejected: no verifiable ownership"],
      ["Server simulation with chain settlement", "Authoritative snapshot plus contract balances", "NEP-245 checkpoint with receipt", "Low: no keys or gas in play", "Adopted"]],
     [1.25, 1.55, 1.25, 1.05, 1.0]),
]

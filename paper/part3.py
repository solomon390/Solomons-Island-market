# -*- coding: utf-8 -*-
"""Part 3: game and economic design, implementation."""

BLOCKS = [
    ("h1", "6 Game and Economic Design"),
    ("h2", "6.1 The island as an economic space"),
    ("p", "The island is a compact coastal settlement with a forest to the north, a harbour to the south, a farm to "
          "the west and a mine inland. Distances matter because gathering, crafting and selling happen at fixed "
          "locations; a player who chooses to craft furniture must physically walk between the forest, the workshop "
          "and a buyer. The layout therefore encodes a small logistics problem without adding a separate transport "
          "system. Roads, buildings, trees, ore nodes and farmland are described in a shared JSON manifest that is "
          "loaded by both the renderer and the server, so the collision geometry used for presentation matches the "
          "geometry used for movement validation."),
    ("p", "The simulation supports a day and night cycle of ten real minutes per island day. The clock is persisted "
          "in the snapshot and drives lighting, non-player-character schedules, shop hours and daily operating costs. "
          "The current build runs the clock downwards, from late evening towards morning, which was a deliberate "
          "presentation choice requested during playtesting: the interface displays a countdown-style day rather than "
          "a conventional clock. Regardless of direction, day boundaries are computed from accumulated simulation "
          "time, so a day change triggers exactly once and cannot be missed during a long catch-up."),
    ("f", "economy_loop.png", "Figure 3 The core economic loop. Each transition consumes a finite resource: time, timber, cash, storage or merchant liquidity.", 4.3),
    ("p", "The island is inhabited by twenty-eight named residents with occupations, schedules and dialogue. Some "
          "are workers at the businesses the player trades with; others are shoppers, farmers, miners or independent "
          "traders. Their schedules move them between home, work and social locations, and their dialogue can report "
          "on the state of the economy, for example the number of cows at a feed trough or the amount of timber "
          "waiting at the yard. They are not economic agents in the strict sense: they do not hold cash or inventory. "
          "Their role is to make the simulation legible, so that a price change has a visible cause rather than "
          "appearing as an arbitrary number."),
    ("h2", "6.2 Capital, inventory and the six businesses"),
    ("p", "Table 6 lists the economic actors that hold cash or inventory. The player begins with fifty dollars of "
          "game credit and no goods, which is enough to craft a small number of furniture sets but not enough to buy "
          "the trading post. The Timber Supply Co. begins with two thousand dollars, twenty timber and a storage "
          "capacity of forty. Oak & Iron begins with eight hundred dollars, two timber and a furniture line that "
          "consumes three timber and two dollars of labour per set. The Harbour Road Trading Post is initially "
          "unowned and for sale at one hundred and fifty dollars, with a timber shelf capacity of ten and a default "
          "selling price of eighteen dollars."),
    ("p", "The Port Warehouse, Greenfield Farm and Harbour Road Market complete the set. The port holds a large "
          "timber capacity and funds restocking jobs; the farm produces maize, cassava and milk and sells them at "
          "retail and wholesale prices; the market buys furniture, gold and produce for local consumption. Two "
          "further ledger identities exist without a shopfront: the Forestry Crew and the Gold Mine, which represent "
          "production and processing, and the lender, job desk and customer desk, which hold escrowed or reserved "
          "funds. Every one of these identities receives its own derived on-chain wallet, so a merchant's inventory "
          "is separable from the player's and from every other merchant's."),
    ("t", "Table 6 Economic actors and initial conditions (game credits in cents)",
     ["Actor", "Initial cash", "Initial inventory", "Capacity", "Role"],
     [["Player", "$50.00", "none", "—", "Gathers, crafts, trades, invests"],
      ["Timber Supply Co.", "$2,000.00", "20 timber", "40 timber", "Primary timber seller; $90 daily lease"],
      ["Oak & Iron Workshop", "$800.00", "2 timber", "30 timber, 20 furniture", "Crafts furniture from 3 timber plus $2 labour"],
      ["Harbour Road Trading Post", "$0.00", "none", "10 timber", "Purchasable business; player-set prices"],
      ["Port Warehouse", "$600.00", "none", "60 timber", "Restocking jobs; bulk timber demand"],
      ["Greenfield Farm", "$400.00", "12 maize, 8 cassava, 6 milk", "60 / 60 / 40", "Produce supply and cattle simulation"],
      ["Harbour Road Market", "$1,200.00", "none", "50 produce, 20 furniture", "Consumer demand for furniture, gold and produce"],
      ["Lender (Marlow)", "$200.00", "none", "—", "Short-term credit at a fixed fee"],
      ["Job desk / customer desk", "reserved", "none", "—", "Escrowed wages and reserved customer budgets"]],
     [1.45, 0.95, 1.35, 1.15, 1.2]),
    ("p", "The daily lease is the mechanism that makes insolvency possible. Each island day the Timber Supply Co. "
          "pays ninety dollars, recorded as an expense and subtracted from cash. If cash is insufficient, the "
          "remaining amount becomes arrears and the business closes: its activity label changes to \\'Closed: awaiting "
          "investment\\' and every quote from it is marked closed. A closed business accrues no new bills. Reopening "
          "requires that both the arrears are cleared and positive working capital remains, which is why an "
          "investment must be sized to the debt rather than to a flat fee. The rule is deliberately simple, but it "
          "produces a genuine strategic question: rescuing a supplier preserves a source of cheap timber, while "
          "letting it fail may allow a player-owned post to capture its margin."),
    ("h2", "6.3 The item catalogue"),
    ("p", "Eight token classes cover the economy. Timber is gathered from trees and consumed by crafting, delivery "
          "jobs and farm repairs. Furniture is crafted and sold to the market, to repeat customers or to the "
          "workshop's contract. Ore is mined and processed two-for-one into gold, which the market buys at a high unit "
          "value. Maize, cassava and milk are farm goods with retail and wholesale prices. Cash is itself a token "
          "class so that merchant treasuries can be represented on-chain in the same checkpoint as goods, with two "
          "decimals. Gold uses three decimals to allow fractional grams."),
    ("t", "Table 7 The eight NEP-245 token classes",
     ["Token", "Decimals", "Source", "Sink", "Notes"],
     [["cash", "2", "Sales, jobs, loans", "Purchases, wages, lease, fees", "Non-redeemable game credit; integer cents"],
      ["timber", "0", "Trees; port imports", "Crafting, jobs, farm repairs", "Core industrial input"],
      ["furniture", "0", "Oak & Iron crafting", "Market, repeat customers, contract", "Main value-added good"],
      ["ore", "0", "Mine nodes", "Processing plant", "Two ore produce one gram of gold"],
      ["gold", "3", "Processing", "Market", "High unit value, fractional grams"],
      ["maize", "0", "Farm fields", "Market, wholesale buyers", "Seasonal price factor"],
      ["cassava", "0", "Farm fields", "Market, wholesale buyers", "Seasonal price factor"],
      ["milk", "0", "Cattle", "Market, wholesale buyers", "Depends on feed and water levels"]],
     [0.95, 0.7, 1.35, 1.85, 1.25]),
    ("h2", "6.4 Pricing from stock and demand"),
    ("p", "Prices are not constants. For each quoted item the rule module computes a scarcity term from the "
          "difference between current stock and a target stock, and a demand term from recent net depletion. The "
          "multiplier is one plus thirty-five percent of scarcity plus up to twenty percent of demand, clamped to the "
          "range 0.65 to 1.55, and the final price is rounded to the nearest twenty-five cents. Scarcity is itself "
          "clamped to the interval from minus one to one, so an empty shelf cannot produce an unbounded price and a "
          "glut cannot produce a negative one."),
    ("p", "The formula is intentionally legible. A player who sees twenty timber on a shelf with a target of twenty "
          "sees the base price. A player who sees two timber sees a premium of roughly thirty percent, and the quote "
          "text says so. Demand is computed as eighty percent of the previous demand estimate plus any positive drop "
          "in stock since the last update, which means that a single large purchase raises the price for a short "
          "period and then decays. Figure 4 plots the resulting curve for timber at a base price of twenty dollars."),
    ("f", "price_curve.png", "Figure 4 Quoted price as a function of stock relative to target. Steps arise from rounding to the nearest $0.25; the plateau at the extremes is the clamp.", 5.6),
    ("p", "Two properties follow from the design. First, the player cannot sell unlimited goods: each merchant has a "
          "finite cash balance and a finite storage capacity, and a sale is refused when either is exhausted. Second, "
          "arbitrage is bounded by distance and time, not by an invisible spread. A player can buy timber cheaply "
          "when the yard is overstocked and sell it when the yard is short, but doing so requires walking between "
          "locations while the simulation continues to move prices. The economy therefore rewards attention rather "
          "than repetition."),
    ("h2", "6.5 Production, jobs and escrow"),
    ("p", "Crafting furniture consumes three timber and two dollars of labour and takes eight island seconds. The "
          "inputs are checked at the start of the job and removed immediately, so a player cannot start two crafts "
          "with the same timber. The output appears only when the job completes, and if the player walks away from the "
          "workshop the job continues but the delivery must still happen at the workshop. This is a small example of "
          "the general rule that jobs own their inputs: cancellation or failure does not silently refund them."),
    ("p", "The job board adds a second demand channel. Three order types exist: a workshop supply run for three "
          "timber at the current timber bid plus one dollar per unit, a harbour restocking run for two timber at "
          "thirty-six dollars, and a market furnishing order for one furniture at fifty-five dollars. Each order is "
          "available only when the employer's stock is below a threshold, each can be completed once per island day, "
          "and each expires after two island days. When a player accepts an order, the employer reserves the entire "
          "reward in a separate escrow identity, so the money cannot be spent on something else while the delivery is "
          "outstanding."),
    ("t", "Table 8 Merchant job orders",
     ["Order", "Delivery", "Vacancy condition", "Reward", "Escrow"],
     [["Workshop supply run", "3 timber at Oak & Iron", "Workshop timber below 9", "Timber bid plus $1 per unit", "Employer cash reserved at acceptance"],
      ["Harbour restocking", "2 timber at the port forecourt", "Port timber below 30", "$36.00", "Employer cash reserved at acceptance"],
      ["Furnish the market", "1 furniture at the market", "Market furniture below 5", "$55.00", "Employer cash reserved at acceptance"]],
     [1.35, 1.55, 1.25, 1.15, 1.5]),
    ("p", "Delivery is validated on the server for distance, quantity, ownership, shop closure and storage "
          "capacity. A closed shop cannot accept goods, and a full warehouse refuses the delivery; in both cases the "
          "player may wait, help the business recover, or cancel. Cancellation never pays the player and returns the "
          "reserved money to the employer. Completion records income, adds one reputation point and advances a "
          "career counter: three completions produce the title Trusted Courier and ten produce Island Specialist."),
    ("h2", "6.6 Credit, repeat customers and public projects"),
    ("p", "Back Alley Credit provides a small, bounded loan facility. Marlow begins with two hundred dollars and "
          "lends twenty or fifty dollars at a fixed twenty percent fee, due after three island days. Offline time and "
          "accelerated preview both count towards the due date. An overdue loan receives exactly one five-dollar late "
          "fee, with no compounding, no automatic deduction and no asset seizure; further advances are blocked while "
          "a balance is outstanding, and repayment can be incremental up to ten dollars or cleared in full. The "
          "lender's cash is included in the normal checkpoint under its own ledger identity, and the rules conserve "
          "cash between the player and the lender."),
    ("p", "Repeat customers extend the loop beyond opportunistic trading. Three customers, representing the "
          "workshop, the market and the farm, publish standing orders for timber or furniture when their stock falls "
          "below a target. A player who owns the trading post can stock shelves, set prices and accept reservations. "
          "Paid collections build a relationship counter that raises the customer's budget by three percent after "
          "three collections and six percent after eight, and a shop report summarises sales and earnings that "
          "occurred while the player was away. Town projects provide a shared sink: three paid construction projects "
          "consume goods and money and produce visible improvements, while an announced festival calendar changes "
          "prices for two-day phases."),
    ("p", "The calendar cycles through festival preparations, an island furniture festival and a harvest fair. During "
          "the furniture festival, furniture prices and repeat-customer budgets rise by twenty percent and market "
          "demand rises from four to eight sets. During the harvest fair, farm retail prices fall by twenty percent. "
          "The calendar is exposed through a phone application and through the reason strings attached to quotes, so "
          "the player can plan production before the phase changes rather than discovering it afterwards."),

    ("h1", "7 Implementation"),
    ("h2", "7.1 The shared deterministic core"),
    ("p", "The core is a single module that exports a factory function. Each invocation creates an independent world "
          "with its own seeded random number generator, its own simulation clock and its own economic state. Seeding "
          "matters for two reasons: it makes tests reproducible, and it prevents one player's island from influencing "
          "another's. The core does not read the system clock. Time advances only when `update` is called with a "
          "delta, which is what allows the same code to run at real time, at forty-nine times real time, and in "
          "arbitrary chunks during catch-up."),
    ("p", "The update function performs movement integration, non-player-character scheduling, logistics, farming, "
          "production and clock advancement. A separate rules module runs every five simulated seconds and handles "
          "daily operating costs, closure and reopening, price publication, calendar transitions, job vacancies and "
          "customer availability. Splitting the two cadences keeps the per-tick cost low while allowing economic "
          "policy to be written at a human scale. The canonical simulation step is one tenth of a second; the server "
          "accumulates real elapsed time and consumes it in whole steps, carrying the remainder forward so that no "
          "time is lost or double-counted."),
    ("p", "State capture is explicit. Rather than serialising the entire object graph, the codec selects the fields "
          "that constitute saved state: economy balances, inventories, prices, histories, retention counters, job "
          "state, clock, quest progress and player position. Transient fields such as collision grids, navigation "
          "graphs and renderer handles are rebuilt on load. The codec tolerates missing fields by applying defaults, "
          "which allows an older save to load after a new field is introduced without a migration."),
    ("h2", "7.2 The server request path"),
    ("p", "The server is a single Node process with a small routing table. Static assets are served from disk; API "
          "routes are matched by path and method. Every authenticated route resolves a bearer token to a user before "
          "touching an island. Three token kinds are accepted: a Supabase access token verified through the auth "
          "service, a guest session token created by an isolated admin flow, and an in-memory wallet session token "
          "minted after a signature check. The wallet token is deliberately short-lived and is not persisted, because "
          "it exists only to bind a browser session to a verified address."),
    ("p", "The island registry is a map from user identifier to a promise for a loaded world. Loading is itself "
          "serialised so that two simultaneous requests cannot construct two worlds for the same player. The loader "
          "reads the saved snapshot, builds a world, applies the snapshot, restores carry-over fields such as the "
          "economic remainder, and runs catch-up if the stored wall-clock timestamp is older than one second. A "
          "twenty-island cap protects memory; an evicted island is simply reloaded from its last snapshot on the next "
          "request, paying the catch-up cost."),
    ("p", "The action endpoint accepts an action name and an argument object. The world module owns a fixed "
          "dictionary of permitted names, and anything else raises an unknown-action error. Each entry performs its "
          "own argument checks; for example, a price adjustment must be exactly plus or minus one hundred cents, a "
          "capital transfer must be exactly plus or minus two thousand cents, and a harvest identifier must be an "
          "integer. This dictionary is the security boundary between the network and the economy: there is no "
          "generic setter, no reflective dispatch and no way to assign a balance."),
    ("t", "Table 9 Intent surface exposed by the server",
     ["Group", "Intents", "Validation highlights"],
     [["Movement and world", "sync", "Normalised vector, speed cap, collision, server-owned position"],
      ["Gathering and production", "harvest, craft, processOre", "Resource availability, proximity, inputs, workshop location"],
      ["Trade", "buyTimber, sellTimber, buyFurn, sellFurniture, sellGold, buy_maize, buy_cassava, buy_milk, sellAgri", "Merchant cash, capacity, shop closure, player funds"],
      ["Business", "buyPost, stock, setPrice, upgrade, invest, moveCapital", "Ownership, price bounds, capital bounds"],
      ["Jobs", "acceptJob, completeJob, cancelJob", "Vacancy, one active job, distance, quantity, escrow"],
      ["Retention", "acceptCustomer, cancelCustomer, stockShop, packShop, shopPrice, startTownProject, supplyTownProject, readShopReport", "Relationship state, shelf capacity, project inputs"],
      ["Credit", "borrow, repayLoan", "Lender capital, outstanding balance, amount bounds"],
      ["Social", "talk, choose, closeTalk, call, message", "Proximity, contact list, cooldown"]],
     [1.35, 3.15, 1.55]),
    ("h2", "7.3 The client: prediction, rendering and input"),
    ("p", "The client is a thin application over the renderer. It bootstraps a session, loads the snapshot and "
          "constructs the scene from the shared world manifest. Movement input is sampled continuously and sent to "
          "the server on a short loop: every fifty milliseconds while moving, with a send every hundred and fifty "
          "milliseconds if the vector changed, and a keep-alive every second when idle. Locally, the player mesh "
          "moves immediately from the same input, which makes the controls feel responsive despite a median round trip "
          "of several hundred milliseconds."),
    ("p", "Snapshots carry a revision and a sequence. The client keeps the highest applied revision and discards "
          "older responses, which prevents a delayed reply from rewinding the visible state. Economic actions are "
          "queued and applied one at a time; the queue prevents two clicks from racing and makes the causation of a "
          "failure message unambiguous. If a request fails because the connection dropped, the client retries with "
          "the same command identifier, and the server either applies it once or reports that it has already been "
          "applied."),
    ("p", "Interaction is keyboard-first and touch-capable. F performs the primary contextual action, G performs the "
          "secondary action such as accepting a contract, and the phone is opened with P or by tapping its icon. The "
          "objective panel collapses to a compact line and remembers its collapsed state in local storage. A defect "
          "found during testing is instructive: after logging in, focus remained inside the welcome form, whose key "
          "handler stopped propagation, so F and G never reached the game. The fix restricted key capture to text "
          "fields and cleared focus when the island opened, which restored both movement and interaction."),
    ("h2", "7.4 Persistence: revisions, command identifiers and the outbox"),
    ("p", "A save is a single transactional call. The server supplies the user identifier, the revision it believes "
          "is current, the new snapshot, the projected chain balances, the wallet identifier, an optional settlement "
          "payload and an optional command identifier. The database function inserts a save row if none exists, then "
          "updates the row only where the stored revision matches the expected revision. A mismatch raises a revision "
          "conflict. If a command identifier is supplied, it is inserted into a command table with a primary key of "
          "user and command; a duplicate insert is detected and the function raises before applying anything. On "
          "success the revision is incremented and, if a payload exists, an outbox row is inserted with that revision."),
    ("p", "The ordering of these operations is deliberate. The command record and the state change commit together, "
          "so a retry cannot produce a second effect even if the first response was lost. The outbox row and the "
          "state change commit together, so it is impossible to have a saved state whose ownership change was never "
          "queued. The revision is assigned by the database rather than by the server, so two server instances could "
          "not invent the same revision. The outbox is unique on user and revision, which turns a duplicate enqueue "
          "into a constraint violation rather than a duplicate settlement."),
    ("p", "A database trigger normalises denormalised history in the same transaction. It upserts a player profile, "
          "inserts new transactions keyed by sequence, samples prices at a fixed time granularity, and records "
          "economic events. Because the trigger is part of the same transaction, a query for price history can never "
          "observe a state that the save did not contain. This is a compact application of the outbox and "
          "idempotency patterns discussed in Section 2.4."),
    ("h2", "7.5 Settlement to the contract"),
    ("p", "The settlement worker polls the outbox in identifier order and processes one job at a time. For each job "
          "it reconstructs the payload, calls the contract's `settle_world` entry point with the world identifier, "
          "revision, change list and optional licence owner, waits for finality, and records the transaction hash or "
          "the failure. Processing strictly in order is what preserves the meaning of a revision: a later checkpoint "
          "cannot be applied before an earlier one. The cost is head-of-line blocking, which is acceptable at the "
          "current scale and is documented as a limitation."),
    ("p", "The payload is computed by comparing the projected balances of twelve ledger identities across eight "
          "token classes with the last confirmed checkpoint, producing at most ninety-six balance keys. Only non-zero "
          "differences become changes, so a quiet island produces no settlement at all. A licence, once purchased, is "
          "added as a special balance and an owner field. The contract enforces a maximum of one hundred changes, "
          "which the current economy cannot exceed; the bound exists to protect the contract from unbounded work."),
    ("p", "Failure handling distinguishes three cases. A transport failure is retried with the same revision, which "
          "is safe because the contract records the applied revision. A contract rejection due to insufficient "
          "on-chain balance indicates that the snapshot and the chain have diverged; the job is marked failed with "
          "the error, and the interface reports that ownership cannot be confirmed rather than inventing a receipt. "
          "An idempotent no-op, where the contract returns false because the revision was already applied, is treated "
          "as success but does not overwrite the original receipt hash. This distinction matters: the system never "
          "claims a transaction that it cannot point to."),
    ("h2", "7.6 Identity and key derivation"),
    ("p", "Each authenticated account maps deterministically to a set of managed wallet identities. The server "
          "computes an HMAC-SHA256 over a domain-separated string containing the user identifier and the actor name, "
          "using a master key held only in the environment. The resulting thirty-two bytes are wrapped in a PKCS#8 "
          "Ed25519 private key structure, and the corresponding public key becomes the on-chain account identifier. "
          "Because the derivation is deterministic, the same account always returns to the same wallets, and because "
          "the master key never leaves the server, a client cannot derive them."),
    ("p", "The scheme is custodial by design. There is no seed phrase, no export and no multi-party computation. "
          "This is disclosed in the interface and in the documentation, and it is the main trust boundary of the "
          "project: the operator could, in principle, move assets held by derived wallets. The alternative, "
          "non-custodial signing in the browser, would have reintroduced exactly the friction the project set out to "
          "remove and would have made every sale depend on a wallet prompt. The project chooses transparency over a "
          "claim of decentralisation it does not meet."),
    ("h2", "7.7 Authentication paths"),
    ("p", "Three sign-in paths share one session abstraction. Email magic links are the production path: the client "
          "requests a one-time link, the auth service sends it, and the returned session is verified on every request. "
          "Guest entry creates an isolated auth session through an administrative client without sending email, "
          "subject to a rolling twenty-four-hour creation quota; the resulting account is a real account with its own "
          "island and its own row-level security, not a shared demo sandbox."),
    ("p", "The third path connects an Ethereum wallet. The client requests a random nonce from the server, composes a "
          "human-readable statement containing the domain, the address, the nonce and an issuance time, and asks the "
          "provider to sign it with `personal_sign` [7], [23]. The server recomputes the message, verifies that the "
          "nonce is the one it issued and has not expired, recovers the signer with `verifyMessage`, and compares it "
          "to the claimed address [6]. A successful check mints an in-memory session token and creates or loads an "
          "island keyed to the address. The nonce is single-use, so a captured signature cannot be replayed, and the "
          "flow never asks the player to pay gas or approve a transaction."),
    ("h2", "7.8 Interface structure"),
    ("p", "The interface is a game view with a persistent phone. The phone contains applications for the map, "
          "business, marketplace, jobs, regulars, town projects, credit, messages, inventory and settings. This "
          "structure keeps the three-dimensional view uncluttered while giving economic information enough space to "
          "be read. The map application marks destinations and draws a path; the business application exposes "
          "crafting, stock and prices; the marketplace lists each merchant's stock, cash, capacity and quote reason. "
          "The exchange panel is the densest view and is treated as the game's primary instrument rather than a "
          "secondary menu."),
    ("p", "Accessibility and clarity were treated as functional concerns. Status messages are announced through a "
          "live region, buttons are real buttons with disabled states during requests, and failure messages name the "
          "cause and the remedy rather than displaying a code. The reset action is available in three places, each "
          "with a confirmation dialogue, because playtesting showed that players who wanted a fresh start could not "
          "find a single hidden control. The lesson generalises: destructive or restorative actions should be "
          "discoverable at the point of need."),
]

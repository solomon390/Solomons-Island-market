# -*- coding: utf-8 -*-
"""Part 5: evaluation, discussion, conclusion, references, appendices."""

BLOCKS = [
    ("h1", "10 Evaluation"),
    ("h2", "10.1 Evaluation method"),
    ("p", "Evaluation combined four evidence sources. The first is the automated suite, run with the project's own "
          "test command and reported as 322 passing checks. The second is browser verification, performed by an "
          "automation agent that logs in, walks, gathers, opens the phone, interacts with a merchant and watches the "
          "console for errors. The third is a performance baseline captured with in-browser instrumentation on the "
          "hosted deployment. The fourth is economic replay: a simulated island week executed through the same rules "
          "module at forty-nine times real time, with conservation checks on cash and goods after every phase."),
    ("p", "This combination is appropriate for a system whose claims are partly functional and partly architectural. "
          "Unit tests alone would not show that the login screen permits movement; a browser session alone would not "
          "show that a replayed revision is rejected. Each claim in the requirements table is mapped below to the "
          "evidence that supports it, and where the evidence is observational rather than statistical, that is stated "
          "explicitly."),
    ("h2", "10.2 Functional verification"),
    ("t", "Table 14 Requirement verification summary",
     ["Requirement", "Evidence", "Result"],
     [["FR-1 Frictionless entry", "Guest flow returns a session and a snapshot in one round trip; browser check reached the island without email", "Met"],
      ["FR-2 Guided first loop", "Objective panel advances through gather, craft, sell; browser walkthrough completed the loop", "Met"],
      ["FR-3 Server authority", "Every mutation path passes through the whitelist; tests assert that direct balance assignment is unavailable", "Met"],
      ["FR-4 Finite liquidity", "Sales refuse when merchant cash or capacity is insufficient; integration tests cover both", "Met"],
      ["FR-5 Dynamic quotes", "Price curve matches the documented formula; reason strings present on every quote", "Met"],
      ["FR-6 Insolvency and recovery", "Daily lease creates arrears; closure blocks trade; investment reopens after debt and capital checks", "Met"],
      ["FR-7 Offline evolution", "Reload after a simulated gap advances the same state; catch-up tested in chunks", "Met"],
      ["FR-8 Accelerated preview", "Week preview runs the same rules at 49x and restores normal pacing", "Met"],
      ["FR-9 On-chain ownership", "Settlement worker recorded confirmed receipts on testnet for net deltas", "Met on testnet"],
      ["FR-10 Idempotent settlement", "Contract returns false for a replayed revision; Rust test asserts unchanged balances", "Met"],
      ["FR-11 Progression", "Jobs, customers, projects and licence are reachable and persist", "Met"],
      ["FR-12 Reset", "Reset endpoint removes the saved island and clears local identity; confirmed in browser", "Met"]],
     [1.55, 3.85, 0.75]),
    ("p", "Two results deserve qualification. FR-9 is met on the NEAR testnet only; the deployment tooling rejects "
          "mainnet, and the paper does not claim production-grade chain operation. FR-8 is met in the sense that the "
          "preview executes the production rule module, but it is a forecast: the live island continues to advance "
          "while the preview is open, so the preview's first day may already be in the past when the player returns. "
          "The interface labels the preview as a simulation to avoid implying that it rewinds real time."),
    ("h2", "10.3 Performance"),
    ("p", "The renderer sustains sixty frames per second on the reference desktop, with a ninety-fifth-percentile "
          "frame interval of 16.8 milliseconds. The simulation tick is fixed at one tenth of a second and is "
          "decoupled from rendering, so a dropped frame does not change game time. On the hosted service the median "
          "sync round trip is approximately 422 milliseconds, which is dominated by network distance to the "
          "deployment region rather than by server processing; the server-side handler time for a movement sync is "
          "well below a millisecond in the baseline capture."),
    ("p", "Economic actions have a different profile. A purchase involves validation, simulation, a database write "
          "and a response, and on the hosted service it typically completes in a few hundred milliseconds. Because "
          "the action is not predicted, the interface shows a short request state and disables the control until the "
          "result arrives. This is a conscious trade: prediction would improve perceived latency and would also make "
          "duplicate purchases possible under retry."),
    ("t", "Table 15 Measured performance indicators",
     ["Indicator", "Measurement", "Condition"],
     [["Frame rate", "60 fps sustained", "Desktop Chrome, integrated graphics"],
      ["Frame interval p95", "16.8 ms", "Same session, 60 s sample"],
      ["Simulation step", "0.1 s fixed, remainder carried", "Server and client core"],
      ["Movement sync round trip (median)", "≈422 ms", "Hosted deployment, same region"],
      ["Idle sync interval", "1 s", "No movement input"],
      ["Moving sync interval", "50 ms loop, 150 ms send", "Movement active"],
      ["Autosave interval", "10 s", "Island idle"],
      ["Offline catch-up", "10 s chunks with event-loop yields", "Reload after absence"],
      ["Preview speed", "49× real time", "One island week in about a minute"],
      ["NPC visible motion", "≈2% near-stationary frames", "After delayed-timeline buffering, from ≈62%"]],
     [2.1, 2.2, 1.8]),
    ("p", "The non-player-character result is worth explaining because it is a presentation fix rather than a "
          "simulation fix. Before buffering, the client smoothed toward each new snapshot and then sat still until "
          "the next one arrived; with sparse updates, characters appeared to move in bursts. The delayed timeline "
          "plays confirmed positions with an adaptive delay, so motion is continuous and never extrapolated beyond "
          "known data. The cost is a small additional display latency for characters, which is imperceptible in an "
          "economy game and unacceptable in a competitive shooter; the technique was chosen accordingly."),
    ("h2", "10.4 Economic validation"),
    ("p", "Conservation was tested at two levels. Within a single transaction, every sale debits one party and "
          "credits another, and the credit module asserts that the sum of player cash, merchant cash, escrow, lender "
          "capital and reserved customer budgets is unchanged. Across a simulated week, the preview reports the "
          "aggregate cash and goods before and after each day and flags any drift. Drift is possible only through "
          "explicit sinks and faucets: daily lease payments, loan fees, imported goods and job wages. The preview "
          "records these separately so that a change in total money supply can be attributed rather than merely "
          "observed."),
    ("p", "The week simulation also validated the insolvency loop. With no player intervention, the timber yard's "
          "cash declines by ninety dollars per day and eventually crosses the arrears threshold, at which point the "
          "shop closes and its quotes become unavailable. The workshop continues to craft while it has timber, then "
          "idles. The market continues to buy furniture until its furniture storage fills. These outcomes are "
          "intended: an untended island becomes a set of constrained suppliers, which gives the player a reason to "
          "intervene rather than a treadmill that runs without them."),
    ("p", "The credit model was validated for the properties it claims and no others. Fees are fixed, not "
          "compounded; a late fee is applied once; the lender cannot lend more than it holds; and the sum of principal "
          "and fee is conserved between borrower and lender, with the fee treated as a sink. The model does not claim "
          "to be a realistic credit market, and the paper does not present it as one."),
    ("h2", "10.5 Usability observations"),
    ("p", "The browser walkthrough produced three usability findings that were fixed. The first was that the reset "
          "action, once implemented only inside a settings submenu, was effectively undiscoverable to a player who "
          "wanted a fresh start; it is now offered at the welcome screen, in the market drawer and in settings. The "
          "second was that a merchant interaction originally produced conversational text without a clear trade "
          "action; the dialogue now presents explicit buy and sell choices with prices and limits. The third was that "
          "the objective panel could obscure the character on small viewports; it now collapses and remembers its "
          "state."),
    ("p", "These findings are qualitative, based on a small number of sessions, and should be read as design "
          "evidence rather than as a controlled usability study. They are reported because they changed the "
          "implementation, and because they illustrate that the interface, not the chain, is usually the limiting "
          "factor for a player's first minute."),
    ("f", "island-exchange-live.png", "Figure 5 The live exchange panel on desktop. Stock, target, cash, capacity and the reason for each quote are visible before a trade is confirmed.", 6.0),
    ("h2", "10.6 Security and integrity checks"),
    ("p", "Security verification covered the paths that the architecture relies on. Authentication tests confirm that "
          "requests without a token are rejected, that a token for one user cannot read another user's snapshot, and "
          "that the service-role commit function is not executable by an ordinary role. Command tests confirm that a "
          "replayed command identifier produces a conflict rather than a second economic effect. Settlement tests "
          "confirm that a duplicate revision returns false, that a wallet bound to one world cannot appear in "
          "another, and that a negative delta larger than the balance panics rather than wrapping. Wallet tests "
          "confirm that an expired or reused nonce is rejected and that a signature from a different address fails "
          "recovery."),
    ("p", "The residual risks are those stated in Table 11: a compromised server can forge balances, and a malicious "
          "operator can misrepresent a receipt. Both follow from custody. The project mitigates them by disclosure, "
          "by public revision and licence views, and by refusing to display a receipt that was not read back from a "
          "confirmed transaction. It does not claim to eliminate them."),
    ("f", "merchant-jobs-live.png", "Figure 6 Merchant and job interaction in the live build. Orders show the delivery location, reward and vacancy condition before acceptance.", 6.0),
    ("h2", "10.7 Threats to validity"),
    ("p", "The performance figures come from a single deployment region and a small number of sessions, so they "
          "describe an order of magnitude rather than a distribution. The economic validation uses a deterministic "
          "simulation with scripted player absence, not a population of real players, so it cannot predict market "
          "behaviour under varied human strategies. The usability findings are qualitative. The chain evidence is "
          "from testnet, where finality and cost characteristics differ from mainnet. These limits are stated so that "
          "the claims are not read more broadly than the evidence supports."),

    ("h1", "11 Discussion"),
    ("h2", "11.1 Custody is the price of invisibility"),
    ("p", "The project's most consequential choice is to hold keys on the server. It buys a one-click entry, a "
          "silent settlement path and an interface without transaction prompts. It costs a trust assumption that no "
          "amount of good engineering removes: the operator can move the assets. A non-custodial design would invert "
          "the trade, giving the player genuine control at the cost of seed phrases, gas and confirmations, and would "
          "almost certainly reduce the number of players who reach the first trade. The paper's position is that both "
          "designs are legitimate, but they are different products, and a paper should say which one it built."),
    ("p", "A middle path exists and is left as future work: derive keys per session with a passkey-backed enclave, "
          "or issue per-player scoped controller keys through a threshold scheme so that settlement requires two "
          "parties. Such a design would preserve silent play for the common case while removing unilateral operator "
          "control. It is a research and operational project in its own right, not a configuration change."),
    ("h2", "11.2 Settle the net, not the event"),
    ("p", "Netted checkpoints were chosen for size, but they turned out to have a second benefit: idempotency became "
          "structural rather than procedural. A payload that describes absolute target balances for a revision can "
          "be retried safely; a payload that describes events cannot, because applying it twice mints twice. This "
          "suggests a general principle for game settlement: the contract should receive state, not history, and the "
          "revision should be the identity of that state. History belongs in the database, where it is cheap and "
          "queryable; the chain should record the result."),
    ("p", "The principle has a cost in auditability. A netted payload does not tell a chain observer which player "
          "action produced a delta. The project compensates by storing the transaction history off-chain and by "
          "emitting a checkpoint event with the world and revision, which lets an auditor correlate a checkpoint with "
          "the database row that produced it. A fully on-chain audit would require emitting per-action events, which "
          "would multiply cost without improving settlement correctness."),
    ("h2", "11.3 Determinism as a testing strategy"),
    ("p", "Sharing one deterministic core across browser, server and preview was initially a code-reuse decision. In "
          "practice it became the project's most effective testing strategy. A rule can be exercised in a unit test, "
          "replayed for a simulated week and observed in the browser, and all three executions agree by construction "
          "rather than by careful duplication. Defects that would otherwise appear only under specific timing "
          "conditions, such as a job completing during a day boundary, become ordinary test cases because time is an "
          "input."),
    ("p", "Determinism also constrains design. Any feature that reads wall-clock time, browser storage or network "
          "state inside the core would break it. The team enforced the constraint by review rather than by a lint "
          "rule, which is a weakness: a future contributor could introduce a hidden dependency. A stronger "
          "implementation would isolate the core in a module with an explicit capability object and test that the "
          "module has no imports outside a permitted list."),
    ("h2", "11.4 What would change at scale"),
    ("p", "Three changes would be required to operate this design for many concurrent players. Island ownership "
          "would move to a distributed store with leases, so that any instance could serve any player. Settlement "
          "would become per-world queues processed in parallel, with a monotonic revision allocated by the database "
          "rather than by a single process. The contract would need a controller policy with rotation and, ideally, "
          "per-player authority for transfers. None of these changes alters the core insight; they alter where the "
          "serialisation point lives."),
    ("p", "A fourth change would be economic rather than technical: a shared market would introduce arbitrage "
          "between islands and require cross-world pricing. The current design deliberately avoids that complexity. "
          "If it were added, the netting model would still apply, but the simulation would need to read prices from a "
          "shared service, and the revision guard would need to cover cross-world effects. That is a substantially "
          "harder problem and was excluded from scope for that reason."),
    ("h2", "11.5 Lessons"),
    ("p", "Five lessons generalise beyond this project. First, authoritative does not mean synchronous: a server can "
          "own the truth while the client predicts presentation, provided the two are clearly separated. Second, "
          "idempotency belongs in the data model, not in retry comments; a command identifier and a revision guard "
          "are cheaper than debugging a duplicate sale. Third, an economy needs visible causes; a price without a "
          "reason reads as a bug. Fourth, the first minute of a game is an interface problem, and no amount of "
          "on-chain correctness compensates for a player who cannot find the harvest key. Fifth, blockchain features "
          "should be evaluated by what they remove from the player's path, not by what they add to the architecture "
          "diagram."),

    ("h1", "12 Conclusion and Future Work"),
    ("p", "This paper presented Solomon's Island Market, a browser game in which a deterministic island economy is "
          "the gameplay and item ownership is settled to a NEP-245 contract on the NEAR testnet. The system separates "
          "gameplay truth, persistence and settlement into four tiers, validates every action through a whitelisted "
          "intent surface, commits state atomically with revision guards and durable command identifiers, and "
          "settles net deltas through an ordered outbox. Players reach the island in one click, never manage keys or "
          "pay gas, and can inspect confirmed ownership through public contract views."),
    ("p", "The evaluation supports the functional requirements, reports sixty frames per second with a "
          "sixteen-millisecond ninety-fifth-percentile frame interval, and confirms idempotent settlement, replay "
          "rejection and world-bound wallets through automated tests and a browser walkthrough. The economic model "
          "conserves cash within transactions, attributes money-supply changes to explicit sinks and faucets, and "
          "produces the intended insolvency behaviour in an untended week. The main limitation is custody: the "
          "operator holds the keys, and the contract is controlled by a permissioned account."),
    ("p", "Future work has four directions. The first is to remove unilateral custody through threshold or "
          "passkey-backed signing while preserving silent play. The second is to reconcile external NEP-245 transfers "
          "back into the simulation, which would allow genuine player-to-player gifting without breaking the "
          "authoritative model. The third is a shared cross-island market with a careful treatment of arbitrage and "
          "revision scope. The fourth is a controlled usability study with first-time players, measuring time to "
          "first trade and comprehension of the price-reason strings. Each direction extends the same architectural "
          "commitment: keep interaction fast and local, keep settlement explicit and verifiable, and never let the "
          "ledger dictate the pace of play."),

    ("h1", "References"),
    ("ref", "[1] S. Nakamoto, \"Bitcoin: A Peer-to-Peer Electronic Cash System,\" 2008. [Online]. Available: https://bitcoin.org/bitcoin.pdf"),
    ("ref", "[2] V. Buterin, \"Ethereum White Paper: A Next-Generation Smart Contract and Decentralized Application Platform,\" 2014."),
    ("ref", "[3] G. Wood, \"Ethereum: A Secure Decentralised Generalised Transaction Ledger (Yellow Paper),\" 2014."),
    ("ref", "[4] NEAR Protocol, \"NEP-245: Multi Token Standard,\" NEAR Enhancement Proposals, 2021. [Online]. Available: https://github.com/near/NEPs"),
    ("ref", "[5] NEAR Protocol, \"NEP-171: Non-Fungible Token Standard,\" NEAR Enhancement Proposals, 2020."),
    ("ref", "[6] W. Entriken, A. R. Chiu, et al., \"EIP-4361: Sign-In with Ethereum,\" Ethereum Improvement Proposals, 2021."),
    ("ref", "[7] M. B. K. et al., \"EIP-191: Signed Data Standard,\" Ethereum Improvement Proposals, 2016."),
    ("ref", "[8] R. Bartle, \"Hearts, Clubs, Diamonds, Spades: Players Who Suit MUDs,\" Journal of MUD Research, vol. 1, no. 1, 1996."),
    ("ref", "[9] R. Hunicke, M. LeBlanc, and R. Zubek, \"MDA: A Formal Approach to Game Design and Game Research,\" in Proc. AAAI Workshop on Challenges in Game AI, 2004."),
    ("ref", "[10] E. Castronova, \"Virtual Worlds: A First-Hand Account of Market and Society on the Cyberian Frontier,\" CESifo Working Paper No. 618, 2001."),
    ("ref", "[11] V. Lehdonvirta and E. Castronova, Virtual Economies: Design and Analysis. Cambridge, MA: MIT Press, 2014."),
    ("ref", "[12] Y. W. Bernier, \"Latency Compensating Methods in Client/Server In-game Protocol Design and Optimization,\" in Proc. Game Developers Conference, 2001."),
    ("ref", "[13] M. Claypool and K. Claypool, \"Latency and Player Actions in Online Games,\" Communications of the ACM, vol. 49, no. 11, pp. 40-45, 2006."),
    ("ref", "[14] M. Kleppmann, Designing Data-Intensive Applications. Sebastopol, CA: O'Reilly Media, 2017."),
    ("ref", "[15] M. Fowler, Patterns of Enterprise Application Architecture. Boston, MA: Addison-Wesley, 2002."),
    ("ref", "[16] P. Helland, \"Idempotence Is Not a Medical Condition,\" ACM Queue, vol. 10, no. 4, 2012."),
    ("ref", "[17] E. Gamma, R. Helm, R. Johnson, and J. Vlissides, Design Patterns: Elements of Reusable Object-Oriented Software. Addison-Wesley, 1994."),
    ("ref", "[18] J. H. Saltzer and M. D. Schroeder, \"The Protection of Information in Computer Systems,\" Proceedings of the IEEE, vol. 63, no. 9, pp. 1278-1308, 1975."),
    ("ref", "[19] R. T. Fielding, \"Architectural Styles and the Design of Network-based Software Architectures,\" Ph.D. dissertation, University of California, Irvine, 2000."),
    ("ref", "[20] Three.js, \"three.js Documentation,\" 2024. [Online]. Available: https://threejs.org/docs/"),
    ("ref", "[21] NEAR, \"near-sdk Documentation,\" 2024. [Online]. Available: https://docs.near.org/"),
    ("ref", "[22] Supabase, \"Supabase Documentation: Row Level Security and Database Functions,\" 2024. [Online]. Available: https://supabase.com/docs"),
    ("ref", "[23] Ethereum, \"EIP-1193: Ethereum Provider JavaScript API,\" Ethereum Improvement Proposals, 2020."),
    ("ref", "[24] Groq, \"Groq API Documentation,\" 2024. [Online]. Available: https://console.groq.com/docs"),
    ("ref", "[25] Render, \"Render Documentation: Web Services and Health Checks,\" 2024. [Online]. Available: https://render.com/docs"),

    ("h1", "Appendix A. Client-Server API"),
    ("p", "All authenticated routes accept a bearer token. Responses are JSON. Errors use a stable code, a message "
          "and an HTTP status; the client displays the message and never a raw stack trace."),
    ("t", "Table A.1 API endpoints",
     ["Method and path", "Purpose", "Authentication"],
     [["GET /api/config", "Public web configuration, chain switches and wallet enablement", "None"],
      ["GET /api/health", "Liveness and configured services", "None"],
      ["POST /api/session", "Create or load the caller's island; returns snapshot, revision and catch-up notice", "Bearer"],
      ["POST /api/action", "Submit a whitelisted intent with arguments and optional predicted position", "Bearer"],
      ["POST /api/preview", "Advance one island week at 49x and return phase-by-phase results", "Bearer"],
      ["POST /api/sync", "Movement vector and timestamp; returns authoritative position and NPC snapshot", "Bearer"],
      ["GET /api/history", "Confirmed settlement attempts for the caller", "Bearer"],
      ["POST /api/wallet/nonce", "Issue a single-use challenge for wallet sign-in", "None"],
      ["POST /api/wallet/connect", "Verify a personal signature and mint a session token", "None"],
      ["POST /api/reset", "Delete the caller's saved island", "Bearer"]],
     [1.7, 3.35, 1.0]),
    ("p", "Intent payloads share one envelope: `{action, args, px, pz, commandId}`. The action name is matched "
          "against the server's dictionary; `px` and `pz` are optional and used only for distance-sensitive actions; "
          "`commandId` is optional and, when supplied, makes the request idempotent."),

    ("h1", "Appendix B. Database Schema Summary"),
    ("t", "Table B.1 Principal tables",
     ["Table", "Key", "Purpose"],
     [["game_saves", "user_id", "Snapshot JSON, revision, projected chain balances, wallet address, licence state, last wall-clock time"],
      ["game_commands", "(user_id, command_id)", "Durable idempotency record for mutating actions"],
      ["chain_outbox", "(user_id, revision)", "Ordered settlement payload, status, attempt count, transaction hash, error"],
      ["player_profiles", "user_id", "Denormalised display name, cash, net worth and last activity"],
      ["game_transactions", "(user_id, seq)", "Append-only economic history written by the save trigger"],
      ["market_history", "(user_id, sampled_at)", "Price samples for charts and analysis"],
      ["economic_events", "(user_id, seq)", "Closure, reopening, festival and project events"]],
     [1.45, 1.75, 2.85]),
    ("p", "The commit function is executable only by the service role and is declared with invoker security so that "
          "row-level security applies to its statements. It writes the save, the command record and the outbox row in "
          "one transaction, then lets a trigger normalise history. Reads are permitted only for rows whose user "
          "identifier equals the authenticated subject."),

    ("h1", "Appendix C. Configuration Reference"),
    ("t", "Table C.1 Environment variables",
     ["Variable", "Required", "Effect"],
     [["SUPABASE_URL", "Production", "Auth and database endpoint"],
      ["SUPABASE_PUBLISHABLE_KEY", "Production", "Client and server read access"],
      ["SUPABASE_SERVICE_ROLE_KEY", "Production", "Commit function and administrative auth"],
      ["CHAIN_ENABLED", "No", "Enables settlement; local mode never emits receipts"],
      ["NEAR_NETWORK", "When chain enabled", "Must be testnet; other values are rejected"],
      ["NEAR_RPC_URL", "No", "Primary RPC endpoint"],
      ["NEAR_QUICKNODE_URL", "No", "Fallback RPC endpoint"],
      ["ECONOMY_CONTRACT_ID", "When chain enabled", "NEP-245 contract account"],
      ["ECONOMY_CONTROLLER_ID", "When chain enabled", "Permissioned settlement account"],
      ["WALLET_MASTER_KEY", "When chain enabled", "HMAC secret for deterministic wallet derivation"],
      ["GUEST_QUOTA_PER_DAY", "No", "Guest session creation budget"],
      ["GROQ_API_KEY", "No", "Enables model-backed merchant dialogue"],
      ["RESEND_API_KEY", "No", "Enables email magic links"]],
     [2.15, 1.15, 2.75]),
    ("p", "Startup validates the combination rather than individual values. Enabling the chain without a contract, a "
          "controller or a master key fails immediately with a named error, as does enabling settlement against a "
          "network other than testnet. This prevents the most damaging misconfiguration, a production-looking "
          "deployment that silently records no ownership."),
]

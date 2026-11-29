import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures")
os.makedirs(OUT, exist_ok=True)

INK = "#1f2933"
TEAL = "#2f6f73"
TEAL_L = "#dceceb"
AMBER = "#b7791f"
AMBER_L = "#fbf0d9"
SLATE = "#5b6770"
SLATE_L = "#eef1f3"


def box(ax, x, y, w, h, fc, ec):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.008,rounding_size=0.02",
                                linewidth=1.1, edgecolor=ec, facecolor=fc))


def arrow(ax, x1, y1, x2, y2, color=SLATE, ls="-"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                                 mutation_scale=11, linewidth=1.15, color=color,
                                 linestyle=ls, shrinkA=1, shrinkB=1))


def fig_architecture():
    fig, ax = plt.subplots(figsize=(9.2, 5.4), dpi=300)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    bands = [
        (0.815, "Presentation tier  ·  browser",
         "Three.js island renderer  ·  HUD and objectives  ·  phone OS (map, business, jobs, regulars, town)\n"
         "locally predicted player position  ·  interpolated NPC presentation  ·  queued intents",
         TEAL_L, TEAL),
        (0.585, "Application tier  ·  Node.js 22, single process",
         "HTTP API  ·  token verification (Supabase · guest · wallet session)  ·  per-island serial queues\n"
         "world registry with a 20-island cap  ·  fixed 0.1 s simulation  ·  offline catch-up  ·  autosave\n"
         "whitelisted intents  ·  distance and funds validation  ·  settlement worker  ·  optional merchant agent",
         AMBER_L, AMBER),
        (0.355, "Persistence tier  ·  Supabase Postgres (SQLite in local development)",
         "game_saves (snapshot + revision)  ·  chain_outbox (ordered queue)  ·  game_commands (idempotency)\n"
         "player_profiles / game_transactions / market_history / economic_events\n"
         "row-level security: authenticated users read only their own rows",
         SLATE_L, SLATE),
        (0.125, "Settlement tier  ·  NEAR testnet, permissioned economy contract",
         "settle_world(world_id, revision, changes, licence_owner)  ·  eight NEP-245 token classes\n"
         "world-bound wallet identities  ·  revision replay guard  ·  storage refund accounting\n"
         "NEP-245 metadata, balance, transfer and transfer-call methods",
         TEAL_L, TEAL),
    ]
    h = 0.165
    for y, title, body, fc, ec in bands:
        box(ax, 0.03, y, 0.94, h, fc, ec)
        ax.text(0.045, y + h - 0.026, title, fontsize=7.8, color=ec, fontweight="bold", va="center")
        ax.text(0.5, y + 0.052, body, ha="center", va="center", fontsize=7.6, color=INK, linespacing=1.45)

    arrow(ax, 0.5, 0.815, 0.5, 0.752, TEAL)
    ax.text(0.515, 0.7835, "authenticated intents and movement  ·  authoritative snapshots",
            fontsize=6.9, color=TEAL, va="center", style="italic")
    arrow(ax, 0.5, 0.585, 0.5, 0.522, AMBER)
    ax.text(0.515, 0.5535, "commit_game(): snapshot, revision and outbox in one transaction",
            fontsize=6.9, color=AMBER, va="center", style="italic")
    arrow(ax, 0.5, 0.355, 0.5, 0.292, SLATE)
    ax.text(0.515, 0.3235, "ordered worker drains the outbox", fontsize=6.9, color=SLATE,
            va="center", style="italic")
    arrow(ax, 0.80, 0.29, 0.80, 0.355, TEAL, ls="--")

    ax.text(0.5, 0.072, "The snapshot is the source of gameplay truth; NEP-245 balances are the durable record of ownership.",
            ha="center", fontsize=7.4, color=SLATE, style="italic")
    fig.savefig(os.path.join(OUT, "architecture.png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fig_lifecycle():
    fig, ax = plt.subplots(figsize=(9.4, 3.2), dpi=300)
    ax.set_xlim(-0.01, 1.01); ax.set_ylim(0, 1); ax.axis("off")
    stages = [
        ("1", "Input", "F / G or click\ndead-reckoned\nmovement"),
        ("2", "Intent", "POST /api/action\nname · args\npredicted x, z"),
        ("3", "Validate", "whitelist\ndistance, cash\ninventory, capacity"),
        ("4", "Simulate", "fixed 0.1 s step\neconomy rules\nevery 5 s"),
        ("5", "Commit", "revision guard\ncommand id\nand outbox"),
        ("6", "Settle", "settle_world\nreceipt hash or\npending notice"),
    ]
    n = len(stages)
    w = 0.148
    gap = (0.99 - n * w) / (n - 1)
    for i, (num, title, body) in enumerate(stages):
        x = 0.005 + i * (w + gap)
        fc = TEAL_L if i % 2 == 0 else AMBER_L
        ec = TEAL if i % 2 == 0 else AMBER
        box(ax, x, 0.30, w, 0.46, fc, ec)
        ax.text(x + w / 2, 0.665, title, ha="center", fontsize=9.6, fontweight="bold", color=ec)
        ax.text(x + w / 2, 0.48, body, ha="center", va="center", fontsize=7.1, color=INK, linespacing=1.45)
        ax.text(x + 0.014, 0.325, num, fontsize=7.6, color=ec, fontweight="bold")
        if i < n - 1:
            ax.add_patch(FancyArrowPatch((x + w + 0.002, 0.52), (x + w + gap - 0.002, 0.52),
                                         arrowstyle="-|>", mutation_scale=9, linewidth=1.1,
                                         color=SLATE, shrinkA=0, shrinkB=0))
    ax.text(0.5, 0.165, "The client applies the authoritative result immediately; reconciliation with later snapshots is idempotent.",
            ha="center", fontsize=7.6, color=SLATE)
    ax.text(0.5, 0.085, "A failed commit evicts the in-memory island, so an uncertain state can never be served twice.",
            ha="center", fontsize=7.3, color=SLATE, style="italic")
    fig.savefig(os.path.join(OUT, "lifecycle.png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fig_economy_loop():
    fig, ax = plt.subplots(figsize=(6.4, 5.8), dpi=300)
    ax.set_xlim(-1.22, 1.22); ax.set_ylim(-1.22, 1.22); ax.axis("off")
    nodes = [
        ("Gather", "timber, ore\nand crops", 90),
        ("Craft", "3 timber + $2\n→ 1 furniture", 18),
        ("Sell", "merchant cash\nand capacity", -54),
        ("Invest", "capital, licence\nand recovery", -126),
        ("Prices", "stock and\ndemand quotes", 162),
    ]
    r = 0.84
    rad = 0.225
    for i, (title, sub, ang) in enumerate(nodes):
        a = np.deg2rad(ang)
        x, y = r * np.cos(a), r * np.sin(a)
        ax.add_patch(Circle((x, y), rad, facecolor=TEAL_L if i % 2 == 0 else AMBER_L,
                            edgecolor=TEAL if i % 2 == 0 else AMBER, linewidth=1.3, zorder=2))
        ax.text(x, y + 0.048, title, ha="center", va="center", fontsize=10.2,
                fontweight="bold", color=TEAL if i % 2 == 0 else AMBER, zorder=3)
        ax.text(x, y - 0.062, sub, ha="center", va="center", fontsize=6.9, color=INK,
                zorder=3, linespacing=1.35)
        a2 = np.deg2rad(ang - 28)
        ax.add_patch(FancyArrowPatch((r * np.cos(a2), r * np.sin(a2)),
                                     (r * np.cos(a2 - 0.34), r * np.sin(a2 - 0.34)),
                                     connectionstyle="arc3,rad=-0.2", arrowstyle="-|>",
                                     mutation_scale=12, color=SLATE, linewidth=1.2))
    ax.text(0, 0.05, "The economy\nis the gameplay", ha="center", va="center", fontsize=10.8,
            fontweight="bold", color=INK, linespacing=1.4)
    ax.text(0, -0.115, "every trade moves finite cash", ha="center", fontsize=7.2, color=SLATE, style="italic")
    fig.savefig(os.path.join(OUT, "economy_loop.png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fig_price_curve():
    base = 2000
    target = 20
    ratio = np.linspace(0, 2.0, 400)
    scarcity = np.clip((target - ratio * target) / target, -1, 1)
    mult = np.clip(1 + scarcity * 0.35, 0.65, 1.55)
    price = np.round(base * mult / 25) * 25 / 100
    fig, ax = plt.subplots(figsize=(6.8, 3.9), dpi=300)
    ax.plot(ratio, price, color=TEAL, linewidth=2.0)
    ax.fill_between(ratio, price, 0, color=TEAL_L, alpha=0.85)
    ax.axvline(1.0, color=SLATE, linestyle=":", linewidth=1)
    ax.text(1.02, price.max() * 0.96, "stock = target", fontsize=7.5, color=SLATE)
    ax.text(0.12, 8, "shortage\npremium", ha="center", fontsize=7.4, color=SLATE, style="italic")
    ax.text(1.72, 8, "surplus\ndiscount", ha="center", fontsize=7.4, color=SLATE, style="italic")
    ax.set_xlabel("merchant stock ÷ target stock", fontsize=8.5)
    ax.set_ylabel("quoted timber price ($)", fontsize=8.5)
    ax.set_title("Quote response to inventory (base $20.00, target 20 units, demand = 0)", fontsize=8.6, color=INK)
    ax.tick_params(labelsize=7.5)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color="#e6e9ec", linewidth=0.7)
    ax.set_axisbelow(True)
    fig.savefig(os.path.join(OUT, "price_curve.png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    fig_architecture()
    fig_lifecycle()
    fig_economy_loop()
    fig_price_curve()
    print("figures written to", OUT)

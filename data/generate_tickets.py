"""
Synthetic raw data generator for the Enterprise Customer Support Ticket NLP
Triage Engine.

Produces thousands of free-text support tickets spanning several triage
categories and deliberately corrupts them with the kinds of production text
anomalies a real support-mailbox ingestion job actually sees, so downstream
students must build a real cleaning/tokenizing pipeline instead of training
a classifier directly on pristine text:

    1. HTML/markup noise      -> tickets pasted from webmail/rich-text clients
                                  ("<br>", "<div>", "&nbsp;", stray tags)
    2. Typos & keyboard noise -> dropped/doubled/adjacent-key letters, missing
                                  spaces, ALL-CAPS shouting, excess punctuation
    3. Boilerplate/signatures -> "Sent from my iPhone", ticket-system footers,
                                  quoted reply chains ("On Mon, ... wrote:")
    4. Language shifts        -> a minority of tickets (more common in later,
                                  more recent rows) contain Spanish/French
                                  phrases mixed into the English body, mirroring
                                  a support queue that is gradually onboarding
                                  non-English-speaking regions -- a genuine
                                  vocabulary-drift signal for Evidently AI.

Usage:
    python data/generate_tickets.py
    python data/generate_tickets.py --n-rows 8000 --seed 7
"""

from __future__ import annotations

import argparse
import random
import string
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

# --------------------------------------------------------------------------- #
# Category definitions
# --------------------------------------------------------------------------- #

CATEGORIES = [
    "Fraud Alert",
    "Billing Dispute",
    "Account Lockout",
    "General Feedback",
    "Technical Support",
    "Shipping Delay",
]

# Relative base frequency of each category in the queue (fraud is rare but
# high-stakes, general feedback and billing dominate volume -- mirrors a
# real enterprise ticket mix).
CATEGORY_WEIGHTS = {
    "Fraud Alert": 0.08,
    "Billing Dispute": 0.24,
    "Account Lockout": 0.20,
    "General Feedback": 0.18,
    "Technical Support": 0.20,
    "Shipping Delay": 0.10,
}

CHANNELS = ["email", "web_form", "mobile_app", "chat_transcript"]
CHANNEL_WEIGHTS = [0.45, 0.30, 0.15, 0.10]

PRIORITY_BY_CATEGORY = {
    "Fraud Alert": ["CRITICAL", "HIGH"],
    "Billing Dispute": ["HIGH", "MEDIUM"],
    "Account Lockout": ["HIGH", "MEDIUM"],
    "General Feedback": ["LOW", "MEDIUM"],
    "Technical Support": ["MEDIUM", "HIGH"],
    "Shipping Delay": ["MEDIUM", "LOW"],
}


@dataclass
class TicketTemplateBank:
    category: str
    openers: list[str]
    bodies: list[str]
    closers: list[str]


# --------------------------------------------------------------------------- #
# Content banks -- realistic, deliberately imperfect customer phrasing
# --------------------------------------------------------------------------- #

CUSTOMER_NAMES = [
    "Priya Sharma", "John Okafor", "Maria Gonzalez", "Wei Chen", "Fatima Al-Sayed",
    "Liam O'Brien", "Aiko Tanaka", "Carlos Mendes", "Grace Kim", "Noah Petersen",
    "Sofia Rossi", "Ahmed Hassan", "Emma Dubois", "Ravi Patel", "Olga Ivanova",
]

PRODUCTS = ["Premium Plan", "Business Suite", "Starter Tier", "Pro Dashboard", "Enterprise Bundle"]

TEMPLATES: dict[str, TicketTemplateBank] = {
    "Fraud Alert": TicketTemplateBank(
        category="Fraud Alert",
        openers=[
            "I just got an alert about a charge I DID NOT make on my account.",
            "URGENT!! Someone logged into my account from a location I dont recognize.",
            "My card was charged twice by someone who is not me, this looks like fraud.",
            "I think my account has been hacked, there are transactions I never authorized.",
        ],
        bodies=[
            "There is a charge of ${amt} from {merchant} that I never approved. Please freeze my account immediately.",
            "I recieved a text saying my password was changed but I never changed it myself.",
            "Someone used my saved payment method to buy something in another country, this is definately not me.",
            "Can you please investigate this transaction right away, I am worried about identity theft.",
            "My login history shows an IP address from overseas, I have never traveled there.",
        ],
        closers=[
            "Please escalate this to your fraud team ASAP.",
            "I need this resolved before more damage is done.",
            "Waiting for an urgent response, this cant wait.",
        ],
    ),
    "Billing Dispute": TicketTemplateBank(
        category="Billing Dispute",
        openers=[
            "I was charged the wrong amount on my last invoice.",
            "Why does my bill show two charges for the same {plan}?",
            "I cancelled my subscription last month but got billed again.",
            "The invoice total doesnt match what I agreed to when I signed up.",
        ],
        bodies=[
            "My statement shows ${amt} but I was quoted ${amt2} when I upgraded to the {plan}.",
            "I have been double billed for {plan} for the past 2 months, please refund the difference.",
            "There is a mystery fee labeled 'service charge' that was never explained to me.",
            "I requested a downgrade weeks ago and I am still being charged the higher tier price.",
            "Can someone explain these line items, the pricing page doesnt match my invoice at all.",
        ],
        closers=[
            "Please issue a refund or credit to my account.",
            "I would like a corrected invoice sent to my email.",
            "This needs to be fixed before my next billing cycle.",
        ],
    ),
    "Account Lockout": TicketTemplateBank(
        category="Account Lockout",
        openers=[
            "I cant log in to my account no matter what I try.",
            "It keeps saying 'incorrect password' but I know I typed it right.",
            "My account got locked after too many login attempts.",
            "I reset my password but the reset link is not working.",
        ],
        bodies=[
            "I have tried resetting my password 3 times and the email never arrives.",
            "Two factor authentication is asking for a code but I switched phones and lost access to it.",
            "The app just says 'account temporarily disabled' with no explanation at all.",
            "I updated my email address and now I cant get back into my account with the old one.",
            "Every time I try to log in it redirects me back to the login page with no error message.",
        ],
        closers=[
            "Please help me regain access as soon as possible.",
            "I have important work saved in this account and need to get back in.",
            "Let me know what verification info you need from me.",
        ],
    ),
    "General Feedback": TicketTemplateBank(
        category="General Feedback",
        openers=[
            "Just wanted to share some thoughts about the new dashboard update.",
            "Overall I really like the product but have a few suggestions.",
            "The support team was great last week, wanted to say thanks.",
            "I think the mobile app could use a few improvements.",
        ],
        bodies=[
            "The new {plan} layout is much cleaner, nice work on the redesign.",
            "It would be great if you added a dark mode option to the dashboard.",
            "Loading times have improved a lot since the last update, appreciate it.",
            "The onboarding tutorial was a bit confusing for new users, maybe simplify it.",
            "I love the product overall but export to CSV feature is missing some columns.",
        ],
        closers=[
            "Keep up the good work!",
            "Just some feedback, no urgent issue here.",
            "Thanks for reading, hope this helps improve things.",
        ],
    ),
    "Technical Support": TicketTemplateBank(
        category="Technical Support",
        openers=[
            "The app keeps crashing every time I try to open reports.",
            "I am getting a 500 error when I try to export my data.",
            "The sync feature between devices has stopped working.",
            "Getting an error code E-4021 when uploading files.",
        ],
        bodies=[
            "This happens on both Chrome and Firefox, cleared cache but still broken.",
            "The upload bar freezes at 80 percent and then the page just refreshes.",
            "Integration with our CRM stopped pulling new leads since yesterday.",
            "API requests are returning timeout errors intermittently since the last release.",
            "The dashboard graphs show 'no data' even though I know there is data for this period.",
        ],
        closers=[
            "Can someone from engineering take a look at this?",
            "Happy to share screenshots or logs if that helps.",
            "This is blocking our team from finishing our report today.",
        ],
    ),
    "Shipping Delay": TicketTemplateBank(
        category="Shipping Delay",
        openers=[
            "My order was supposed to arrive last week and still hasnt shown up.",
            "The tracking number you gave me shows no updates for 5 days.",
            "I paid for expedited shipping but its taking just as long as standard.",
            "The package status says 'delivered' but I never received anything.",
        ],
        bodies=[
            "Order #{order} was placed on {date} and the estimate said it would arrive by now.",
            "Tracking hasnt updated since it left the warehouse, is it lost?",
            "I paid extra for 2 day shipping and its been over a week already.",
            "Neighbors havent seen it either, might have been misdelivered to the wrong address.",
        ],
        closers=[
            "Please look into where my package actually is.",
            "I would like a refund of the shipping fee at minimum.",
            "Let me know if I need to file a lost package claim.",
        ],
    ),
}

# Spanish/French phrases mixed into a minority of tickets to simulate the
# support queue gradually onboarding non-English-speaking regions over time.
MULTILINGUAL_SNIPPETS = [
    "Por favor ayuda lo antes posible, es urgente.",
    "No puedo acceder a mi cuenta, necesito ayuda.",
    "Merci de bien vouloir traiter ma demande rapidement.",
    "Je n'ai pas recu de reponse depuis plusieurs jours.",
    "Gracias de antemano por su ayuda con este problema.",
    "C'est la deuxieme fois que ce probleme se produit.",
]

BOILERPLATE_FOOTERS = [
    "\n\nSent from my iPhone",
    "\n\nSent from Yahoo Mail on Android",
    "\n\n--\nThis message and any attachments are confidential.",
    "\n\nGet Outlook for iOS",
    "\n\nOn {date}, Support Team <support@company.com> wrote:\n> Thank you for contacting us.\n> Please allow 24-48 hours for a response.",
    "\n\n[Ticket #{ticket_ref} auto-generated by HelpDeskPro v4.2]",
]

HTML_WRAP_TEMPLATES = [
    "<div>{text}</div>",
    "<p>{text}</p><br>",
    "<span style=\"font-size:12px\">{text}</span>&nbsp;",
    "{text}<br><br>&nbsp;",
    "<div class=\"email-body\"><p>{text}</p></div>",
]

MERCHANTS = ["QuickMart Online", "TechGadgets Co", "StreamFlix", "CloudStore", "FastFuel Gas"]

KEYBOARD_ADJACENTS = {
    "a": "sq", "s": "ad", "d": "sf", "e": "wr", "r": "et",
    "t": "ry", "i": "uo", "o": "ip", "n": "bm", "m": "nk",
    "u": "yi", "l": "ko", "c": "xv", "h": "gj",
}


# --------------------------------------------------------------------------- #
# Text noise injection
# --------------------------------------------------------------------------- #

def _apply_typos(text: str, rng: random.Random, typo_rate: float) -> str:
    chars = list(text)
    i = 0
    while i < len(chars):
        if chars[i].isalpha() and rng.random() < typo_rate:
            kind = rng.choice(["drop", "double", "swap_adjacent", "adjacent_key"])
            lower = chars[i].lower()
            if kind == "drop":
                chars[i] = ""
            elif kind == "double":
                chars[i] = chars[i] * 2
            elif kind == "swap_adjacent" and i + 1 < len(chars):
                chars[i], chars[i + 1] = chars[i + 1], chars[i]
            elif kind == "adjacent_key" and lower in KEYBOARD_ADJACENTS:
                chars[i] = rng.choice(KEYBOARD_ADJACENTS[lower])
        i += 1
    return "".join(chars)


def _drop_random_spaces(text: str, rng: random.Random, rate: float) -> str:
    out = []
    for ch in text:
        if ch == " " and rng.random() < rate:
            continue
        out.append(ch)
    return "".join(out)


def _shout_case(text: str, rng: random.Random) -> str:
    words = text.split(" ")
    n_shout = max(1, int(len(words) * 0.15))
    idxs = rng.sample(range(len(words)), min(n_shout, len(words)))
    for i in idxs:
        words[i] = words[i].upper()
    return " ".join(words)


def _excess_punctuation(text: str, rng: random.Random) -> str:
    if text.endswith("."):
        return text[:-1] + rng.choice(["!!", "!!!", "...", "?!"])
    return text + rng.choice(["!!", "!!!", "...", "?!"])


def _wrap_html_noise(text: str, rng: random.Random) -> str:
    template = rng.choice(HTML_WRAP_TEMPLATES)
    return template.format(text=text)


def _append_boilerplate(text: str, rng: random.Random, ticket_ref: str, date_str: str) -> str:
    footer = rng.choice(BOILERPLATE_FOOTERS)
    return text + footer.format(ticket_ref=ticket_ref, date=date_str)


def _inject_multilingual(text: str, rng: random.Random) -> str:
    snippet = rng.choice(MULTILINGUAL_SNIPPETS)
    return f"{text} {snippet}"


# --------------------------------------------------------------------------- #
# Ticket assembly
# --------------------------------------------------------------------------- #

def _fill_placeholders(text: str, rng: random.Random) -> str:
    return text.format(
        amt=f"{rng.uniform(9.99, 499.99):.2f}",
        amt2=f"{rng.uniform(9.99, 499.99):.2f}",
        plan=rng.choice(PRODUCTS),
        merchant=rng.choice(MERCHANTS),
        order=rng.randint(100000, 999999),
        date=(datetime(2023, 1, 1) + timedelta(days=rng.randint(0, 900))).strftime("%b %d, %Y"),
    )


def _build_ticket_body(category: str, rng: random.Random) -> str:
    bank = TEMPLATES[category]
    opener = rng.choice(bank.openers)
    body_sentences = rng.sample(bank.bodies, k=min(2, len(bank.bodies)))
    closer = rng.choice(bank.closers)

    parts = [opener] + body_sentences + [closer]
    text = " ".join(_fill_placeholders(p, rng) for p in parts)
    return text


def _random_ticket_id(rng: random.Random, index: int) -> str:
    suffix = "".join(rng.choices(string.ascii_uppercase + string.digits, k=6))
    return f"TCK-{index:06d}-{suffix}"


def generate_dataset(n_rows: int, seed: int, start_date: str) -> pd.DataFrame:
    rng = random.Random(seed)
    np_rng = np.random.default_rng(seed)

    categories = list(CATEGORY_WEIGHTS.keys())
    weights = list(CATEGORY_WEIGHTS.values())

    start = datetime.fromisoformat(start_date)
    span_days = int(n_rows / 6) + 30  # roughly a few tickets per day over the whole span

    rows = []
    for i in range(n_rows):
        category = rng.choices(categories, weights=weights, k=1)[0]
        created_at = start + timedelta(
            days=int(np_rng.uniform(0, span_days)),
            hours=int(np_rng.uniform(0, 24)),
            minutes=int(np_rng.uniform(0, 60)),
        )
        # Language shift over time: multilingual mixing probability rises
        # across the simulated date range, mirroring gradual expansion into
        # non-English-speaking regions.
        time_frac = (created_at - start).days / max(span_days, 1)
        multilingual_prob = 0.03 + 0.22 * time_frac

        raw_text = _build_ticket_body(category, rng)

        if rng.random() < multilingual_prob:
            raw_text = _inject_multilingual(raw_text, rng)
        if rng.random() < 0.55:
            raw_text = _apply_typos(raw_text, rng, typo_rate=rng.uniform(0.01, 0.06))
        if rng.random() < 0.25:
            raw_text = _drop_random_spaces(raw_text, rng, rate=rng.uniform(0.02, 0.05))
        if rng.random() < 0.30:
            raw_text = _shout_case(raw_text, rng)
        if rng.random() < 0.35:
            raw_text = _excess_punctuation(raw_text, rng)

        ticket_id = _random_ticket_id(rng, i)
        if rng.random() < 0.60:
            raw_text = _append_boilerplate(raw_text, rng, ticket_id, created_at.strftime("%b %d, %Y"))
        if rng.random() < 0.40:
            raw_text = _wrap_html_noise(raw_text, rng)

        rows.append({
            "ticket_id": ticket_id,
            "created_at": created_at,
            "customer_name": rng.choice(CUSTOMER_NAMES),
            "channel": rng.choices(CHANNELS, weights=CHANNEL_WEIGHTS, k=1)[0],
            "priority": rng.choice(PRIORITY_BY_CATEGORY[category]),
            "raw_text": raw_text,
            "category": category,
        })

    df = pd.DataFrame(rows).sort_values("created_at").reset_index(drop=True)
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n-rows", type=int, default=5500)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--start-date", default="2023-01-01")
    parser.add_argument("--output-dir", default=str(Path(__file__).resolve().parent / "raw"))
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    df = generate_dataset(n_rows=args.n_rows, seed=args.seed, start_date=args.start_date)

    output_path = output_dir / "support_tickets_raw.csv"
    df.to_csv(output_path, index=False)

    print("=" * 72)
    print("SYNTHETIC SUPPORT TICKET GENERATION COMPLETE")
    print("=" * 72)
    print(f"Rows generated       : {len(df)}")
    print(f"Category distribution:")
    for cat, count in df["category"].value_counts().items():
        print(f"    {cat:<20} {count:>5}  ({100 * count / len(df):.1f}%)")
    print(f"Date range           : {df['created_at'].min()} -> {df['created_at'].max()}")
    print(f"Raw dataset written to: {output_path}")
    print("=" * 72)


if __name__ == "__main__":
    main()

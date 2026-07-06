"""Inspiration library — vow traditions, structural templates, quotes, prompts.

All generic and non-personal, so this is the one place the studio can use the
NON-PII cloud route (via vows.refine_style_guide / suggest_from_template). The
baseline below is hand-authored and checked; a background authoring+verification
workflow can drop `library_generated.py` beside this file to widen the breadth
(more faiths, more quotes) — its entries are merged in, de-duplicated by id/text.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Traditions — accurate, respectful, and honest about where personally-written
# vows are and aren't customary.
# ---------------------------------------------------------------------------
BASELINE_TRADITIONS: list[dict] = [
    {
        "id": "secular",
        "name": "Secular / non-religious",
        "kind": "secular",
        "blurb": "The most common modern style: personal, no deity, spoken from you to your partner. Total freedom of form, which is exactly why a clear structure helps.",
        "structure": ["Address your partner", "A story of who you are together", "What you love / admire", "Your promises", "A closing line"],
        "example": "I promise to keep choosing you — on the easy days and the ones where the risotto burns. I'll make the tea when the news is bad, argue about documentaries forever, and never once pretend I'd rather be anywhere else. You're my favourite plan. I'm all in.",
        "dos": ["Ground it in real, specific moments", "Include 2-3 concrete promises", "Keep it to 1-2 minutes spoken"],
        "donts": ["Don't stack clichés", "Don't try to say everything — pick a few true things"],
        "note": "Illustrative example. Anything goes; balance length with your partner beforehand.",
    },
    {
        "id": "civil",
        "name": "Civil / registry office",
        "kind": "civil",
        "blurb": "A legal marriage before a registrar (or civil celebrant). There is a required declaratory and contracting form of words; many jurisdictions let you add short personal vows around it.",
        "structure": ["Declaration (no legal impediment)", "Contracting words", "Optional personal vows / ring words"],
        "example": "I do solemnly declare that I know not of any lawful impediment why I may not be joined in matrimony to you. I call upon these persons here present to witness that I take you to be my lawful wedded partner.",
        "dos": ["Check what personal wording your registrar permits", "Keep additions short"],
        "donts": ["Don't assume you can change the legally-required lines"],
        "note": "The declaratory/contracting wording shown is the traditional England & Wales civil form; exact required words vary by country — confirm with your registrar.",
    },
    {
        "id": "humanist",
        "name": "Humanist",
        "kind": "secular",
        "blurb": "A celebrant-led, values-based ceremony with no religious content. Vows tend to centre shared values and the life you're choosing to build.",
        "structure": ["A statement of shared values", "Recognition of the other person", "Mutual promises", "A commitment for the future"],
        "example": "I choose you freely and for who you are. I promise to be honest, to be kind when it's hard, and to build a life with you that we're both proud of — not perfect, but ours.",
        "dos": ["Lean on values and choices", "Make it mutual"],
        "donts": ["Don't feel you need grand language — plain is powerful"],
        "note": "Illustrative example; humanist celebrants will help you shape your own.",
    },
    {
        "id": "christian-protestant",
        "name": "Christian (Protestant)",
        "kind": "faith",
        "blurb": "Rooted in the Book of Common Prayer. The classic 'to have and to hold' vow is one of the most recognisable in the English language; many couples keep it and add a personal line.",
        "structure": ["Declaration of intent ('I will')", "The vow ('to have and to hold…')", "Ring exchange ('with this ring I thee wed')"],
        "example": "I take thee to be my wedded wife/husband, to have and to hold from this day forward, for better for worse, for richer for poorer, in sickness and in health, to love and to cherish, till death us do part.",
        "dos": ["You may keep the traditional words verbatim", "Add a personal sentence if your officiant allows"],
        "donts": ["Don't mix denominations' wording without asking your minister"],
        "note": "The quoted vow is the traditional Book of Common Prayer text (public domain).",
    },
    {
        "id": "catholic",
        "name": "Roman Catholic",
        "kind": "faith",
        "blurb": "In the Catholic Rite of Marriage the vows are a fixed form of consent — couples generally do not write their own. Personal sentiment lives in the readings and speeches, not the vows.",
        "structure": ["Statement of intentions", "Exchange of consent (the vow)", "Blessing and exchange of rings"],
        "example": "I, N., take you, N., to be my wife/husband. I promise to be true to you in good times and in bad, in sickness and in health, to love you and to honour you all the days of my life.",
        "dos": ["Learn the consent form with your priest", "Pour personal detail into readings and toasts"],
        "donts": ["Don't plan bespoke vows without confirming — most parishes require the set form"],
        "note": "The consent shown is the approved English text; personally-written vows are typically not permitted in the Catholic rite. Confirm with your celebrant.",
    },
    {
        "id": "jewish",
        "name": "Jewish",
        "kind": "faith",
        "blurb": "The core is the ring declaration under the chuppah and the ketubah (marriage contract), followed by the Sheva Brachot (seven blessings). Personal vows are a modern, optional addition.",
        "structure": ["Betrothal blessings", "Ring declaration ('Harei at mekudeshet li…')", "Reading of the ketubah", "Sheva Brachot (seven blessings)"],
        "example": "Harei at mekudeshet li b'taba'at zo k'dat Moshe v'Yisrael — 'Behold, you are consecrated to me with this ring according to the law of Moses and Israel.'",
        "dos": ["Consider a line from Song of Songs ('Ani l'dodi v'dodi li')", "Honour the ketubah's role"],
        "donts": ["Don't assume personal vows replace the traditional declaration — they usually accompany it"],
        "note": "Practice varies widely across Orthodox, Conservative, Reform and secular ceremonies — plan with your rabbi.",
    },
    {
        "id": "hindu",
        "name": "Hindu (Saptapadi)",
        "kind": "faith",
        "blurb": "The binding moment is the Saptapadi — seven steps around the sacred fire (Agni), each step a shared vow for the marriage: nourishment, strength, prosperity, happiness, family, seasons, and lifelong friendship.",
        "structure": ["Kanyadaan / giving away", "Mangal Phera (circling the fire)", "Saptapadi (seven steps / seven vows)", "Mangalsutra & sindoor"],
        "example": "With the seventh step, we become companions and friends for life. Let us be devoted to one another, growing together in love, strength, and understanding, as long as we live.",
        "dos": ["Understand what each of the seven steps promises", "Ask your priest which vows are spoken aloud"],
        "donts": ["Don't reduce the seven steps to a slogan — each carries a distinct meaning"],
        "note": "Wording and which vows are recited vary by region, language and family tradition.",
    },
    {
        "id": "quaker",
        "name": "Quaker",
        "kind": "faith",
        "blurb": "A self-uniting marriage: there is no officiant pronouncing you married. In the gathered silence of a meeting, the couple stand and speak a plain, traditional promise to each other.",
        "structure": ["Gathered silence", "The couple rise and speak their promise", "Signing of the Quaker marriage certificate by all present"],
        "example": "In the presence of God and these our friends, I take thee to be my wife/husband, promising with divine assistance to be unto thee a loving and faithful partner so long as we both shall live.",
        "dos": ["Keep it plain and equal", "Embrace the silence"],
        "donts": ["Don't over-produce it — simplicity is the point"],
        "note": "The wording shown is close to the traditional Quaker promise; your meeting will guide the exact form.",
    },
    {
        "id": "handfasting",
        "name": "Pagan / Celtic handfasting",
        "kind": "cultural",
        "blurb": "An ancient binding ritual (the origin of 'tying the knot'): the couple's hands are wrapped with cords or ribbons while they speak oaths, sometimes by the elements — earth, air, fire, water.",
        "structure": ["Statement of intent", "Binding of the hands with cords", "Spoken oaths (often by the elements)", "Optional 'jumping the broom'"],
        "example": "By this cord I am bound to you: in the warmth of fire and the calm of water, in the breath of air and the strength of earth, I give you my hands, my heart, and my trust, for as long as our love shall last.",
        "dos": ["Choose meaningful cords/colours", "Let the binding mirror your words"],
        "donts": ["Don't skip a rehearsal — the hand-tying needs practice"],
        "note": "Modern handfastings draw on Celtic and neo-pagan custom; forms vary widely.",
    },
    {
        "id": "modern-personal",
        "name": "Modern personalized",
        "kind": "modern",
        "blurb": "Story-driven vows built from your own history — inside jokes, specific promises, real moments. Inclusive of every couple. This studio is tuned for exactly this style.",
        "structure": ["Open mid-scene (a real moment)", "Who you are to me", "A hard thing we survived", "Concrete promises", "A short, plain close"],
        "example": "Three years ago we got lost near a lighthouse in the rain and I've been happily going the wrong way with you ever since. I promise to keep the good cereal in the cupboard, to fight fair, and to choose this — you — on purpose, every ordinary day.",
        "dos": ["Use specifics only you two would know", "Read it out loud and time it"],
        "donts": ["Don't outsource your voice — a real detail beats a perfect sentence"],
        "note": "Illustrative example built from sample memories.",
    },
    {
        "id": "renewal",
        "name": "Vow renewal / anniversary",
        "kind": "modern",
        "blurb": "Reaffirming vows after years together. The power comes from proof: you're no longer promising in hope, you're promising from evidence.",
        "structure": ["Look back at the original promise", "What you've actually learned/survived", "What you'd add now", "Renewed promises"],
        "example": "Ten years ago I promised to love you. I didn't know yet about the hospital waiting rooms, the two house moves, the night we laughed until we cried over nothing. I know now. I'd choose all of it again. So here it is, with better information: I'm still all in.",
        "dos": ["Reference specific years/events", "Name what surprised you"],
        "donts": ["Don't just repeat the original vows — show the mileage"],
        "note": "Illustrative example.",
    },
]

# ---------------------------------------------------------------------------
# Templates — reusable structural skeletons (no couple attached).
# ---------------------------------------------------------------------------
BASELINE_TEMPLATES: list[dict] = [
    {
        "id": "classic-balanced",
        "name": "Classic & balanced",
        "best_for": "A safe, timeless shape that works for any couple.",
        "length_words": 180,
        "sections": [
            {"title": "Address", "guidance": "Say their name and one true thing.", "example_line": "[Name], from the day we [specific first memory]…"},
            {"title": "Who you are", "guidance": "Two concrete details, not adjectives.", "example_line": "You're the person who [specific habit]."},
            {"title": "Our story", "guidance": "One shared moment that stands for many.", "example_line": "I'll never forget when we [specific event]."},
            {"title": "Promises", "guidance": "3 small, keepable promises.", "example_line": "I promise to [concrete promise]."},
            {"title": "Close", "guidance": "One short line. Stop.", "example_line": "You're my favourite decision."},
        ],
    },
    {
        "id": "story-first",
        "name": "Story-first",
        "best_for": "Natural storytellers; couples with a great how-we-met.",
        "length_words": 200,
        "sections": [
            {"title": "Open mid-scene", "guidance": "Drop us into a real moment, no throat-clearing.", "example_line": "It was raining and you [specific action]."},
            {"title": "Turn", "guidance": "The moment it got serious.", "example_line": "That's when I knew [realisation]."},
            {"title": "Now", "guidance": "Who you've become together.", "example_line": "These days we [specific ordinary thing]."},
            {"title": "Vow", "guidance": "Let the promise fall out of the story.", "example_line": "So I promise to keep [specific]."},
        ],
    },
    {
        "id": "promise-forward",
        "name": "Promise-forward",
        "best_for": "People who'd rather do than describe.",
        "length_words": 150,
        "sections": [
            {"title": "One-line open", "guidance": "Skip the preamble.", "example_line": "Here's what I'm promising you."},
            {"title": "Promises", "guidance": "5-7 short, specific vows, one per line.", "example_line": "To [specific promise]."},
            {"title": "Close", "guidance": "Tie the promises together.", "example_line": "That's the marriage I want with you."},
        ],
    },
    {
        "id": "letter",
        "name": "A letter to you",
        "best_for": "Intimate, read-aloud, or exchanged in private beforehand.",
        "length_words": 220,
        "sections": [
            {"title": "Dear [name]", "guidance": "Write it as a real letter.", "example_line": "Dear [Name],"},
            {"title": "Small true image", "guidance": "Start with something you can see.", "example_line": "You're probably [specific habit] as you read this."},
            {"title": "Body", "guidance": "What they mean, via examples.", "example_line": "Thank you for [specific act of care]."},
            {"title": "Promise & sign-off", "guidance": "Promise, then sign your name.", "example_line": "I'm all in. — [Your name]"},
        ],
    },
    {
        "id": "short-punchy",
        "name": "Short & punchy",
        "best_for": "Big weddings, nerves, or 'I don't do speeches'.",
        "length_words": 90,
        "sections": [
            {"title": "One image", "guidance": "A single specific memory.", "example_line": "You [specific tiny thing] and I was done."},
            {"title": "Two promises", "guidance": "Just two, concrete.", "example_line": "I promise [x]. I promise [y]."},
            {"title": "Landing", "guidance": "Five words or fewer.", "example_line": "Let's go. I'm yours."},
        ],
    },
    {
        "id": "warm-funny",
        "name": "Warm & funny",
        "best_for": "Couples who tease each other; lighter ceremonies.",
        "length_words": 170,
        "sections": [
            {"title": "The joke that's true", "guidance": "A funny detail that's also tender.", "example_line": "You argue [silly thing]. I'm marrying you anyway."},
            {"title": "But seriously", "guidance": "Pivot to the real feeling.", "example_line": "Here's what I actually want to say."},
            {"title": "Promise", "guidance": "Keep one promise playful, one sincere.", "example_line": "I promise to [funny] and to [sincere]."},
            {"title": "Close", "guidance": "End warm, not on the gag.", "example_line": "You're the best thing I never planned."},
        ],
    },
]

# ---------------------------------------------------------------------------
# Quotes — public-domain or very widely documented, with accurate attribution.
# ---------------------------------------------------------------------------
BASELINE_QUOTES: list[dict] = [
    {"text": "Love is not love which alters when it alteration finds, or bends with the remover to remove.", "author": "William Shakespeare", "source": "Sonnet 116", "themes": ["constancy", "commitment"]},
    {"text": "How do I love thee? Let me count the ways.", "author": "Elizabeth Barrett Browning", "source": "Sonnets from the Portuguese, 43", "themes": ["devotion"]},
    {"text": "Whither thou goest, I will go; and where thou lodgest, I will lodge: thy people shall be my people.", "author": "The Book of Ruth 1:16", "source": "King James Bible (public domain)", "themes": ["belonging", "loyalty"]},
    {"text": "Set me as a seal upon thine heart… for love is strong as death. Many waters cannot quench love, neither can the floods drown it.", "author": "Song of Solomon 8:6-7", "source": "King James Bible (public domain)", "themes": ["endurance", "passion"]},
    {"text": "Charity suffereth long, and is kind… beareth all things, believeth all things, hopeth all things, endureth all things.", "author": "1 Corinthians 13:4-7", "source": "King James Bible (public domain)", "themes": ["patience", "faith"]},
    {"text": "What greater thing is there for two human souls than to feel that they are joined for life — to strengthen each other in all labour, to rest on each other in all sorrow?", "author": "George Eliot", "source": "Adam Bede (1859)", "themes": ["partnership", "support"]},
    {"text": "Love is a temporary madness. It erupts like volcanoes and then subsides. And when it subsides you have to make a decision… because this is what love is. Love is not breathlessness… it is not the desire to mate every second of the day. Love itself is what is left over when being in love has burned away, and this is both an art and a fortunate accident.", "author": "Louis de Bernières", "source": "Captain Corelli's Mandolin (1994)", "themes": ["realism", "roots"]},
    {"text": "I love you as certain dark things are to be loved, in secret, between the shadow and the soul.", "author": "Pablo Neruda", "source": "100 Love Sonnets, XVII (trans. Stephen Tapscott)", "themes": ["intimacy", "quiet love"]},
    {"text": "Once the realization is accepted that even between the closest human beings infinite distances continue, a wonderful living side by side can grow, if they succeed in loving the distance between them which makes it possible for each to see the other whole against the sky.", "author": "Rainer Maria Rilke", "source": "Letters to a Young Poet (1929 trans., public domain)", "themes": ["respect", "space"]},
]

# ---------------------------------------------------------------------------
# Prompts — quick sparks for the writing workspace.
# ---------------------------------------------------------------------------
PROMPTS: list[dict] = [
    {"id": "first-notice", "theme": "how-you-met", "text": "What was the first thing you ever noticed about them?"},
    {"id": "ordinary-miss", "theme": "everyday", "text": "What small daily thing would you miss most if it stopped?"},
    {"id": "bad-day", "theme": "hard-times", "text": "Describe a bad day they made bearable."},
    {"id": "private-word", "theme": "in-jokes", "text": "What's a word only the two of you understand, and why?"},
    {"id": "keepable", "theme": "promises", "text": "Name one small promise you know you can keep for fifty years."},
    {"id": "twenty-years", "theme": "the-future", "text": "Picture an ordinary Tuesday together in twenty years. What are you doing?"},
    {"id": "unchanged", "theme": "the-future", "text": "What do you hope never changes about them?"},
    {"id": "proof", "theme": "who-they-are", "text": "Finish: 'You're the kind of person who…' with something they actually did."},
]


# ---------------------------------------------------------------------------
# Merge generated extras (optional) + query API
# ---------------------------------------------------------------------------
def _prefer(primary: list[dict], fallback: list[dict], key: str) -> list[dict]:
    """Primary entries win; fallback backfills any ids not covered by primary."""
    seen = {p[key] for p in primary if key in p}
    return list(primary) + [f for f in fallback if f.get(key) not in seen]


def _all() -> dict:
    """Baseline is the guaranteed floor; the verified generated set (if present)
    takes precedence and widens the breadth (more faiths, more quotes)."""
    traditions, templates, quotes = BASELINE_TRADITIONS, BASELINE_TEMPLATES, BASELINE_QUOTES
    try:
        from app.modules import library_generated as gen  # type: ignore

        traditions = _prefer(getattr(gen, "TRADITIONS", []) or [], BASELINE_TRADITIONS, "id")
        templates = _prefer(getattr(gen, "TEMPLATES", []) or [], BASELINE_TEMPLATES, "id")
        gq = getattr(gen, "QUOTES", []) or []
        seen = {q["text"][:60].lower() for q in gq}
        quotes = list(gq) + [q for q in BASELINE_QUOTES if q["text"][:60].lower() not in seen]
    except Exception:  # noqa: BLE001 — generated file is optional
        pass
    return {"traditions": traditions, "templates": templates, "quotes": quotes}


def list_traditions() -> list[dict]:
    return [{k: v for k, v in t.items()} for t in _all()["traditions"]]


def get_tradition(tid: str) -> dict | None:
    return next((t for t in _all()["traditions"] if t["id"] == tid), None)


def list_templates() -> list[dict]:
    return _all()["templates"]


def get_template(tid: str) -> dict | None:
    return next((t for t in _all()["templates"] if t["id"] == tid), None)


def quotes(theme: str | None = None) -> list[dict]:
    qs = _all()["quotes"]
    if theme:
        qs = [q for q in qs if theme.lower() in [t.lower() for t in q.get("themes", [])]]
    return qs


def prompts(theme: str | None = None) -> list[dict]:
    return [p for p in PROMPTS if not theme or p["theme"] == theme]


def search(query: str) -> dict:
    q = (query or "").lower().strip()
    if not q:
        return {"traditions": [], "templates": [], "quotes": []}
    data = _all()

    def hit(obj: dict) -> bool:
        return q in " ".join(str(v) for v in obj.values()).lower()

    return {
        "traditions": [t for t in data["traditions"] if hit(t)],
        "templates": [t for t in data["templates"] if hit(t)],
        "quotes": [t for t in data["quotes"] if hit(t)],
    }

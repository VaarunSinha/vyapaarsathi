"""Transliteration: step 1 of the pipeline. Deterministic Hinglish (Hindi in Roman script) -> Devanagari.

Pipeline: transliterate (translit) -> Param 2 embed (param_client) -> search fields (fields) -> re-rank (rerank) -> rules (rules) -> answer (search).
No model, no API: a curated lexicon plus word pairs read from the everyday-names list.
A token is converted only when it is in the Hindi lexicon AND not an English word AND not on
the stoplist of ambiguous tokens. Unknown tokens are left as they are. If nothing converts,
there is no variant, so English queries are never touched.

The search uses the converted text as an EXTRA query (fused with RRF), never as a replacement."""
import json, re, functools
from . import config


# Ambiguous tokens: never converted even if a Hindi reading exists.
STOPLIST = {
    "the", "to", "me", "he", "hai", "pan", "oil", "a", "an", "is", "in", "on", "of", "for", "and", "or",
    "it", "at", "by", "be", "as", "so", "no", "do", "go", "us", "we", "i", "my", "up", "bar", "mill",
    "more", "may", "main", "par", "bus", "jam", "dal", "pet", "bat", "ball", "ram", "son", "man", "can",
    "tin", "set", "kit", "pack", "packet", "bag", "box", "kg", "gm", "ml", "ltr", "pcs",
}

# Curated kirana vocabulary with common spelling variants (Roman -> Devanagari).
CURATED = {
    "shahad": "शहद", "shehad": "शहद", "sahad": "शहद", "shahd": "शहद",
    "ghee": "घी", "ghi": "घी", "desi": "देसी", "deshi": "देसी",
    "sabun": "साबुन", "saabun": "साबुन", "sabon": "साबुन",
    "chappal": "चप्पल", "chapal": "चप्पल", "chappals": "चप्पल",
    "joota": "जूता", "joote": "जूते", "juta": "जूता", "jute": "जूते", "joota": "जूता",
    "laung": "लौंग", "lavang": "लौंग", "loung": "लौंग",
    "agarbatti": "अगरबत्ती", "agarbati": "अगरबत्ती", "agarbattiyan": "अगरबत्ती",
    "namak": "नमक", "chawal": "चावल", "chaawal": "चावल", "chaval": "चावल",
    "atta": "आटा", "aata": "आटा", "ata": "आटा", "maida": "मैदा", "besan": "बेसन", "suji": "सूजी", "sooji": "सूजी",
    "cheeni": "चीनी", "chini": "चीनी", "shakkar": "शक्कर", "gud": "गुड़", "gur": "गुड़",
    "tel": "तेल", "sarson": "सरसों", "sarso": "सरसों", "nariyal": "नारियल", "til": "तिल",
    "haldi": "हल्दी", "mirch": "मिर्च", "mirchi": "मिर्च", "dhaniya": "धनिया", "jeera": "जीरा", "zeera": "जीरा",
    "elaichi": "इलायची", "ilaichi": "इलायची", "dalchini": "दालचीनी", "kalimirch": "कालीमिर्च", "hing": "हींग", "heeng": "हींग",
    "methi": "मेथी", "ajwain": "अजवाइन", "saunf": "सौंफ", "rai": "राई", "kesar": "केसर", "jaiphal": "जायफल",
    "chai": "चाय", "patti": "पत्ती", "chaipatti": "चायपत्ती", "doodh": "दूध", "dudh": "दूध", "dahi": "दही",
    "makhan": "मक्खन", "makkhan": "मक्खन", "paneer": "पनीर", "lassi": "लस्सी", "chhachh": "छाछ",
    "poha": "पोहा", "murmura": "मुरमुरा", "namkeen": "नमकीन", "bhujia": "भुजिया", "mithai": "मिठाई",
    "batasha": "बताशा", "mishri": "मिश्री", "kishmish": "किशमिश", "badam": "बादाम", "kaju": "काजू", "akhrot": "अखरोट",
    "chana": "चना", "rajma": "राजमा", "moong": "मूंग", "masoor": "मसूर", "arhar": "अरहर", "toor": "तूर",
    "sabzi": "सब्ज़ी", "sabji": "सब्ज़ी", "aloo": "आलू", "pyaz": "प्याज़", "pyaaz": "प्याज़", "lehsun": "लहसुन", "adrak": "अदरक",
    "dant": "दंत", "manjan": "मंजन", "baal": "बाल", "baalon": "बालों", "balon": "बालों",
    "nahane": "नहाने", "nahana": "नहाना", "kapde": "कपड़े", "kapda": "कपड़ा", "dhone": "धोने",
    "jhadu": "झाड़ू", "jharu": "झाड़ू", "mombatti": "मोमबत्ती", "diya": "दीया", "machis": "माचिस", "kapoor": "कपूर",
    "thaila": "थैला", "thaili": "थैली", "tokri": "टोकरी", "bans": "बांस", "baans": "बांस",
    "silai": "सिलाई", "dhaga": "धागा", "dhaaga": "धागा", "sui": "सुई", "gota": "गोटा", "zari": "ज़री", "jari": "ज़री",
    "mehndi": "मेहंदी", "mehendi": "मेहंदी", "sindoor": "सिंदूर", "bindi": "बिंदी", "choodi": "चूड़ी", "chudi": "चूड़ी",
    "pital": "पीतल", "peetal": "पीतल", "lota": "लोटा", "bartan": "बर्तन", "thali": "थाली", "katori": "कटोरी",
    "kurta": "कुर्ता", "kurti": "कुर्ती", "saree": "साड़ी", "sari": "साड़ी", "dupatta": "दुपट्टा", "kambal": "कंबल", "chadar": "चादर",
    "bori": "बोरी", "khula": "खुला", "khuli": "खुली", "kiraya": "किराया", "ghar": "घर", "dawai": "दवाई", "dawa": "दवा",
    "ka": "का", "ki": "की", "ke": "के", "wala": "वाला", "wale": "वाले", "wali": "वाली",
}

_WORD = re.compile(r"[a-z]+")

@functools.lru_cache(maxsize=1)
def english_words():
    """English words that must never be converted: every word of the official schedule text, the English
    column of the names list, and a short list of common English shop words."""
    words = set()
    rows = json.loads((config.DATA / "schedule.json").read_text(encoding="utf-8"))
    for r in rows:
        words.update(_WORD.findall(r.get("description", "").lower()))
    p = config.DATA / "autocomplete" / "everyday_names.json"
    if p.exists():
        for e in json.loads(p.read_text(encoding="utf-8")):
            words.update(_WORD.findall((e.get("en") or "").lower()))
    words.update("""phone charger mobile cover cable bike motorcycle scooter car cement bandage pencil rubber eraser
        toast rusk ice cream cake biscuit bread chocolate soap shampoo powder cone tube bottle shoes shoe slipper
        sandal cloth shirt pant jeans tv fridge cooler fan bulb battery tyre paint pipe wire house rent repair
        service school fees gold silver rice sugar salt tea coffee milk honey band long hair oil body face
        hand foot bath wash kitchen spice spices dry fruit fruits nut nuts seed seeds leaf leaves stick sticks
        tape glue pen book bat ball toy toys game cup plate glass jar pot pan lid can bottle chair table bed
        door lock key bell lamp light candle match mat rope net bin brush comb cream gel lotion oil perfume
        deo spray mask cap hat belt bag purse watch ring chain band clip pin bead beads lace thread needle
        red green blue black white pink yellow big small new old good best pure fresh hot cold sweet loose
        open full half one two three four five ten kilo gram litre pack piece pair set dozen cash card bill
        rate tax price cost free sale shop store market road home office water gas fire ice tin""".split())
    return frozenset(words)

@functools.lru_cache(maxsize=1)
def lexicon():
    """Roman -> Devanagari. Curated list first, then same-length word pairs from the names list
    (Devanagari name vs its Hinglish spelling)."""
    lex = {}
    p = config.DATA / "autocomplete" / "everyday_names.json"
    if p.exists():
        for e in json.loads(p.read_text(encoding="utf-8")):
            n = e.get("n") or []
            if len(n) < 2: continue
            dev, rom = n[0].split(), _WORD.findall(n[1].lower())
            if len(dev) == len(rom) and all(re.fullmatch(r"[\u0900-\u097F]+", d) for d in dev):
                for r, d in zip(rom, dev):
                    if len(r) >= 3 and r not in STOPLIST:
                        lex.setdefault(r, d)
    lex.update(CURATED)
    return lex

def convertible(token):
    t = token.lower()
    return t in lexicon() and t not in STOPLIST and t not in english_words()

def transliterate(query):
    """Return the query with Hindi-lexicon words in Devanagari. Same string if nothing converts.
    Particles (ka, ki, wale) convert only when a content word in the same query also converts."""
    toks = re.split(r"(\s+)", query)
    content = [t for t in toks if t.strip() and convertible(t) and t.lower() not in _PARTICLES]
    if not content:
        return query
    out = [lexicon()[t.lower()] if t.strip() and convertible(t) else t for t in toks]
    return "".join(out)

_PARTICLES = {"ka", "ki", "ke", "wala", "wale", "wali"}

def variant(query: str) -> str | None:
    """The extra Devanagari query to embed, or None when the query has no Hindi words."""
    v = transliterate(query)
    return v if v != query else None

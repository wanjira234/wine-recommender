"""Turn a written wine review into a list of tasting traits.

The vocabulary below was written for this project after reading the most common
words and word pairs in the reviews (see docs/RESEARCH.md, section 5). Each trait
lists the wordings that count as that trait, so "blackberries" and "blackberry"
end up as the same thing.
"""
import re

# family -> trait -> wordings that count as the trait
TRAITS = {
    "Red & black fruit": {
        "cherry": ["cherry", "cherries"],
        "black cherry": ["black cherry", "black cherries", "dark cherry", "dark cherries"],
        "raspberry": ["raspberry", "raspberries"],
        "strawberry": ["strawberry", "strawberries"],
        "cranberry": ["cranberry", "cranberries"],
        "blackberry": ["blackberry", "blackberries"],
        "blueberry": ["blueberry", "blueberries"],
        "blackcurrant": ["black currant", "black currants", "blackcurrant", "blackcurrants", "cassis"],
        "red currant": ["red currant", "red currants", "redcurrant", "redcurrants"],
        "plum": ["plum", "plums", "plummy"],
        "jammy": ["jam", "jammy", "jams"],
        "dried fruit": ["raisin", "raisins", "raisiny", "prune", "prunes", "fig", "figs", "dried fruit", "dried fruits"],
    },
    "Citrus & orchard fruit": {
        "lemon": ["lemon", "lemons", "lemony"],
        "lime": ["lime", "limes"],
        "grapefruit": ["grapefruit", "grapefruits"],
        "orange": ["orange", "oranges", "tangerine", "tangerines", "mandarin"],
        "apple": ["apple", "apples"],
        "green apple": ["green apple", "green apples"],
        "pear": ["pear", "pears"],
        "peach": ["peach", "peaches", "peachy", "nectarine", "nectarines"],
        "apricot": ["apricot", "apricots"],
    },
    "Tropical & sweet fruit": {
        "pineapple": ["pineapple", "pineapples"],
        "mango": ["mango", "mangoes", "mangos"],
        "passion fruit": ["passion fruit", "passionfruit"],
        "melon": ["melon", "melons", "cantaloupe", "honeydew"],
        "tropical fruit": ["tropical fruit", "tropical fruits", "tropical", "guava", "papaya", "lychee"],
        "banana": ["banana", "bananas"],
    },
    "Flowers & herbs": {
        "floral": ["floral", "flower", "flowers", "blossom", "blossoms", "flowery", "honeysuckle", "jasmine"],
        "rose": ["rose petal", "rose petals", "rose", "roses"],
        "violet": ["violet", "violets"],
        "herbal": ["herb", "herbs", "herbal", "sage", "thyme", "rosemary"],
        "mint": ["mint", "minty", "menthol", "eucalyptus"],
        "grassy": ["grass", "grassy", "hay", "straw"],
        "green pepper": ["bell pepper", "green pepper", "jalapeño", "pyrazine"],
        "tea": ["tea", "tea leaf", "black tea"],
    },
    "Spice": {
        "spicy": ["spice", "spices", "spicy", "spiced"],
        "black pepper": ["black pepper", "pepper", "peppery", "peppercorn", "cracked pepper"],
        "white pepper": ["white pepper"],
        "cinnamon": ["cinnamon"],
        "clove": ["clove", "cloves"],
        "licorice": ["licorice", "anise", "star anise", "fennel"],
        "ginger": ["ginger"],
    },
    "Oak, nuts & sweet notes": {
        "oaky": ["oak", "oaky", "oaked", "barrel", "wood", "woody"],
        "vanilla": ["vanilla"],
        "toasty": ["toast", "toasty", "toasted", "brioche"],
        "smoky": ["smoke", "smoky", "smoked", "charred", "char"],
        "cedar": ["cedar", "sandalwood"],
        "chocolate": ["chocolate", "cocoa", "chocolaty", "mocha"],
        "coffee": ["coffee", "espresso"],
        "caramel": ["caramel", "toffee", "butterscotch", "brown sugar"],
        "honey": ["honey", "honeyed", "honeycomb"],
        "buttery": ["butter", "buttery", "buttered"],
        "nutty": ["nut", "nuts", "nutty", "almond", "almonds", "hazelnut", "hazelnuts", "walnut", "walnuts"],
        "cola": ["cola"],
    },
    "Earth & savoury": {
        "earthy": ["earth", "earthy", "forest floor", "underbrush", "soil"],
        "mushroom": ["mushroom", "mushrooms", "truffle", "truffles"],
        "mineral": ["mineral", "minerals", "minerality", "slate", "flint", "flinty", "wet stone", "wet stones", "crushed stone"],
        "leather": ["leather", "leathery"],
        "tobacco": ["tobacco", "cigar box"],
        "pencil lead": ["graphite", "pencil lead", "pencil shavings"],
        "olive": ["olive", "olives"],
        "meaty": ["meat", "meaty", "bacon", "cured meat", "grilled meat", "gamy", "game"],
        "savoury": ["savory", "savoury"],
        "saline": ["saline", "salinity", "salty", "sea salt", "briny", "brine"],
    },
    "Feel in the mouth": {
        "crisp": ["crisp", "crispness", "zesty", "racy", "brisk"],
        "fresh": ["fresh", "freshness", "refreshing"],
        "juicy": ["juicy"],
        "tart": ["tart", "tangy", "sour"],
        "dry": ["bone dry", "dry finish", "dry wine", "finishes dry", "dry style", "dry palate", "dry in style"],
        "off-dry": ["off dry", "semi dry", "medium sweet", "semisweet", "semi sweet"],
        "sweet": ["sweet wine", "sweet finish", "sweetness", "dessert wine", "sugary", "sweet style", "late harvest"],
        "creamy": ["cream", "creamy"],
        "smooth": ["smooth", "silky", "velvety", "supple"],
        "soft": ["soft", "softly"],
        "tannic": ["tannic", "firm tannins", "grippy", "chewy", "astringent", "strong tannins"],
        "light-bodied": ["light bodied", "light body", "light in body"],
        "medium-bodied": ["medium bodied", "medium body"],
        "full-bodied": ["full bodied", "full body"],
        "bubbly": ["bubbly", "bubbles", "sparkling", "mousse", "effervescence", "effervescent", "perlage"],
        "rich": ["rich", "richness", "opulent", "lush"],
    },
}

# A specific trait also counts as its general one: a "black cherry" wine should
# still turn up for someone who asked for "cherry".
IMPLIES = {"black cherry": "cherry", "green apple": "apple"}

# Words that look like a trait but mean something else.
_NOISE = re.compile(r"\b(?:bitter ?sweet|game changer|barrel sample|barrel select|for the game|butternut)\b")

FAMILY_OF = {t: fam for fam, ts in TRAITS.items() for t in ts}
ALL_TRAITS = list(FAMILY_OF)
_WORDING_TO_TRAIT = {w: t for ts in TRAITS.values() for t, ws in ts.items() for w in ws}

# Longest wording first, so "black cherry" wins over "cherry".
_FINDER = re.compile(
    r"(?<!\w)(" + "|".join(sorted(map(re.escape, _WORDING_TO_TRAIT), key=len, reverse=True)) + r")(?!\w)"
)
# "no oak", "not too sweet", "without any vanilla", "lacks freshness"
_NEGATED = re.compile(r"\b(?:no|not|without|lacks|lacking|never|minus|free of|isn't|doesn't)(?: \w+){0,2} $")


def _normalise(text):
    text = text.lower().replace("’", "'")
    text = re.sub(r"[-–—/]", " ", text)
    return _NOISE.sub(" ", re.sub(r"\s+", " ", text))


def extract_traits(text):
    """Return the sorted, unique traits found in one review."""
    text = _normalise(text)
    found = set()
    for m in _FINDER.finditer(text):
        if _NEGATED.search(text[max(0, m.start() - 40): m.start()]):
            continue
        trait = _WORDING_TO_TRAIT[m.group(1)]
        found.add(trait)
        if trait in IMPLIES:
            found.add(IMPLIES[trait])
    return sorted(found)

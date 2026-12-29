"""Work out whether a wine is red, white, rosé, sparkling or fortified/dessert.

The dataset has no such column, so it is derived from the grape/blend name and title.
"""
import re

RED = """pinot noir|pinot nero|cabernet|red|syrah|shiraz|merlot|meritage|claret|nebbiolo|zinfandel|sangiovese|malbec|
tempranillo|gamay|petite sirah|petite? verdot|barbera|grenache|garnacha|corvina|carmen[eè]re|mourv[eè]dre|mataro|
monastrell|nero d'avola|nero di troia|aglianico|montepulciano|primitivo|touriga|tinta|tannat|blaufr[aä]nkisch|
zweigelt|dolcetto|pinotage|bonarda|carignan[eo]?|cariñena|menc[ií]a|cinsault|negroamaro|lagrein|bobal|saperavi|
nerello|lambrusco|st\\. laurent|sagrantino|teroldego|pinot meunier|cannonau|frappato|schiava|xinomavro|agiorgitiko|
baga|alicante|castel[aã]o|trincadeira|prugnolo|black|noir|tinto|nera|perricone|refosco|durif|kekfrankos|charbono|
norton|chambourcin|counoise|graciano|sp[aä]tburgunder|plavac|feteasca neagra|alfrocheiro|aragon[eê]z|raboso|
gaglioppo|piedirosso|uva di troia|ruch[eé]|freisa|grignolino|trousseau|poulsard|mondeuse|marselan|dornfelder|
lemberger|sous[aã]o|vranec|[oö]k[uü]zg[oö]z[uü]|kalecik karasi|mavrud|teran|negrette|prieto picudo|brachetto"""
WHITE = """chardonnay|white|riesling|sauvignon blanc|sauvignon|pinot gris|pinot grigio|gr[uü]ner|gew[uü]rztraminer|
viognier|chenin|albari[nñ]o|torront[eé]s|verdejo|garganega|moscat(?:o|el)|mus[ck]at|muskateller|muscadelle|pinot blanc|
pinot bianco|s[eé]millon|melon|vermentino|marsanne|roussanne|fiano|greco|falanghina|verdicchio|vernaccia|arneis|
cortese|trebbiano|manseng|friulano|tocai|sylvaner|silvaner|godello|viura|macabeo|alvarinho|assyrti[kc]o|m[uü]ller|
kerner|grillo|catarratto|carricante|in[zs]olia|pecorino|weissburgunder|traminer|traminette|furmint|loureiro|arinto|
encruzado|ant[aã]o vaz|blanca?|colombard|aligot[eé]|picpoul|turbiana|passerina|ribolla|moschofilero|rkatsiteli|xarel|
parellada|gouveio|fern[aã]o pires|bical|petite arvine|savagnin|jacqu[eè]re|altesse|edelzwicker|welschriesling|
rotgipfler|zierfandler|roter veltliner|neuburger|malvasia|cococciola|bombino|timorasso|erbaluce|vidal|seyval|vignoles|
zibibbo|malagou[zs]ia|roditis|narince|verdelho|chasselas|scheurebe|auxerrois|grauburgunder|albana|hondarrabi zuri|
coda di volpe|grechetto|grecanico|nosiola|posip|siria|avesso|picolit"""


def _rx(s):
    return re.compile(r"(?<!\w)(?:" + s.replace("\n", "") + r")(?!\w)", re.I)


_RED, _WHITE = _rx(RED), _rx(WHITE)
_ROSE = re.compile(r"\bros[eé]\b|\brosato\b|\brosado\b", re.I)
_SPARK = re.compile(r"sparkling|champagne blend|glera|prosecco|\bbrut\b|\bcava\b|cr[eé]mant|franciacorta|\bspumante\b|\bsekt\b|lambrusco|blanc de blancs|blanc de noirs", re.I)
_FORT = re.compile(r"\bport\b|\bsherry\b|madeira blend|\bpalomino\b|pedro xim|\bmarsala\b|tokaji|sauternes|\bicewine\b|\beiswein\b|late harvest|trockenbeerenauslese|beerenauslese|vin santo|banyuls|recioto", re.I)

STYLES = ["Red", "White", "Rosé", "Sparkling", "Dessert & fortified"]


def wine_style(variety, title=""):
    """Return one of STYLES, or "Unknown" when the grape name gives no clue."""
    both = f"{variety} {title}"
    if _SPARK.search(both):
        return "Sparkling"
    if _FORT.search(both):
        return "Dessert & fortified"
    if _ROSE.search(both):
        return "Rosé"
    # Whites first only for names that contain a "red" word, e.g. "White Zinfandel".
    if re.search(r"\bwhite\b|\bblanca?\b|\bbranco\b|\bbianco\b", variety, re.I) and "red" not in variety.lower().split():
        return "White"
    if _RED.search(variety):
        return "Red"
    if _WHITE.search(variety):
        return "White"
    return "Unknown"

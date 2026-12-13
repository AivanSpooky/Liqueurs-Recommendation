"""Рисунки онтологии: дерево классов с числом экземпляров и фрагмент связей одного ликёра."""
from rdflib.namespace import RDF, RDFS

from .checks import taxonomy_classes
from .export import label
from .model import NS

COLORS = {"class": "#f3e3e8", "individual": "#e2f1e7", "feature": "#f7ead9", "value": "#f0e9de"}


def pyplot():
    from matplotlib import pyplot as plt, use
    use("Agg")
    return plt


def draw(graph, out):
    hierarchy(graph, out / "hierarchy.png")
    fragment(graph, out / "fragment.png")


def children(graph, cls):
    return sorted(graph.subjects(RDFS.subClassOf, cls), key=lambda c: str(c))


def count(graph, cls):
    return len(set(graph.subjects(RDF.type, cls))) + sum(count(graph, c) for c in children(graph, cls))


def layout(graph, cls, depth, rows):
    """Строки дерева сверху вниз: (класс, глубина)."""
    rows.append((cls, depth))
    for child in children(graph, cls):
        layout(graph, child, depth + 1, rows)
    return rows


def hierarchy(graph, path):
    plt = pyplot()
    rows = layout(graph, NS.Liqueur, 0, [])
    figure, ax = plt.subplots(figsize=(11, 0.3 * len(rows) + 0.6))
    links(ax, graph, rows), boxes(ax, graph, rows), frame(ax, len(rows))
    figure.savefig(path, dpi=170, bbox_inches="tight"), plt.close(figure)


def links(ax, graph, rows):
    place = {cls: (depth, -i) for i, (cls, depth) in enumerate(rows)}
    for cls, (x, y) in place.items():
        parent = graph.value(cls, RDFS.subClassOf)
        ax.plot(*elbow(place[parent], (x, y)), color="#bdb3a7", lw=0.8) if parent in place else None


def elbow(start, end):
    return (start[0] + 0.1, start[0] + 0.1, end[0]), (start[1], end[1], end[1])


def boxes(ax, graph, rows):
    for i, (cls, depth) in enumerate(rows):
        text = f"{label(graph, cls)}  ({count(graph, cls)})"
        ax.text(depth, -i, text, va="center", fontsize=8.5, bbox=dict(boxstyle="round,pad=0.25", fc=COLORS["class"], ec="#7a1f3d", lw=0.6))


def frame(ax, n):
    ax.set_xlim(-0.2, 4.6), ax.set_ylim(-n, 1), ax.axis("off")


FRAGMENT = (
    ("Taste_R", (0.0, 4.2), "class"), ("Taste_R_F", (0.0, 2.9), "class"), ("Taste_R_F_R", (0.0, 1.6), "class"),
    ("Liqueur", (0.0, 5.5), "class"), ("L25", (0.0, 0.0), "individual"), ("Country_meksika", (-2.7, -1.0), "individual"),
    ("Producer_pernod_ricard", (0.0, -2.0), "individual"), ("SugarClass_cr_me", (2.7, -1.0), "individual"),
    ("SugarClass_sladkii", (2.7, -2.6), "individual"), ("Cocktail_b_52", (-2.7, 0.9), "individual"),
    ("Feature_abv", (2.8, 6.1), "feature"), ("Feature_sugar", (2.8, 4.9), "feature"), ("Feature_country", (-2.8, 6.1), "feature"),
)
LINKS = (("Taste_R", "Liqueur"), ("Taste_R_F", "Taste_R"), ("Taste_R_F_R", "Taste_R_F"), ("L25", "Taste_R_F_R"),
         ("L25", "Country_meksika"), ("L25", "Producer_pernod_ricard"), ("L25", "SugarClass_cr_me"),
         ("SugarClass_cr_me", "SugarClass_sladkii"), ("Cocktail_b_52", "L25"),
         ("Feature_abv", "Liqueur"), ("Feature_sugar", "Liqueur"), ("Feature_country", "Liqueur"))


def fragment(graph, path):
    plt = pyplot()
    figure, ax = plt.subplots(figsize=(11, 8))
    place = {key: xy for key, xy, _ in FRAGMENT}
    arrows(ax, graph, place), nodes(ax, graph), values(ax, graph), ax.axis("off")
    ax.set_xlim(-4.2, 4.4), ax.set_ylim(-3.1, 6.6), figure.savefig(path, dpi=170, bbox_inches="tight"), plt.close(figure)


def arrows(ax, graph, place):
    for a, b in LINKS:
        ax.annotate("", xy=place[b], xytext=place[a], arrowprops=dict(arrowstyle="->", color="#8a7d72", shrinkA=18, shrinkB=18))
        caption(ax, relation_name(graph, NS[a], NS[b]), place[a], place[b])


def caption(ax, name, a, b):
    (x, y), upright = middle(a, b), a[0] == b[0]
    ax.text(x + (0.12 if upright else 0), y, name, fontsize=7.5, color="#5b4f47", ha="left" if upright else "center", va="center", bbox=dict(fc="white", ec="none", pad=0.5))


def relation_name(graph, a, b):
    predicates = [p for p in graph.predicates(a, b)]
    names = {RDFS.subClassOf: "является подклассом", RDF.type: "является экземпляром класса", NS.isFeatureOf: "является признаком"}
    return names.get(predicates[0]) or label(graph, predicates[0]) if predicates else ""


def middle(a, b):
    return (a[0] + b[0]) / 2, (a[1] + b[1]) / 2


def nodes(ax, graph):
    for key, (x, y), kind in FRAGMENT:
        ax.text(x, y, label(graph, NS[key]), ha="center", va="center", fontsize=9, bbox=dict(boxstyle="round,pad=0.4", fc=COLORS[kind], ec="#5b4f47", lw=0.7))


def values(ax, graph):
    drink = NS.L25
    text = "\n".join(f"{label(graph, p)} = {graph.value(drink, p)}" for p in (NS.abvPct, NS.sugarGpl, NS.volumeL, NS.isBitter, NS.woodContact))
    ax.text(-4.1, -2.4, text, fontsize=8, va="center", bbox=dict(boxstyle="round,pad=0.4", fc=COLORS["value"], ec="#5b4f47", lw=0.7))
    ax.annotate("", xy=(-2.5, -2.3), xytext=(-0.3, -0.25), arrowprops=dict(arrowstyle="-", color="#bdb3a7", ls="--"))

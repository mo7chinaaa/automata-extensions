"""Génère ``docs/documentation.pdf`` : documentation de référence exhaustive.

Pour chaque classe, fonction et méthode publique de ``automata_extensions`` :
signature, description (docstring), complexité, et un **exemple minimal exécuté
pour de vrai** (la sortie affichée est la sortie réelle).

Usage (depuis la racine du dépôt) ::

    pip install -e ".[docs]"
    python docs/generate_documentation.py
"""

from __future__ import annotations

import ast
import contextlib
import datetime
import inspect
import io
import os
import re
import sys
import textwrap

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate, CondPageBreak, Frame, KeepTogether, NextPageTemplate, PageBreak,
    PageTemplate, Paragraph, Preformatted, Spacer,
)
from reportlab.platypus.tableofcontents import TableOfContents

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import automata_extensions  # noqa: E402
from automata_extensions import exercices, utils  # noqa: E402
from automata_extensions.fa import ExtendedDFA, ExtendedFA, ExtendedGNFA, ExtendedNFA  # noqa: E402
from automata_extensions.fa.mixins import (  # noqa: E402
    algebre, analyse, conversions, grammaire, minimisation, mots, relations, structure,
    visualisation,
)
from automata_extensions.grammar import grammar as grammar_mod  # noqa: E402
from automata_extensions.regex import ast as regex_ast  # noqa: E402
from automata_extensions.regex import equations  # noqa: E402
from exemples_documentation import EX, IMPORTS_EXTRA, SETUP  # noqa: E402

AUTEUR = "Mohamed Yacine MOKRANE"
SORTIE = os.path.join(HERE, "documentation.pdf")

# ----------------------------------------------------------------------
# Polices (DejaVu : couvre ε, ⊥, →, ⊆, ∅...)
# ----------------------------------------------------------------------
FONTS = os.path.join(HERE, "fonts")
for nom, fichier in [
    ("Sans", "DejaVuSans.ttf"), ("Sans-Bold", "DejaVuSans-Bold.ttf"),
    ("Sans-Italic", "DejaVuSans-Oblique.ttf"), ("Mono", "DejaVuSansMono.ttf"),
    ("Mono-Bold", "DejaVuSansMono-Bold.ttf"),
]:
    pdfmetrics.registerFont(TTFont(nom, os.path.join(FONTS, fichier)))
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-Bold", italic="Sans-Italic",
                              boldItalic="Sans-Bold")
pdfmetrics.registerFontFamily("Mono", normal="Mono", bold="Mono-Bold", italic="Mono",
                              boldItalic="Mono-Bold")

BLEU = colors.HexColor("#1f4e79")
S = {
    "title": ParagraphStyle("title", fontName="Sans-Bold", fontSize=26, leading=32,
                            alignment=TA_CENTER, textColor=BLEU),
    "subtitle": ParagraphStyle("subtitle", fontName="Sans", fontSize=14, leading=20,
                               alignment=TA_CENTER, textColor=colors.HexColor("#444444")),
    "body": ParagraphStyle("body", fontName="Sans", fontSize=9, leading=12.5, spaceAfter=4),
    "H1": ParagraphStyle("H1", fontName="Sans-Bold", fontSize=17, leading=22, textColor=BLEU,
                         spaceBefore=6, spaceAfter=8),
    "H2": ParagraphStyle("H2", fontName="Mono-Bold", fontSize=11, leading=14, textColor=BLEU,
                         spaceBefore=10, spaceAfter=2),
    "sig": ParagraphStyle("sig", fontName="Mono", fontSize=8, leading=10,
                          textColor=colors.HexColor("#555555"), spaceAfter=3),
    "label": ParagraphStyle("label", fontName="Sans-Bold", fontSize=8.5, leading=11,
                            textColor=colors.HexColor("#333333"), spaceBefore=4, spaceAfter=1),
    "item": ParagraphStyle("item", fontName="Sans", fontSize=8.5, leading=11.5, leftIndent=12),
    "code": ParagraphStyle("code", fontName="Mono", fontSize=7.4, leading=9.2,
                           backColor=colors.HexColor("#f3f3f3"), borderPadding=(3, 4, 3, 4),
                           leftIndent=4, rightIndent=4, spaceBefore=3, spaceAfter=3),
    "out": ParagraphStyle("out", fontName="Mono", fontSize=7.4, leading=9.2,
                          backColor=colors.HexColor("#e8f3e8"), borderPadding=(3, 4, 3, 4),
                          leftIndent=4, rightIndent=4, spaceBefore=3, spaceAfter=5),
    "H1x": ParagraphStyle("H1x", fontName="Sans-Bold", fontSize=17, leading=22, textColor=BLEU,
                          spaceBefore=6, spaceAfter=8),
    "toc0": ParagraphStyle("toc0", fontName="Sans-Bold", fontSize=9.5, leading=14, spaceBefore=5),
    "toc1": ParagraphStyle("toc1", fontName="Mono", fontSize=7.6, leading=9.6, leftIndent=16),
}

SECTIONS_FR = {
    "Parameters": "Paramètres", "Returns": "Retourne", "Raises": "Lève", "Complexity": "Complexité",
    "References": "Références", "Requires": "Requiert", "Attributes": "Attributs",
    "Conventions": "Conventions", "Examples": None,  # remplacés par les exemples exécutés
}


def esc(text: str) -> str:
    """Échappe le XML, met en forme le code en ligne (``x``) et l'italique (*x*)."""
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    codes = []

    def garde(match):
        codes.append(f'<font face="Mono" size="8">{match.group(1)}</font>')
        return f"\x00{len(codes) - 1}\x00"

    text = re.sub(r"``(.+?)``", garde, text)
    text = re.sub(r":(?:class|func|meth):`~?([^`]+)`", garde, text)
    text = text.replace("**", "")
    text = re.sub(r"(?<![\w*])\*([^*\s][^*]*?)\*(?![\w*])", r"<i>\1</i>", text)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], text)


def parse_doc(doc: str):
    """Découpe une docstring NumPy en (description, [(section, lignes)])."""
    lines = inspect.cleandoc(doc or "").splitlines()
    sections, current, desc = [], None, []
    i = 0
    while i < len(lines):
        if i + 1 < len(lines) and re.fullmatch(r"-{3,}", lines[i + 1].strip()) and lines[i].strip():
            current = (lines[i].strip(), [])
            sections.append(current)
            i += 2
            continue
        (current[1] if current else desc).append(lines[i])
        i += 1
    return "\n".join(desc).strip(), sections


def paragraphs(text: str, raw: bool = False):
    """Paragraphes de texte ; ``raw=True`` laisse passer le balisage reportlab."""
    out = []
    for block in re.split(r"\n\s*\n", text.strip()):
        block = " ".join(line.strip() for line in block.splitlines())
        if block:
            out.append(Paragraph(block if raw else esc(block), S["body"]))
    return out


def doc_flowables(doc: str):
    desc, sections = parse_doc(doc)
    story = paragraphs(desc) if desc else []
    for titre, lignes in sections:
        fr = SECTIONS_FR.get(titre, titre)
        if fr is None:
            continue
        story.append(Paragraph(fr, S["label"]))
        if titre in ("Complexity",):
            for ligne in lignes:
                if ligne.strip():
                    story.append(Paragraph(esc(ligne.strip()), S["item"]))
            continue
        items, cur = [], None
        for ligne in lignes:
            if not ligne.strip():
                continue
            if ligne.startswith((" ", "\t")) and cur is not None:
                cur[1].append(ligne.strip())
            else:
                cur = (ligne.strip(), [])
                items.append(cur)
        for tete, suite in items:
            html = f'<font face="Mono-Bold" size="8">{esc(tete)}</font>'
            if suite:
                html += " — " + esc(" ".join(suite))
            story.append(Paragraph(html, S["item"]))
    return story


def signature(obj, nom: str) -> str:
    if isinstance(obj, property):
        return f"{nom}  (propriété)"
    fn = obj.__func__ if isinstance(obj, (staticmethod, classmethod)) else obj
    try:
        params = list(inspect.signature(fn).parameters.values())
    except (TypeError, ValueError):
        return nom + "(...)"
    out = []
    for p in params:
        if p.name in ("self", "cls"):
            continue
        texte = ("*" if p.kind is p.VAR_POSITIONAL else "**" if p.kind is p.VAR_KEYWORD else "") + p.name
        if p.default is not inspect.Parameter.empty:
            texte += f"={p.default!r}"
        out.append(texte)
    if len([p for p in params if p.kind is p.KEYWORD_ONLY]) and "*" not in out:
        pass
    prefixe = "@classmethod  " if isinstance(obj, classmethod) else ""
    return f"{prefixe}{nom}({', '.join(out)})"


# ----------------------------------------------------------------------
# Exécution des exemples
# ----------------------------------------------------------------------
BASE_NS: dict = {}
exec(compile(SETUP + IMPORTS_EXTRA, "setup", "exec"), BASE_NS)


def run_example(cle: str):
    code = EX[cle]
    ns = dict(BASE_NS)
    tree = ast.parse(code)
    last = ast.Expression(tree.body.pop().value) if tree.body and isinstance(tree.body[-1], ast.Expr) else None
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(compile(tree, cle, "exec"), ns)
        val = eval(compile(last, cle, "eval"), ns) if last else None
    out = buf.getvalue()
    if val is not None:
        out += repr(val)
    return code, out.rstrip("\n")


def wrap(text: str, width: int = 98) -> str:
    lines = []
    for ligne in text.splitlines() or [""]:
        if len(ligne) <= width:
            lines.append(ligne)
        else:
            indent = len(ligne) - len(ligne.lstrip())
            lines += textwrap.wrap(ligne, width=width, subsequent_indent=" " * (indent + 4),
                                   break_long_words=True, replace_whitespace=False)
    return "\n".join(lines)


# ----------------------------------------------------------------------
# Plan du document
# ----------------------------------------------------------------------
def membres(cls):
    for nom, obj in cls.__dict__.items():
        if nom.startswith("_"):
            continue
        brut = obj.__func__ if isinstance(obj, (staticmethod, classmethod)) else obj
        if isinstance(obj, property):
            yield nom, obj, obj.fget.__doc__
        elif callable(brut):
            yield nom, obj, brut.__doc__


def fonctions(module):
    for nom, f in vars(module).items():
        if inspect.isfunction(f) and f.__module__ == module.__name__ and not nom.startswith("_"):
            yield nom, f, f.__doc__


PLAN = [
    ("Analyse de graphe : parcours, accessibilité, cycles", analyse.AnalyseMixin, "ExtendedFA", None,
     "Algorithmes écrits une seule fois au niveau ``FA`` : ils s'appliquent aux DFA, NFA et GNFA."),
    ("Transformations structurelles", structure.StructureMixin, "ExtendedFA", None,
     "Sous-automate, émondage, complétion, renversement, langages préfixes clos."),
    ("Mots et simulation", mots.MotsMixin, "ExtendedFA", None,
     "ε-fermeture, traces d'exécution et plus courts mots acceptés."),
    ("Relations entre automates", relations.RelationsMixin, "ExtendedFA", None,
     "Produit cartésien, inclusion, équivalence, isomorphisme, produit synchronisé."),
    ("Minimisation", minimisation.MinimisationMixin, "ExtendedFA", None,
     "Table des paires, classes de Myhill–Nerode, algorithmes de Moore et de Brzozowski."),
    ("Conversions vers les expressions rationnelles", conversions.ConversionMixin, "ExtendedFA", None,
     "Élimination d'états, lemme d'Arden, passage par un automate généralisé."),
    ("Grammaires (côté automate)", grammaire.GrammaireMixin, "ExtendedFA", None,
     "Conversion d'un automate en grammaire linéaire à droite."),
    ("Algèbre : quotients, Myhill–Nerode, monoïdes, morphismes", algebre.AlgebreMixin, "ExtendedFA", None,
     "Quotients, automate résiduel, monoïde syntaxique, morphismes d'automates."),
    ("Classe TransitionMonoid", algebre.TransitionMonoid, "TransitionMonoid", None,
     "Objet renvoyé par ``transition_monoid()`` et ``syntactic_monoid()``."),
    ("Visualisation et exports", visualisation.VisualisationMixin, "ExtendedFA", None,
     "DOT, SVG, PNG, PDF (Graphviz) et TikZ (sans Graphviz)."),
    ("Spécialisations : ExtendedFA (alias)", ExtendedFA, "ExtendedFA", None,
     "Alias de nommage communs à tous les types d'automates."),
    ("Spécialisations : ExtendedDFA", ExtendedDFA, "ExtendedDFA", None,
     "Méthodes propres aux automates déterministes."),
    ("Spécialisations : ExtendedNFA", ExtendedNFA, "ExtendedNFA", None,
     "Méthodes propres aux automates non déterministes (transitions ε, grammaires)."),
    ("Spécialisations : ExtendedGNFA", ExtendedGNFA, "ExtendedGNFA", None,
     "Élimination d'états d'un automate généralisé."),
    ("Expressions rationnelles : fonctions", regex_ast, None, "functions",
     "Constructeurs intelligents et analyseur syntaxique (module ``automata_extensions.regex.ast``)."),
    ("Expressions rationnelles : classe Regex", regex_ast.Regex, "Regex", None,
     "Nœuds de l'arbre syntaxique : dérivées de Brzozowski, Thompson, conversion en DFA."),
    ("Systèmes d'équations et lemme d'Arden", equations.EquationSystem, "EquationSystem", None,
     "Système ``X_q = Σ c(q,t) X_t + k(q)`` associé à un automate."),
    ("Lemme d'Arden", equations, None, "functions", "Fonction ``arden_lemma``."),
    ("Grammaires : classe Grammar", grammar_mod.Grammar, "Grammar", None,
     "Grammaires linéaires à droite : lecture, simplification, conversion en NFA, dérivations."),
    ("Grammaires : classe ParseTree", grammar_mod.ParseTree, "ParseTree", None,
     "Arbre de dérivation."),
    ("Génération d'exercices", exercices, None, "functions",
     "Automates et expressions aléatoires, exercices avec correction."),
    ("Utilitaires", utils, None, "functions", "Tri déterministe des états, noms, états frais."),
]


class Doc(BaseDocTemplate):
    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        self._compteur = 0

    def beforeDocument(self):
        self._compteur = 0  # les clés de signets doivent être identiques à chaque passe

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name in ("H1", "H2"):
            niveau = 0 if flowable.style.name == "H1" else 1
            texte = flowable.getPlainText()
            cle = f"h{self._compteur}"
            self._compteur += 1
            self.canv.bookmarkPage(cle)
            self.canv.addOutlineEntry(texte, cle, niveau, closed=True)
            self.notify("TOCEntry", (niveau, texte, self.page, cle))


def pied(canvas, doc):
    canvas.saveState()
    canvas.setFont("Sans", 7.5)
    canvas.setFillColor(colors.HexColor("#666666"))
    canvas.drawString(2 * cm, 1.2 * cm, "automata-extensions — documentation de référence")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"page {doc.page}")
    canvas.restoreState()


def construire() -> int:
    erreurs, vus = [], set()
    story = []
    # ---- couverture ----
    story += [Spacer(1, 6 * cm), Paragraph("automata-extensions", S["title"]), Spacer(1, 10),
              Paragraph("Documentation de référence", S["subtitle"]), Spacer(1, 24),
              Paragraph("Extension de la bibliothèque <b>automata-lib 9.2.0</b><br/>"
                        "automates finis, expressions rationnelles, grammaires", S["subtitle"]),
              Spacer(1, 40), Paragraph(AUTEUR, S["subtitle"]),
              Paragraph("L2 Informatique — INF352 « Automates et langages »", S["subtitle"]),
              Paragraph(datetime.date.today().strftime("%d/%m/%Y"), S["subtitle"]),
              NextPageTemplate("main"), PageBreak()]
    # ---- table des matières ----
    toc = TableOfContents()
    toc.levelStyles = [S["toc0"], S["toc1"]]
    story += [Paragraph("Table des matières", S["H1x"]), toc, PageBreak()]
    # ---- introduction ----
    intro = [
        Paragraph("Introduction", S["H1"]),
        *paragraphs(
            "Ce document décrit toutes les classes, fonctions et méthodes publiques de "
            "<b>automata-extensions</b>. Chaque élément est présenté avec sa signature, sa description, "
            "sa complexité et un <b>exemple minimal exécutable</b> : le code est à copier-coller tel quel "
            "et la sortie affichée est la sortie réelle, obtenue lors de la génération de ce document "
            "(<font face='Mono' size='8'>python docs/generate_documentation.py</font>).", raw=True),
        Paragraph("Conventions", S["label"]),
        *paragraphs(
            "Les automates sont immuables : aucune méthode ne modifie <font face='Mono' size='8'>self</font>, "
            "une transformation renvoie un nouvel automate, ce qui permet d'enchaîner les appels "
            "(<font face='Mono' size='8'>dfa.trim().minimize().to_regex()</font>). Les prédicats s'appellent "
            "<font face='Mono' size='8'>is_*</font>, les conversions <font face='Mono' size='8'>to_*</font>. "
            "Les algorithmes communs sont écrits une seule fois dans la classe de base "
            "<font face='Mono' size='8'>ExtendedFA</font> (voir les chapitres 1 à 11) et sont donc disponibles "
            "pour <font face='Mono' size='8'>ExtendedDFA</font>, <font face='Mono' size='8'>ExtendedNFA</font> "
            "et <font face='Mono' size='8'>ExtendedGNFA</font>. Dans les exemples, "
            "<font face='Mono' size='8'>DFA</font> et <font face='Mono' size='8'>NFA</font> désignent "
            "<font face='Mono' size='8'>ExtendedDFA</font> et <font face='Mono' size='8'>ExtendedNFA</font>.", raw=True),
        Paragraph("Installation", S["label"]),
        Preformatted("pip install -e .        # depuis la racine du dépôt\n"
                     "python -m pytest        # 608 tests", S["code"]),
        Paragraph("Automates utilisés dans les exemples", S["label"]),
        *paragraphs("Tous les exemples de ce document s'exécutent dans l'environnement défini par le code "
                    "ci-dessous (automates des cours et TD d'INF352)."),
        Preformatted(wrap(SETUP + IMPORTS_EXTRA), S["code"]),
        PageBreak(),
    ]
    story += intro
    # ---- chapitres ----
    total = 0
    for num, (titre, source, prefixe, mode, resume) in enumerate(PLAN, start=1):
        story += [Paragraph(f"{num}. {titre}", S["H1"]), *paragraphs(resume)]
        elements = fonctions(source) if mode == "functions" else membres(source)
        for nom, obj, doc in elements:
            cle = nom if mode == "functions" else f"{prefixe}.{nom}"
            titre_m = nom if prefixe in (None, "ExtendedFA", "TransitionMonoid") or mode == "functions" else cle
            if cle not in EX:
                erreurs.append(f"exemple manquant : {cle}")
                continue
            vus.add(cle)
            try:
                code, sortie = run_example(cle)
            except Exception as exc:  # un exemple cassé doit faire échouer la génération
                erreurs.append(f"{cle} : {type(exc).__name__}: {exc}")
                continue
            total += 1
            bloc = [CondPageBreak(5.5 * cm), Paragraph(titre_m, S["H2"]),
                    Paragraph(esc(signature(obj, nom)), S["sig"])]
            bloc += doc_flowables(doc or "")
            bloc += [Paragraph("Exemple", S["label"]), Preformatted(wrap(code), S["code"])]
            if sortie:
                bloc += [Preformatted(wrap(sortie), S["out"])]
            story += bloc
        story.append(PageBreak())
    inutilises = sorted(set(EX) - vus)
    if inutilises:
        erreurs.append("exemples sans élément correspondant : " + ", ".join(inutilises))
    if erreurs:
        raise SystemExit("ERREURS :\n  " + "\n  ".join(erreurs))

    doc = Doc(SORTIE, pagesize=A4, title="automata-extensions — documentation de référence",
              author=AUTEUR, subject="Extension d'automata-lib 9.2.0",
              leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=2 * cm)
    cadre = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f")
    doc.addPageTemplates([PageTemplate("cover", [cadre]), PageTemplate("main", [cadre], onPage=pied)])
    doc.multiBuild(story)
    return total


if __name__ == "__main__":
    n = construire()
    print(f"{n} éléments documentés -> {SORTIE}")

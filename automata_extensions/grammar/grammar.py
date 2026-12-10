"""Grammaires régulières (linéaires à droite) et grammaires non récursives.

Une :class:`Grammar` est un ensemble de règles ``A -> α`` où ``α`` est une
suite de symboles : non-terminaux (``str``) ou terminaux (:class:`Term`).
Le module fournit :

* l'écriture et la lecture textuelle des grammaires (``S -> a S | b | ε``) ;
* la simplification (:meth:`Grammar.simplify`) : suppression des symboles
  inutiles, élimination des ε-règles, fusion des non-terminaux équivalents ;
* la conversion grammaire → NFA (:meth:`Grammar.to_nfa`) ;
* les dérivations et arbres de dérivation pour les grammaires linéaires à droite.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from itertools import combinations
from typing import Dict, FrozenSet, Iterable, List, Optional, Sequence, Tuple, Union

from automata_extensions.utils import EPSILON, natural_key


@dataclass(frozen=True)
class Term:
    """Symbole terminal (une lettre)."""

    char: str

    def __str__(self) -> str:
        return self.char


Symbol = Union[str, Term]  # str = non-terminal
Rhs = Tuple[Symbol, ...]  # () = ε

_EPS_WORDS = {"ε", "eps", "epsilon", "λ", "lambda", "ϵ"}


def _rhs_text(rhs: Rhs) -> str:
    return " ".join(str(s) for s in rhs) if rhs else "ε"


@dataclass(frozen=True)
class ParseTree:
    """Arbre de dérivation : étiquette + enfants (feuilles = terminaux)."""

    label: str
    children: Tuple["ParseTree", ...] = ()

    def to_text(self) -> str:
        """Dessin ASCII de l'arbre."""
        lines = [self.label]

        def walk(node: "ParseTree", prefix: str) -> None:
            for i, child in enumerate(node.children):
                last = i == len(node.children) - 1
                lines.append(prefix + ("└── " if last else "├── ") + child.label)
                walk(child, prefix + ("    " if last else "│   "))

        walk(self, "")
        return "\n".join(lines)

    def to_dot(self) -> str:
        """Description Graphviz (DOT) de l'arbre."""
        out = ["digraph tree {", "  node [shape=plaintext];"]
        counter = [0]

        def walk(node: "ParseTree") -> int:
            my = counter[0]
            counter[0] += 1
            label = node.label.replace('"', '\\"')
            out.append(f'  n{my} [label="{label}"];')
            for child in node.children:
                c = walk(child)
                out.append(f"  n{my} -> n{c};")
            return my

        walk(self)
        out.append("}")
        return "\n".join(out)

    def __str__(self) -> str:
        return self.to_text()


class Grammar:
    """Grammaire hors-contexte restreinte aux usages réguliers.

    Parameters
    ----------
    start : str
        Axiome.
    productions : mapping
        Non-terminal → liste de membres droits (tuples de symboles).
    """

    def __init__(self, start: str, productions: Dict[str, Sequence[Rhs]]):
        self.start = start
        self.productions: Dict[str, List[Rhs]] = {
            nt: list(dict.fromkeys(tuple(r) for r in rules)) for nt, rules in productions.items()
        }
        self.productions.setdefault(start, [])

    # ------------------------------------------------------------------
    @property
    def nonterminals(self) -> FrozenSet[str]:
        """Ensemble des non-terminaux."""
        return frozenset(self.productions)

    @property
    def terminals(self) -> FrozenSet[str]:
        """Ensemble des lettres terminales utilisées."""
        return frozenset(
            s.char
            for rules in self.productions.values()
            for r in rules
            for s in r
            if isinstance(s, Term)
        )

    def _order(self) -> List[str]:
        others = sorted((n for n in self.productions if n != self.start), key=natural_key)
        return [self.start] + others

    def __str__(self) -> str:
        lines = []
        for nt in self._order():
            rules = self.productions[nt]
            body = " | ".join(_rhs_text(r) for r in rules) if rules else "∅"
            lines.append(f"{nt} -> {body}")
        return "\n".join(lines)

    def __repr__(self) -> str:
        return f"Grammar(start={self.start!r},\n{self}\n)"

    # ------------------------------------------------------------------
    # Lecture
    # ------------------------------------------------------------------
    @classmethod
    def from_string(cls, text: str) -> "Grammar":
        """Lit une grammaire écrite ligne par ligne.

        Format : ``A -> α | β | ε`` (la flèche peut aussi s'écrire ``→``).  Une
        ligne optionnelle ``N: A B C`` déclare les non-terminaux ; sinon les
        non-terminaux sont les membres gauches des règles.  Les terminaux sont
        les caractères qui ne forment pas un nom de non-terminal (reconnu par
        plus long préfixe) ; les noms peuvent être collés (``GNGV``).  Le
        premier membre gauche est l'axiome.

        Raises
        ------
        ValueError
            Si aucune règle n'est trouvée.

        Examples
        --------
        >>> g = Grammar.from_string("S -> aS | b")
        >>> print(g)
        S -> a S | b
        """
        declared: List[str] = []
        raw: List[Tuple[str, str]] = []
        for line in text.splitlines():
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            if re.match(r"^N\s*:", line):
                declared += line.split(":", 1)[1].split()
                continue
            m = re.match(r"^(\S+)\s*(?:->|→)\s*(.*)$", line)
            if not m:
                raise ValueError(f"ligne de grammaire invalide : {line!r}")
            raw.append((m.group(1), m.group(2)))
        if not raw:
            raise ValueError("grammaire vide")
        nts = set(declared) | {lhs for lhs, _ in raw}
        by_length = sorted(nts, key=lambda n: -len(n))

        def tokenize(piece: str) -> Rhs:
            out: List[Symbol] = []
            i = 0
            while i < len(piece):
                for name in by_length:
                    if piece.startswith(name, i):
                        out.append(name)
                        i += len(name)
                        break
                else:
                    out.append(Term(piece[i]))
                    i += 1
            return tuple(out)

        productions: Dict[str, List[Rhs]] = {}
        for lhs, rhs_text in raw:
            rules = productions.setdefault(lhs, [])
            for alt in rhs_text.split("|"):
                tokens = alt.split()
                if not tokens or (len(tokens) == 1 and tokens[0] in _EPS_WORDS):
                    rules.append(())
                else:
                    rules.append(tuple(sym for tok in tokens for sym in tokenize(tok)))
        for nt in nts:
            productions.setdefault(nt, [])
        return cls(raw[0][0], productions)

    # ------------------------------------------------------------------
    # Analyse
    # ------------------------------------------------------------------
    def nullable_nonterminals(self) -> FrozenSet[str]:
        """Non-terminaux qui dérivent le mot vide (point fixe).

        Complexity
        ----------
        O(|G|²) dans le pire cas.
        """
        nullable: set = set()
        changed = True
        while changed:
            changed = False
            for nt, rules in self.productions.items():
                if nt not in nullable and any(
                    all(isinstance(s, str) and s in nullable for s in r) for r in rules
                ):
                    nullable.add(nt)
                    changed = True
        return frozenset(nullable)

    def productive_nonterminals(self) -> FrozenSet[str]:
        """Non-terminaux qui dérivent au moins un mot terminal (point fixe)."""
        productive: set = set()
        changed = True
        while changed:
            changed = False
            for nt, rules in self.productions.items():
                if nt not in productive and any(
                    all(isinstance(s, Term) or s in productive for s in r) for r in rules
                ):
                    productive.add(nt)
                    changed = True
        return frozenset(productive)

    def reachable_nonterminals(self) -> FrozenSet[str]:
        """Non-terminaux accessibles depuis l'axiome."""
        seen = {self.start}
        stack = [self.start]
        while stack:
            nt = stack.pop()
            for r in self.productions.get(nt, ()):
                for s in r:
                    if isinstance(s, str) and s not in seen:
                        seen.add(s)
                        stack.append(s)
        return frozenset(seen)

    def is_right_linear(self) -> bool:
        """Toutes les règles sont de la forme ``A -> w`` ou ``A -> w B`` (w terminal)."""
        return all(
            all(isinstance(s, Term) for s in r[:-1])
            for rules in self.productions.values()
            for r in rules
        )

    # ------------------------------------------------------------------
    # Simplification
    # ------------------------------------------------------------------
    def _remove_useless(self) -> "Grammar":
        productive = self.productive_nonterminals()
        kept = {
            nt: [r for r in rules if all(isinstance(s, Term) or s in productive for s in r)]
            for nt, rules in self.productions.items()
            if nt in productive or nt == self.start
        }
        g = Grammar(self.start, kept)
        reach = g.reachable_nonterminals()
        return Grammar(self.start, {nt: r for nt, r in g.productions.items() if nt in reach})

    def _eliminate_epsilon(self) -> "Grammar":
        nullable = self.nullable_nonterminals()
        new: Dict[str, List[Rhs]] = {}
        for nt, rules in self.productions.items():
            direct = [r for r in rules if r]
            variants: List[Rhs] = []
            for r in direct:
                positions = [i for i, s in enumerate(r) if isinstance(s, str) and s in nullable]
                for k in range(1, len(positions) + 1):
                    for drop in combinations(positions, k):
                        v = tuple(s for i, s in enumerate(r) if i not in drop)
                        if v:
                            variants.append(v)
            rules_out = list(dict.fromkeys(direct + variants))
            if nt == self.start and nt in nullable:
                rules_out.append(())
            new[nt] = rules_out
        return Grammar(self.start, new)

    def _merge_equivalent(self) -> "Grammar":
        g = self
        while True:
            groups: Dict[FrozenSet[Rhs], List[str]] = {}
            for nt, rules in g.productions.items():
                groups.setdefault(frozenset(rules), []).append(nt)
            rep: Dict[str, str] = {}
            for members in groups.values():
                if len(members) < 2:
                    continue
                members = sorted(members, key=natural_key)
                keep = g.start if g.start in members else members[-1]
                for m in members:
                    if m != keep:
                        rep[m] = keep
            if not rep:
                return g

            def remap(s):
                return rep.get(s, s) if isinstance(s, str) else s

            g = Grammar(
                rep.get(g.start, g.start),
                {
                    nt: [tuple(remap(s) for s in r) for r in rules]
                    for nt, rules in g.productions.items()
                    if nt not in rep
                },
            )

    def simplify(
        self, eliminate_epsilon: bool = False, merge_equivalent: bool = False
    ) -> "Grammar":
        """Simplifie la grammaire sans changer son langage.

        1. suppression des non-terminaux improductifs et inaccessibles ;
        2. (``eliminate_epsilon``) suppression des ε-règles : pour chaque règle
           on ajoute les variantes où des non-terminaux annulables sont omis ;
           ``S -> ε`` n'est conservée que si l'axiome est annulable ;
        3. (``merge_equivalent``) fusion des non-terminaux ayant exactement les
           mêmes règles, jusqu'à stabilité ; l'axiome est toujours conservé.

        Returns
        -------
        Grammar
            Une nouvelle grammaire.

        Complexity
        ----------
        O(|G|²) environ.
        """
        g = self._remove_useless()
        if eliminate_epsilon:
            g = g._eliminate_epsilon()._remove_useless()
        if merge_equivalent:
            g = g._merge_equivalent()._remove_useless()
        return g

    # ------------------------------------------------------------------
    # Conversion en NFA
    # ------------------------------------------------------------------
    def to_nfa(self, input_symbols: Optional[Iterable[str]] = None):
        """Construit un NFA reconnaissant le langage de la grammaire.

        Les non-terminaux deviennent des états ; une règle ``A -> a b B`` crée
        un chemin ``A -a-> A_1 -b-> B`` ; les règles sans non-terminal final
        mènent à l'état final ``accept``.  Les non-terminaux qui apparaissent au
        milieu d'une règle (``S -> A B``) sont recopiés (« inlining »), ce qui
        suppose qu'ils ne sont pas récursifs ; seule la récursivité à droite
        est acceptée.

        Parameters
        ----------
        input_symbols : iterable of str, optional
            Alphabet de l'automate.  Par défaut, les lettres terminales de la
            grammaire ; à préciser pour comparer avec un automate sur un
            alphabet plus grand.

        Returns
        -------
        ExtendedNFA
            Langage vide : un seul état ``q0``.

        Raises
        ------
        ValueError
            Si la grammaire n'est pas régulière sous cette forme (récursivité
            au milieu d'une règle, ou à gauche).
        """
        from automata_extensions.fa.nfa import ExtendedNFA

        g = self._remove_useless()
        alphabet = self.terminals | frozenset(input_symbols or ())
        if not g.productions.get(g.start):
            return ExtendedNFA._build(
                states={"q0"},
                input_symbols=alphabet,
                edges=[],
                initial_state="q0",
                final_states=set(),
            )
        used: set = set()
        counters: Dict[str, int] = {}

        def new_name(base: str, plain: bool = False) -> str:
            if plain and base not in used:
                used.add(base)
                return base
            while True:
                counters[base] = counters.get(base, 0) + 1
                name = f"{base}_{counters[base]}"
                if name not in used:
                    used.add(name)
                    return name

        edges: List[Tuple[str, str, str]] = []
        accept = new_name("accept", plain=True)

        def build(
            nt: str, entry: str, exit_: str, ctx: Dict[str, str], stack: Tuple[str, ...]
        ) -> None:
            for rhs in g.productions[nt]:
                seq(nt, rhs, entry, exit_, ctx, stack)

        def seq(owner, rhs, cur, exit_, ctx, stack) -> None:
            if not rhs:
                edges.append((cur, EPSILON, exit_))
                return
            n = len(rhs)
            skip_last = False
            for i, sym in enumerate(rhs):
                last = i == n - 1
                if skip_last and last:
                    break
                if isinstance(sym, Term):
                    pending = None
                    if last:
                        nxt = exit_
                    elif i == n - 2 and isinstance(rhs[-1], str):
                        tail = rhs[-1]
                        if tail in ctx:
                            nxt = ctx[tail]
                        else:
                            nxt = ctx[tail] = new_name(tail, plain=True)
                            pending = tail
                        skip_last = True
                    else:
                        nxt = new_name(owner)
                    edges.append((cur, sym.char, nxt))
                    if pending:
                        build(pending, nxt, exit_, ctx, stack)
                    cur = nxt
                else:
                    if last:
                        if sym in ctx:
                            edges.append((cur, EPSILON, ctx[sym]))
                        else:
                            ctx[sym] = new_name(sym, plain=True)
                            edges.append((cur, EPSILON, ctx[sym]))
                            build(sym, ctx[sym], exit_, ctx, stack)
                    else:
                        if sym in stack:
                            raise ValueError(
                                f"récursivité non terminale sur {sym!r} : grammaire non supportée"
                            )
                        entry = new_name(sym, plain=True)
                        nxt = new_name(owner)
                        edges.append((cur, EPSILON, entry))
                        build(sym, entry, nxt, {sym: entry}, stack + (sym,))
                        cur = nxt

        start_state = new_name(g.start, plain=True)
        build(g.start, start_state, accept, {g.start: start_state}, ())
        states = {s for e in edges for s in (e[0], e[2])} | {start_state, accept}
        return ExtendedNFA._build(
            states=states,
            input_symbols=alphabet,
            edges=edges,
            initial_state=start_state,
            final_states={accept},
        )

    # ------------------------------------------------------------------
    # Dérivations
    # ------------------------------------------------------------------
    def _derive(self, word: str) -> Optional[List[Tuple[str, Rhs]]]:
        """Règles ``(non-terminal, membre droit)`` dérivant ``word`` (linéaire à droite)."""
        if not self.is_right_linear():
            raise ValueError("dérivation implémentée pour les grammaires linéaires à droite")
        failed: set = set()
        active: set = set()

        def go(nt: str, i: int) -> Optional[List[Tuple[str, Rhs]]]:
            if (nt, i) in failed or (nt, i) in active:
                return None
            active.add((nt, i))
            for rhs in self.productions[nt]:
                terms = [s for s in rhs if isinstance(s, Term)]
                k = len(terms)
                if [t.char for t in terms] != list(word[i : i + k]):
                    continue
                tail = rhs[-1] if rhs and isinstance(rhs[-1], str) else None
                if tail is None:
                    if i + k == len(word):
                        active.discard((nt, i))
                        return [(nt, rhs)]
                else:
                    sub = go(tail, i + k)
                    if sub is not None:
                        active.discard((nt, i))
                        return [(nt, rhs)] + sub
            active.discard((nt, i))
            failed.add((nt, i))
            return None

        return go(self.start, 0)

    def derivation(self, word: str) -> Optional[List[str]]:
        """Dérivation gauche de ``word`` sous forme de formes sententielles.

        Returns
        -------
        list of str or None
            ``['S', 'a S', 'a b']`` par exemple ; ``None`` si ``word`` n'est
            pas engendré.

        Complexity
        ----------
        O(|mot| · |G|).
        """
        steps = self._derive(word)
        if steps is None:
            return None
        forms = [self.start]
        prefix: List[str] = []
        for nt, rhs in steps:
            prefix += [str(s) for s in rhs if isinstance(s, Term)]
            tail = rhs[-1] if rhs and isinstance(rhs[-1], str) else None
            forms.append(" ".join(prefix + ([tail] if tail else [])) or "ε")
        return forms

    def parse_tree(self, word: str) -> Optional[ParseTree]:
        """Arbre de dérivation de ``word`` (``None`` si ``word`` n'est pas engendré)."""
        steps = self._derive(word)
        if steps is None:
            return None

        def build(index: int) -> ParseTree:
            nt, rhs = steps[index]
            children = []
            for s in rhs:
                if isinstance(s, Term):
                    children.append(ParseTree(s.char))
                else:
                    children.append(build(index + 1))
            if not rhs:
                children.append(ParseTree("ε"))
            return ParseTree(nt, tuple(children))

        return build(0)

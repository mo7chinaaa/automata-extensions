"""Arbre syntaxique des expressions rationnelles, dérivées de Brzozowski.

Les expressions sont des objets immuables.  Les constructeurs intelligents
:func:`union`, :func:`concat` et :func:`star` appliquent à chaque construction
des simplifications algébriques (ε neutre pour la concaténation, ∅ absorbant,
``(r*)* = r*``, union aplatie, triée et sans doublons...).  Ces
simplifications garantissent que l'ensemble des dérivées d'une expression est
fini, ce qui permet la conversion directe expression → DFA.

La syntaxe textuelle est celle d'automata-lib : ``|`` (union), juxtaposition
(concaténation), ``*``, ``+``, ``?`` et ``()`` pour ε.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import FrozenSet, Iterable, Optional, Tuple

#: Caractères réservés de la syntaxe d'automata-lib (à protéger par ``\``).
RESERVED = frozenset(" )?|(\t+}*.[{&^]")


class Regex:
    """Classe de base des nœuds d'expressions rationnelles."""

    __slots__ = ()

    def nullable(self) -> bool:
        """Indique si le mot vide appartient au langage.

        Complexity
        ----------
        O(taille de l'expression).
        """
        raise NotImplementedError

    def derivative(self, symbol: str) -> "Regex":
        """Dérivée de Brzozowski par rapport à ``symbol``.

        ``a⁻¹L = { w | aw ∈ L }``.

        Complexity
        ----------
        O(taille de l'expression).
        """
        raise NotImplementedError

    def symbols(self) -> FrozenSet[str]:
        """Ensemble des symboles apparaissant dans l'expression."""
        raise NotImplementedError

    def size(self) -> int:
        """Nombre de nœuds de l'arbre."""
        raise NotImplementedError

    def simplify(self) -> "Regex":
        """Renvoie l'expression reconstruite avec les constructeurs intelligents."""
        return self

    # -- affichage -----------------------------------------------------
    def _prec(self) -> int:
        """Précédence : 0 union, 1 concaténation, 2 postfixe, 3 atome."""
        return 3

    def __str__(self) -> str:  # pragma: no cover - redéfini
        raise NotImplementedError

    # -- opérations de haut niveau ------------------------------------
    def derivative_word(self, word: Iterable[str]) -> "Regex":
        """Dérivée par rapport à un mot (suite de symboles)."""
        r = self
        for a in word:
            r = r.derivative(a)
        return r

    def matches(self, word: Iterable[str]) -> bool:
        """Teste l'appartenance d'un mot au langage par dérivations successives.

        Complexity
        ----------
        O(|mot| · taille de l'expression).
        """
        return self.derivative_word(word).nullable()

    def to_dfa(self, input_symbols: Optional[Iterable[str]] = None):
        """Construit directement le DFA (complet) de Brzozowski.

        Les états sont les dérivées successives de l'expression, nommées par
        leur écriture textuelle (``∅`` pour le langage vide).

        Parameters
        ----------
        input_symbols : iterable of str, optional
            Alphabet.  Par défaut, les symboles de l'expression.

        Returns
        -------
        ExtendedDFA
            Un DFA complet reconnaissant le langage de l'expression.

        Complexity
        ----------
        O(n · |Σ| · taille) où n est le nombre de dérivées distinctes.
        """
        from automata_extensions.fa.dfa import ExtendedDFA

        alphabet = frozenset(input_symbols) if input_symbols is not None else self.symbols()

        def name_of(r: "Regex") -> str:
            return "∅" if isinstance(r, Empty) else str(r)

        initial = self
        seen = {initial}
        queue = [initial]
        edges = []
        while queue:
            r = queue.pop(0)
            for a in sorted(alphabet):
                d = r.derivative(a)
                edges.append((name_of(r), a, name_of(d)))
                if d not in seen:
                    seen.add(d)
                    queue.append(d)
        states = {name_of(r) for r in seen}
        finals = {name_of(r) for r in seen if r.nullable()}
        return ExtendedDFA._build(
            states=states,
            input_symbols=alphabet,
            edges=edges,
            initial_state=name_of(initial),
            final_states=finals,
        )

    def to_nfa(self, input_symbols: Optional[Iterable[str]] = None):
        """Construction de Thompson : NFA (avec transitions ε) de l'expression.

        Chaque opérateur ajoute au plus deux états et un nombre constant de
        transitions ε ; l'automate obtenu a un seul état initial et un seul état
        final, donc au plus ``2·taille`` états.

        Returns
        -------
        ExtendedNFA
            États numérotés ``0, 1, 2...``.

        Complexity
        ----------
        O(taille de l'expression).

        References
        ----------
        Thompson, K. (1968). Regular expression search algorithm.
        """
        from automata_extensions.fa.nfa import ExtendedNFA

        alphabet = frozenset(input_symbols) if input_symbols is not None else self.symbols()
        counter = iter(range(10**9))
        edges = []

        def build(r: "Regex"):
            s, t = next(counter), next(counter)
            if isinstance(r, Epsilon):
                edges.append((s, "", t))
            elif isinstance(r, Symbol):
                edges.append((s, r.char, t))
            elif isinstance(r, Union):
                for child in r.items:
                    cs, ct = build(child)
                    edges.extend([(s, "", cs), (ct, "", t)])
            elif isinstance(r, Concat):
                previous = s
                for child in r.items:
                    cs, ct = build(child)
                    edges.append((previous, "", cs))
                    previous = ct
                edges.append((previous, "", t))
            elif isinstance(r, Star):
                cs, ct = build(r.item)
                edges.extend([(s, "", t), (s, "", cs), (ct, "", cs), (ct, "", t)])
            return s, t  # Empty : deux états sans transition

        start, accept = build(self)
        states = {q for e in edges for q in (e[0], e[2])} | {start, accept}
        return ExtendedNFA._build(
            states=states,
            input_symbols=alphabet,
            edges=edges,
            initial_state=start,
            final_states={accept},
        )


@dataclass(frozen=True)
class Empty(Regex):
    """Le langage vide ∅."""

    def nullable(self):
        return False

    def derivative(self, symbol):
        return self

    def symbols(self):
        return frozenset()

    def size(self):
        return 1

    def __str__(self):
        return "∅"


@dataclass(frozen=True)
class Epsilon(Regex):
    """Le langage {ε}."""

    def nullable(self):
        return True

    def derivative(self, symbol):
        return EMPTY

    def symbols(self):
        return frozenset()

    def size(self):
        return 1

    def __str__(self):
        return "()"


@dataclass(frozen=True)
class Symbol(Regex):
    """Une lettre."""

    char: str

    def nullable(self):
        return False

    def derivative(self, symbol):
        return EPS if symbol == self.char else EMPTY

    def symbols(self):
        return frozenset({self.char})

    def size(self):
        return 1

    def __str__(self):
        return "\\" + self.char if self.char in RESERVED or self.char == "\\" else self.char


@dataclass(frozen=True)
class Union(Regex):
    """Union de deux expressions ou plus (aplatie, triée, sans doublon)."""

    items: Tuple[Regex, ...]

    def nullable(self):
        return any(i.nullable() for i in self.items)

    def derivative(self, symbol):
        return union(*(i.derivative(symbol) for i in self.items))

    def symbols(self):
        return frozenset().union(*(i.symbols() for i in self.items))

    def size(self):
        return 1 + sum(i.size() for i in self.items)

    def simplify(self):
        return union(*(i.simplify() for i in self.items))

    def _optional_body(self) -> Optional[Regex]:
        """Si l'union contient ε, renvoie le reste ``x`` (écrit ``x?``)."""
        if EPS in self.items:
            return union(*(i for i in self.items if i != EPS))
        return None

    def _prec(self):
        return 2 if self._optional_body() is not None else 0

    def __str__(self):
        body = self._optional_body()
        if body is not None:
            s = str(body)
            return s + "?" if body._prec() == 3 else f"({s})?"
        return "|".join(str(i) for i in self.items)


@dataclass(frozen=True)
class Concat(Regex):
    """Concaténation de deux expressions ou plus."""

    items: Tuple[Regex, ...]

    def nullable(self):
        return all(i.nullable() for i in self.items)

    def symbols(self):
        return frozenset().union(*(i.symbols() for i in self.items))

    def size(self):
        return 1 + sum(i.size() for i in self.items)

    def simplify(self):
        return concat(*(i.simplify() for i in self.items))

    def _prec(self):
        return 1

    def derivative(self, symbol):
        head, rest = self.items[0], concat(*self.items[1:])
        first = concat(head.derivative(symbol), rest)
        return union(first, rest.derivative(symbol)) if head.nullable() else first

    def __str__(self):
        return "".join(str(i) if i._prec() >= 1 else f"({i})" for i in self.items)


@dataclass(frozen=True)
class Star(Regex):
    """Étoile de Kleene."""

    item: Regex

    def nullable(self):
        return True

    def derivative(self, symbol):
        return concat(self.item.derivative(symbol), self)

    def symbols(self):
        return self.item.symbols()

    def size(self):
        return 1 + self.item.size()

    def simplify(self):
        return star(self.item.simplify())

    def _prec(self):
        return 2

    def __str__(self):
        s = str(self.item)
        return s + "*" if self.item._prec() == 3 else f"({s})*"


EMPTY = Empty()
EPS = Epsilon()


def _sort_key(r: Regex) -> Tuple[int, str]:
    return (r.size(), str(r))


def union(*items: Regex) -> Regex:
    """Union avec simplifications (∅ neutre, doublons, ε absorbé si nullable).

    Complexity
    ----------
    O(k log k) pour k opérandes.
    """
    flat = []
    for it in items:
        if isinstance(it, Union):
            flat.extend(it.items)
        elif not isinstance(it, Empty):
            flat.append(it)
    uniq = list(dict.fromkeys(flat))
    if EPS in uniq and any(i != EPS and i.nullable() for i in uniq):
        uniq.remove(EPS)
    if not uniq:
        return EMPTY
    if len(uniq) == 1:
        return uniq[0]
    return Union(tuple(sorted(uniq, key=_sort_key)))


def concat(*items: Regex) -> Regex:
    """Concaténation avec simplifications (ε neutre, ∅ absorbant, ``x*x* = x*``)."""
    flat = []
    for it in items:
        if isinstance(it, Empty):
            return EMPTY
        if isinstance(it, Epsilon):
            continue
        flat.extend(it.items if isinstance(it, Concat) else [it])
    merged = []
    for it in flat:
        if merged and isinstance(it, Star) and merged[-1] == it:
            continue
        merged.append(it)
    if not merged:
        return EPS
    return merged[0] if len(merged) == 1 else Concat(tuple(merged))


def star(r: Regex) -> Regex:
    """Étoile avec simplifications (``∅* = ε* = ε``, ``(x*)* = x*``, ``(ε|x)* = x*``)."""
    if isinstance(r, (Empty, Epsilon)):
        return EPS
    if isinstance(r, Star):
        return r
    if isinstance(r, Union):
        inner = [i.item if isinstance(i, Star) else i for i in r.items if i != EPS]
        if len(inner) != len(r.items) or any(isinstance(i, Star) for i in r.items):
            return star(union(*inner))
    return Star(r)


def symbol(char: str) -> Regex:
    """Expression réduite à une lettre."""
    return Symbol(char)


# ----------------------------------------------------------------------
# Analyse syntaxique
# ----------------------------------------------------------------------
def parse(text: str) -> Regex:
    """Analyse une expression rationnelle écrite dans la syntaxe d'automata-lib.

    Parameters
    ----------
    text : str
        Expression, par exemple ``"(a|b)*abb"``.  ``()`` désigne ε.

    Returns
    -------
    Regex
        L'arbre simplifié.

    Raises
    ------
    ValueError
        Si l'expression est mal formée.

    Examples
    --------
    >>> str(parse("a(b|c)*"))
    'a(b|c)*'
    """
    pos = 0

    def peek() -> Optional[str]:
        return text[pos] if pos < len(text) else None

    def expr() -> Regex:
        nonlocal pos
        terms = [term()]
        while peek() == "|":
            pos += 1
            terms.append(term())
        return union(*terms)

    def term() -> Regex:
        factors = []
        while peek() is not None and peek() not in "|)":
            factors.append(factor())
        if not factors:
            raise ValueError(f"terme vide dans l'expression {text!r} (utiliser () pour ε)")
        return concat(*factors)

    def factor() -> Regex:
        nonlocal pos
        r = atom()
        while peek() in ("*", "+", "?"):
            op = text[pos]
            pos += 1
            r = star(r) if op == "*" else concat(r, star(r)) if op == "+" else union(EPS, r)
        return r

    def atom() -> Regex:
        nonlocal pos
        c = peek()
        if c == "(":
            pos += 1
            if peek() == ")":
                pos += 1
                return EPS
            r = expr()
            if peek() != ")":
                raise ValueError(f"parenthèse fermante manquante dans {text!r}")
            pos += 1
            return r
        if c == "\\":
            pos += 1
            if peek() is None:
                raise ValueError("échappement final invalide")
            c = text[pos]
            pos += 1
            return Symbol(c)
        if c in RESERVED:
            raise ValueError(f"caractère inattendu {c!r} à la position {pos} de {text!r}")
        pos += 1
        return Symbol(c)

    result = expr()
    if pos != len(text):
        raise ValueError(f"caractère inattendu {text[pos]!r} à la position {pos} de {text!r}")
    return result


def simplify_regex(text: str) -> str:
    """Simplifie une expression donnée sous forme de chaîne.

    Examples
    --------
    >>> simplify_regex("a(a|b)*|aa(a|b)*|aaa(a|b)*")
    'a(a|b)*'
    """
    return str(parse(text))

"""Produits d'automates et relations entre langages (inclusion, égalité, isomorphisme)."""

from __future__ import annotations

from collections import deque
from typing import Any, Callable, Dict, List, Optional, Tuple

from automata_extensions.utils import EPSILON, state_name

_MODES: Dict[str, Callable[[bool, bool], bool]] = {
    "intersection": lambda a, b: a and b,
    "union": lambda a, b: a or b,
    "difference": lambda a, b: a and not b,
    "symmetric_difference": lambda a, b: a != b,
}


class RelationsMixin:
    """Produit cartésien paresseux, inclusion, équivalence, isomorphisme."""

    def _check_same_alphabet(self, other) -> None:
        if frozenset(self.input_symbols) != frozenset(other.input_symbols):
            raise ValueError(
                "alphabets différents : "
                f"{sorted(self.input_symbols)} et {sorted(other.input_symbols)}"
            )

    def product(self, other, mode: str = "intersection"):
        """Produit cartésien paresseux de deux automates.

        Seuls les couples d'états accessibles sont construits.  Les deux
        automates sont d'abord déterminisés et complétés.

        Parameters
        ----------
        other : FA
            Second automate (même alphabet).
        mode : {'intersection', 'union', 'difference', 'symmetric_difference'}
            Condition d'acceptation d'un couple ``(p, q)``.

        Returns
        -------
        ExtendedDFA
            Un DFA complet dont les états sont des couples ``(p, q)``.

        Raises
        ------
        ValueError
            Si les alphabets diffèrent ou si ``mode`` est inconnu.

        Complexity
        ----------
        O(|Q₁| · |Q₂| · |Σ|) dans le pire cas.
        """
        from automata_extensions.fa.dfa import ExtendedDFA

        if mode not in _MODES:
            raise ValueError(f"mode inconnu {mode!r} ; choisir parmi {sorted(_MODES)}")
        a, b = self._complete_dfa(), other._complete_dfa()
        self._check_same_alphabet(other)
        accept = _MODES[mode]
        init = (a.initial_state, b.initial_state)
        seen = {init}
        queue = deque([init])
        edges = []
        while queue:
            p, q = queue.popleft()
            for s in sorted(a.input_symbols):
                nxt = (a.transitions[p][s], b.transitions[q][s])
                edges.append(((p, q), s, nxt))
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append(nxt)
        return ExtendedDFA._build(
            states=seen,
            input_symbols=a.input_symbols,
            edges=edges,
            initial_state=init,
            final_states={
                (p, q) for p, q in seen if accept(p in a.final_states, q in b.final_states)
            },
        )

    def distinguishing_word(self, other) -> Optional[str]:
        """Plus court mot accepté par un seul des deux automates (contre-exemple).

        Parcours en largeur de l'espace des couples d'états ; renvoie ``None`` si
        les langages sont égaux.

        Returns
        -------
        str or None
            Un mot de la différence symétrique des langages, de longueur minimale.

        Complexity
        ----------
        O(|Q₁| · |Q₂| · |Σ|).
        """
        a, b = self._complete_dfa(), other._complete_dfa()
        self._check_same_alphabet(other)
        init = (a.initial_state, b.initial_state)
        parent: Dict[Tuple[Any, Any], Optional[Tuple[Tuple[Any, Any], str]]] = {init: None}
        queue = deque([init])
        while queue:
            node = queue.popleft()
            p, q = node
            if (p in a.final_states) != (q in b.final_states):
                word: List[str] = []
                while parent[node] is not None:
                    node, sym = parent[node]
                    word.append(sym)
                return "".join(reversed(word))
            for s in sorted(a.input_symbols):
                nxt = (a.transitions[p][s], b.transitions[q][s])
                if nxt not in parent:
                    parent[nxt] = (node, s)
                    queue.append(nxt)
        return None

    def language_equals(self, other) -> bool:
        """Égalité de langages : ``L(A) = L(B)`` (double inclusion).

        Complexity
        ----------
        O(|Q₁| · |Q₂| · |Σ|).
        """
        return self.distinguishing_word(other) is None

    def is_equivalent(self, other) -> bool:
        """Alias de :meth:`language_equals`."""
        return self.language_equals(other)

    def language_subset(self, other) -> bool:
        """Inclusion de langages ``L(A) ⊆ L(B)`` (test du vide de ``L(A) ∩ ¬L(B)``).

        Complexity
        ----------
        O(|Q₁| · |Q₂| · |Σ|).
        """
        return self.product(other, "difference").is_empty()

    def language_disjoint(self, other) -> bool:
        """Teste ``L(A) ∩ L(B) = ∅``."""
        return self.product(other, "intersection").is_empty()

    def is_universal(self) -> bool:
        """Langage universel (``L = Σ*``) : le complément est vide.

        Complexity
        ----------
        O(|Q| · |Σ|) après déterminisation.
        """
        d = self._complete_dfa()
        return d.accessible_states() <= d.final_states

    def is_isomorphic(self, other) -> bool:
        """Isomorphisme de deux automates déterministes (modulo renommage des états).

        On parcourt simultanément les parties accessibles depuis les états
        initiaux en construisant une bijection ; elle doit respecter les
        transitions et les états finaux.

        Raises
        ------
        TypeError
            Si l'un des automates n'est pas déterministe.

        Complexity
        ----------
        O(|Q| · |Σ|).
        """
        if not (self.is_deterministic() and other.is_deterministic()):
            raise TypeError("is_isomorphic n'est défini que pour des automates déterministes")
        if frozenset(self.input_symbols) != frozenset(other.input_symbols):
            return False
        ta, tb = self._symbol_edges(), other._symbol_edges()
        fa, fb = self._finals(), other._finals()
        mapping = {self.initial_state: other.initial_state}
        used = {other.initial_state}
        queue = deque([self.initial_state])
        while queue:
            p = queue.popleft()
            q = mapping[p]
            if (p in fa) != (q in fb):
                return False
            if set(ta[p]) != set(tb[q]):
                return False
            for s, (pt,) in ta[p].items():
                (qt,) = tb[q][s]
                if pt in mapping:
                    if mapping[pt] != qt:
                        return False
                else:
                    if qt in used:
                        return False
                    mapping[pt] = qt
                    used.add(qt)
                    queue.append(pt)
        return True

    def synchronized_product(self, other):
        """Produit synchronisé de deux automates (composition de systèmes).

        Les lettres communes aux deux alphabets sont exécutées simultanément ;
        les autres lettres (et les transitions ε) sont exécutées par un seul
        automate, l'autre restant dans son état.  Un état du produit est final
        quand les deux composantes le sont.  Seuls les états accessibles sont
        construits.

        Returns
        -------
        ExtendedNFA
            États nommés ``'(p,q)'``.

        Complexity
        ----------
        O(|Q₁| · |Q₂| · (|E₁| + |E₂|)) dans le pire cas.
        """
        from automata_extensions.fa.nfa import ExtendedNFA

        self._require_symbolic()
        other._require_symbolic()
        shared = (set(self.input_symbols) & set(other.input_symbols)) - {EPSILON}
        ta, tb = self._symbol_edges(), other._symbol_edges()

        def name(p, q):
            return f"({state_name(p)},{state_name(q)})"

        init = (self.initial_state, other.initial_state)
        seen = {init}
        queue = deque([init])
        edges = []

        def push(src, a, nxt):
            edges.append((name(*src), a, name(*nxt)))
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)

        while queue:
            p, q = queue.popleft()
            for a, ps in ta[p].items():
                if a in shared:
                    for pt in ps:
                        for qt in tb[q].get(a, ()):
                            push((p, q), a, (pt, qt))
                else:
                    for pt in ps:
                        push((p, q), a, (pt, q))
            for a, qs in tb[q].items():
                if a not in shared:
                    for qt in qs:
                        push((p, q), a, (p, qt))
        fa, fb = self._finals(), other._finals()
        return ExtendedNFA._build(
            states={name(p, q) for p, q in seen},
            input_symbols=(set(self.input_symbols) | set(other.input_symbols)) - {EPSILON},
            edges=edges,
            initial_state=name(*init),
            final_states={name(p, q) for p, q in seen if p in fa and q in fb},
        )

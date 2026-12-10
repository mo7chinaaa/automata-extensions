"""Conversions automate → expression rationnelle (élimination d'états, lemme d'Arden)."""

from __future__ import annotations

import itertools
import random
from typing import Any, Dict, Iterable, Optional, Sequence, Tuple

from automata_extensions.regex.equations import EquationSystem
from automata_extensions.regex.ast import (
    EMPTY,
    EPS,
    Regex,
    Symbol,
    concat,
    parse,
    star,
    union,
)
from automata_extensions.utils import EPSILON, sorted_states

#: Au-delà de ce nombre d'états, ``*_optimum`` n'explore plus toutes les permutations.
EXHAUSTIVE_LIMIT = 6
RANDOM_ORDERS = 300


def _cost(regex: Regex) -> Tuple[int, int, str]:
    text = str(regex)
    return (len(text), regex.size(), text)


class ConversionMixin:
    """Automate → regex par élimination d'états ou par le lemme d'Arden."""

    # ------------------------------------------------------------------
    # Outils communs
    # ------------------------------------------------------------------
    def _label_regex(self, label: str) -> Regex:
        """Expression associée à l'étiquette d'une arête."""
        if getattr(self, "_symbolic", True):
            return EPS if label == EPSILON else Symbol(label)
        return EPS if label == "" else parse(label)

    def _orders(self, inner: Sequence[Any]) -> Iterable[Sequence[Any]]:
        """Ordres d'élimination à essayer pour la recherche d'un optimum."""
        inner = list(inner)
        if len(inner) <= EXHAUSTIVE_LIMIT:
            yield from itertools.permutations(inner)
            return
        rng = random.Random(0)
        yield tuple(inner)
        yield tuple(reversed(inner))
        for _ in range(RANDOM_ORDERS):
            order = inner[:]
            rng.shuffle(order)
            yield tuple(order)

    # ------------------------------------------------------------------
    # Élimination d'états
    # ------------------------------------------------------------------
    def _elimination_setup(self):
        """Prépare le graphe généralisé : (matrice d'arêtes, début, accept, états internes)."""
        self._require_edges_ready()
        edges: Dict[Tuple[Any, Any], Regex] = {}

        def add(src, dst, rx):
            edges[(src, dst)] = union(edges.get((src, dst), EMPTY), rx)

        for s, a, d in self._edges():
            add(s, d, self._label_regex(a))
        if hasattr(self, "final_states"):
            start, accept = object(), object()
            add(start, self.initial_state, EPS)
            for f in self._finals():
                add(f, accept, EPS)
            inner = sorted_states(self.states)
        else:  # GNFA : début et accept existent déjà
            start, accept = self.initial_state, self.final_state
            inner = [q for q in sorted_states(self.states) if q not in (start, accept)]
        return edges, start, accept, inner

    def _require_edges_ready(self) -> None:
        pass

    @staticmethod
    def _eliminate(edges, start, accept, order) -> Regex:
        edges = dict(edges)
        for k in order:
            loop = star(edges.pop((k, k), EMPTY))
            ins = [(i, r) for (i, j), r in edges.items() if j == k]
            outs = [(j, r) for (i, j), r in edges.items() if i == k]
            for i, _ in ins:
                edges.pop((i, k))
            for j, _ in outs:
                edges.pop((k, j))
            for i, rin in ins:
                for j, rout in outs:
                    edges[(i, j)] = union(edges.get((i, j), EMPTY), concat(rin, loop, rout))
        return edges.get((start, accept), EMPTY)

    def regex_ast(self, order: Optional[Sequence[Any]] = None) -> Regex:
        """Expression rationnelle (arbre) par élimination d'états.

        Parameters
        ----------
        order : sequence of states, optional
            Ordre d'élimination (par défaut l'ordre naturel des états).

        Returns
        -------
        Regex
            ``Empty`` si le langage est vide.

        Complexity
        ----------
        O(|Q|³) opérations sur les expressions.

        References
        ----------
        Hopcroft, Motwani, Ullman. *Introduction to Automata Theory*, §3.2.2.
        """
        edges, start, accept, inner = self._elimination_setup()
        return self._eliminate(edges, start, accept, inner if order is None else list(order))

    def to_regex(self, order: Optional[Sequence[Any]] = None) -> str:
        """Expression rationnelle du langage (élimination successive des états).

        Returns
        -------
        str
            Écrite dans la syntaxe d'automata-lib (``()`` désigne ε).  Pour un
            langage vide, renvoie ``'∅'``.

        Examples
        --------
        >>> # DFA des mots qui commencent par a : dfa.to_regex() == 'a(a|b)*'
        """
        return str(self.regex_ast(order))

    def to_regex_optimum(self) -> str:
        """Plus courte expression trouvée en essayant plusieurs ordres d'élimination.

        Toutes les permutations sont essayées jusqu'à 6 états ; au-delà, on
        essaie 300 ordres pseudo-aléatoires (graine fixe, résultat
        reproductible).  Trouver l'expression minimale est un problème
        PSPACE-complet : le résultat est le meilleur des ordres testés.

        Complexity
        ----------
        O(n! · n³) pour n ≤ 6, O(300 · n³) sinon.
        """
        edges, start, accept, inner = self._elimination_setup()
        best = min(
            (self._eliminate(edges, start, accept, order) for order in self._orders(inner)),
            key=_cost,
            default=EMPTY,
        )
        return str(best)

    # ------------------------------------------------------------------
    # Lemme d'Arden
    # ------------------------------------------------------------------
    def equation_system(self) -> EquationSystem:
        """Système d'équations ``X_q = Σ a·X_t + (ε si q est final)`` de l'automate.

        Returns
        -------
        EquationSystem
            ``print(system)`` affiche les équations ; ``system.solve()`` donne
            l'expression de l'état initial ; ``system.solve_all()`` celle de
            chaque état.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        self._require_symbolic()
        coef: Dict[Any, Dict[Any, Regex]] = {q: {} for q in self.states}
        const: Dict[Any, Regex] = {q: (EPS if q in self._finals() else EMPTY) for q in self.states}
        for s, a, d in self._edges():
            coef[s][d] = union(coef[s].get(d, EMPTY), self._label_regex(a))
        return EquationSystem(coef, const, self.initial_state)

    def to_regex_arden(self) -> str:
        """Expression rationnelle par résolution du système d'équations (lemme d'Arden).

        Pour chaque état ``q`` on écrit ``X_q = Σ a·X_t + (ε si q est final)``.
        Les inconnues sont éliminées une à une grâce au lemme d'Arden
        (``X = A·X + B ⇒ X = A*·B``) ; l'inconnue de l'état initial est
        éliminée en dernier.

        Complexity
        ----------
        O(|Q|³) opérations sur les expressions.

        References
        ----------
        Arden, D. N. (1960). Delayed-logic and finite-state machines.
        """
        return str(self.equation_system().solve())

    def to_regex_arden_optimum(self) -> str:
        """Plus courte expression obtenue par Arden en essayant plusieurs ordres d'élimination."""
        system = self.equation_system()
        others = [q for q in sorted_states(self.states) if q != self.initial_state]
        best = min(
            (system.solve(order) for order in self._orders(others)),
            key=_cost,
            default=EMPTY,
        )
        return str(best)

    # ------------------------------------------------------------------
    # GNFA
    # ------------------------------------------------------------------
    def to_gnfa(self):
        """Automate généralisé (GNFA) équivalent, à un seul état initial et un seul état final.

        Le GNFA est « normalisé » : l'état initial n'a pas de transition
        entrante et l'état final pas de transition sortante.  On peut ensuite
        éliminer les états un par un avec ``eliminate_state``.

        Returns
        -------
        ExtendedGNFA
        """
        from automata_extensions.fa.gnfa import ExtendedGNFA

        return ExtendedGNFA.from_nfa(self.to_nfa())

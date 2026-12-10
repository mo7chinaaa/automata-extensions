"""Algorithmes d'analyse d'un graphe d'automate (parcours, accessibilité, SCC...).

Tous les algorithmes de ce module ne dépendent que de ``states``,
``initial_state``, des transitions et des états finaux : ils sont écrits une
seule fois au niveau ``FA`` et fonctionnent donc pour les DFA, NFA et GNFA.
Les transitions spontanées (ε, symbole ``''``) sont traitées comme des arêtes
ordinaires du graphe.
"""

from __future__ import annotations

from collections import deque
from typing import Any, Dict, FrozenSet, Iterator, List, Tuple

from automata_extensions.utils import EPSILON, sorted_states, state_key


def _tarjan(nodes, adjacency: Dict[Any, List[Any]]) -> List[FrozenSet[Any]]:
    """Composantes fortement connexes par l'algorithme de Tarjan (itératif).

    Complexity
    ----------
    O(|V| + |E|).
    """
    index: Dict[Any, int] = {}
    low: Dict[Any, int] = {}
    on_stack = set()
    stack: List[Any] = []
    components: List[FrozenSet[Any]] = []
    counter = 0
    for root in nodes:
        if root in index:
            continue
        work = [(root, iter(adjacency.get(root, ())))]
        index[root] = low[root] = counter
        counter += 1
        stack.append(root)
        on_stack.add(root)
        while work:
            node, children = work[-1]
            advanced = False
            for child in children:
                if child not in index:
                    index[child] = low[child] = counter
                    counter += 1
                    stack.append(child)
                    on_stack.add(child)
                    work.append((child, iter(adjacency.get(child, ()))))
                    advanced = True
                    break
                if child in on_stack:
                    low[node] = min(low[node], index[child])
            if advanced:
                continue
            work.pop()
            if work:
                parent = work[-1][0]
                low[parent] = min(low[parent], low[node])
            if low[node] == index[node]:
                comp = set()
                while True:
                    w = stack.pop()
                    on_stack.discard(w)
                    comp.add(w)
                    if w == node:
                        break
                components.append(frozenset(comp))
    return components


class AnalyseMixin:
    """Parcours de graphe, accessibilité, cycles, composantes connexes."""

    # ------------------------------------------------------------------
    # Accès générique aux arêtes
    # ------------------------------------------------------------------
    def _edges(self) -> Iterator[Tuple[Any, str, Any]]:
        """Itère sur les arêtes ``(source, symbole, cible)``."""
        for src, dst, symbol in self.iter_transitions():
            yield src, symbol, dst

    def _finals(self) -> FrozenSet[Any]:
        """Ensemble des états finaux (``{final_state}`` pour un GNFA)."""
        if hasattr(self, "final_states"):
            return frozenset(self.final_states)
        return frozenset({self.final_state})

    def _adjacency(self) -> Dict[Any, List[Tuple[str, Any]]]:
        """Liste d'adjacence triée de façon déterministe."""
        adj: Dict[Any, List[Tuple[str, Any]]] = {q: [] for q in self.states}
        for src, sym, dst in self._edges():
            adj[src].append((sym, dst))
        for lst in adj.values():
            lst.sort(key=lambda e: (e[0], state_key(e[1])))
        return adj

    def _reverse_adjacency(self) -> Dict[Any, List[Any]]:
        radj: Dict[Any, List[Any]] = {q: [] for q in self.states}
        for src, _, dst in self._edges():
            radj[dst].append(src)
        return radj

    # ------------------------------------------------------------------
    # Parcours
    # ------------------------------------------------------------------
    def bfs(self, start: Any = None) -> List[Any]:
        """Parcours en largeur depuis ``start`` (état initial par défaut).

        Returns
        -------
        list
            Les états atteints, dans l'ordre de découverte (par niveaux).

        Complexity
        ----------
        O(|Q| + |E|).

        References
        ----------
        Cormen, Leiserson, Rivest, Stein. *Introduction to Algorithms*, §22.2.
        """
        start = self.initial_state if start is None else start
        adj = self._adjacency()
        seen = {start}
        order = [start]
        queue = deque([start])
        while queue:
            q = queue.popleft()
            for _, t in adj[q]:
                if t not in seen:
                    seen.add(t)
                    order.append(t)
                    queue.append(t)
        return order

    def dfs(self, start: Any = None, recursive: bool = False) -> List[Any]:
        """Parcours en profondeur (ordre préfixe) depuis ``start``.

        Parameters
        ----------
        start : state, optional
            État de départ (état initial par défaut).
        recursive : bool, default False
            Version récursive (sinon version itérative avec une pile).

        Returns
        -------
        list
            Les états atteints, dans l'ordre de première visite.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        start = self.initial_state if start is None else start
        adj = self._adjacency()
        order: List[Any] = []
        seen = set()
        if recursive:

            def visit(q):
                seen.add(q)
                order.append(q)
                for _, t in adj[q]:
                    if t not in seen:
                        visit(t)

            visit(start)
            return order
        stack = [start]
        while stack:
            q = stack.pop()
            if q in seen:
                continue
            seen.add(q)
            order.append(q)
            for _, t in reversed(adj[q]):
                if t not in seen:
                    stack.append(t)
        return order

    # ------------------------------------------------------------------
    # Accessibilité
    # ------------------------------------------------------------------
    def reachable_from(self, state: Any) -> FrozenSet[Any]:
        """États atteignables depuis ``state`` (``state`` inclus).

        Complexity
        ----------
        O(|Q| + |E|).
        """
        return frozenset(self.bfs(state))

    def predecessor_states(self, state: Any, transitive: bool = False) -> FrozenSet[Any]:
        """Prédécesseurs d'un état par parcours des transitions à l'envers.

        Parameters
        ----------
        state : state
            L'état cible.
        transitive : bool, default False
            Si ``True``, renvoie tous les états qui *peuvent atteindre* ``state``
            (``state`` inclus) ; sinon seulement les prédécesseurs directs.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        radj = self._reverse_adjacency()
        if not transitive:
            return frozenset(radj[state])
        seen = {state}
        queue = deque([state])
        while queue:
            q = queue.popleft()
            for p in radj[q]:
                if p not in seen:
                    seen.add(p)
                    queue.append(p)
        return frozenset(seen)

    def accessible_states(self) -> FrozenSet[Any]:
        """États accessibles depuis l'état initial (parcours en largeur).

        Returns
        -------
        frozenset
            Les états ``q`` tels qu'il existe un mot menant de l'état initial à ``q``.

        Complexity
        ----------
        O(|Q| + |E|).

        References
        ----------
        Hopcroft, Motwani, Ullman. *Introduction to Automata Theory*.
        """
        return frozenset(self.bfs())

    def coaccessible_states(self) -> FrozenSet[Any]:
        """États co-accessibles : ceux depuis lesquels un état final est atteignable.

        Parcours sur l'automate renversé à partir des états finaux.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        radj = self._reverse_adjacency()
        seen = set(self._finals())
        queue = deque(seen)
        while queue:
            q = queue.popleft()
            for p in radj[q]:
                if p not in seen:
                    seen.add(p)
                    queue.append(p)
        return frozenset(seen)

    def useful_states(self) -> FrozenSet[Any]:
        """États utiles = accessibles ∩ co-accessibles.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        return self.accessible_states() & self.coaccessible_states()

    def is_accessible(self, state: Any) -> bool:
        """Teste si ``state`` est accessible depuis l'état initial."""
        return state in self.accessible_states()

    def is_coaccessible(self, state: Any) -> bool:
        """Teste si un état final est atteignable depuis ``state``."""
        return state in self.coaccessible_states()

    def is_useful(self, state: Any) -> bool:
        """Teste si ``state`` est utile (accessible et co-accessible)."""
        return state in self.useful_states()

    def is_trim(self) -> bool:
        """Teste si l'automate est émondé (tous ses états sont utiles).

        Complexity
        ----------
        O(|Q| + |E|).
        """
        return self.useful_states() == frozenset(self.states)

    # ------------------------------------------------------------------
    # Composantes connexes et cycles
    # ------------------------------------------------------------------
    def strongly_connected_components(self) -> List[FrozenSet[Any]]:
        """Composantes fortement connexes (algorithme de Tarjan itératif).

        Returns
        -------
        list of frozenset
            Les composantes, triées par leur plus petit état.

        Complexity
        ----------
        O(|Q| + |E|).

        References
        ----------
        Tarjan, R. (1972). Depth-first search and linear graph algorithms.
        """
        adj = {q: [t for _, t in edges] for q, edges in self._adjacency().items()}
        comps = _tarjan(sorted_states(self.states), adj)
        return sorted(comps, key=lambda c: min(state_key(s) for s in c))

    def has_cycle(self, from_state: Any = None) -> bool:
        """Détecte un cycle dans la partie accessible depuis ``from_state``.

        Un cycle est détecté lorsqu'un parcours en profondeur rencontre une
        arête de retour (vers un état en cours d'exploration).  Une boucle sur
        un état est un cycle.

        Parameters
        ----------
        from_state : state, optional
            État de départ (état initial par défaut).

        Complexity
        ----------
        O(|Q| + |E|).
        """
        start = self.initial_state if from_state is None else from_state
        adj = self._adjacency()
        WHITE, GREY, BLACK = 0, 1, 2
        color = {q: WHITE for q in self.states}
        color[start] = GREY
        work = [(start, iter(adj[start]))]
        while work:
            node, children = work[-1]
            for _, child in children:
                if color[child] == GREY:
                    return True
                if color[child] == WHITE:
                    color[child] = GREY
                    work.append((child, iter(adj[child])))
                    break
            else:
                color[node] = BLACK
                work.pop()
        return False

    def has_cycle_from(self, state: Any) -> bool:
        """Alias de :meth:`has_cycle` pour un état donné."""
        return self.has_cycle(state)

    # ------------------------------------------------------------------
    # Décisions sur le langage
    # ------------------------------------------------------------------
    def is_empty(self) -> bool:
        """Décide si le langage est vide (aucun état accessible n'est final).

        Complexity
        ----------
        O(|Q| + |E|).
        """
        return not (self.accessible_states() & self._finals())

    def is_infinite(self) -> bool:
        """Décide si le langage est infini.

        Le langage est infini si et seulement si un cycle *consommant au moins
        une lettre* est accessible et co-accessible.  Les cycles de
        transitions ε seules ne comptent pas.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        useful = self.useful_states()
        adj = {q: [] for q in useful}
        labelled = []
        for src, sym, dst in self._edges():
            if src in useful and dst in useful:
                adj[src].append(dst)
                if sym != EPSILON:
                    labelled.append((src, dst))
        comp_of = {}
        for comp in _tarjan(sorted_states(useful), adj):
            for q in comp:
                comp_of[q] = comp
        return any(comp_of[s] is comp_of[d] for s, d in labelled)

    def is_finite(self) -> bool:
        """Décide si le langage est fini (négation de :meth:`is_infinite`)."""
        return not self.is_infinite()

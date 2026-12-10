"""Algorithmes « sur les mots » : ε-fermeture, traces d'exécution, mots les plus courts."""

from __future__ import annotations

from collections import deque
from typing import Any, Dict, FrozenSet, Iterable, List

from automata_extensions.utils import EPSILON, sorted_states, state_name


class MotsMixin:
    """ε-fermeture, simulation pas à pas, plus courts mots acceptés."""

    def _symbol_edges(self) -> Dict[Any, Dict[str, List[Any]]]:
        table: Dict[Any, Dict[str, List[Any]]] = {q: {} for q in self.states}
        for s, a, d in self._edges():
            table[s].setdefault(a, []).append(d)
        return table

    def _closure(self, start: Iterable[Any]) -> FrozenSet[Any]:
        """ε-fermeture d'une collection d'états (usage interne)."""
        table = self._symbol_edges()
        seen = set(start)
        queue = deque(seen)
        while queue:
            q = queue.popleft()
            for t in table[q].get(EPSILON, ()):
                if t not in seen:
                    seen.add(t)
                    queue.append(t)
        return frozenset(seen)

    def epsilon_closure(self, states: Any) -> FrozenSet[Any]:
        """ε-fermeture d'un état ou d'un ensemble d'états.

        Parameters
        ----------
        states : state or iterable of states
            Un état de l'automate, ou une collection (``set``, ``frozenset``,
            liste, tuple) d'états.  Si l'argument est lui-même un état de
            l'automate (par exemple un sous-ensemble issu d'une
            déterminisation), il est traité comme un seul état.

        Returns
        -------
        frozenset
            Les états atteignables par zéro transition ε ou plus.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        self._require_symbolic()
        try:
            single = states in self.states
        except TypeError:  # liste : non hachable
            single = False
        if single or not isinstance(states, (set, frozenset, list, tuple)):
            return self._closure([states])
        return self._closure(list(states))

    def trace(self, word: Iterable[str]) -> List[FrozenSet[Any]]:
        """Trace d'exécution : ensemble des états actifs après chaque lettre.

        Le premier élément est l'ε-fermeture de l'état initial.  Pour un DFA,
        tous les ensembles sont des singletons.  La simulation s'arrête dès que
        l'ensemble devient vide (blocage).

        Returns
        -------
        list of frozenset
            ``trace[i]`` = états actifs après lecture de ``i`` lettres.

        Complexity
        ----------
        O(|mot| · (|Q| + |E|)).
        """
        self._require_symbolic()
        table = self._symbol_edges()
        current = self._closure([self.initial_state])
        steps = [current]
        for a in word:
            targets = set()
            for q in current:
                targets.update(table[q].get(a, ()))
            current = self._closure(targets) if targets else frozenset()
            steps.append(current)
            if not current:
                break
        return steps

    def describe_run(self, word: Iterable[str]) -> str:
        """Décrit l'exécution sous forme ``q0 → q1 → q4 → accept``.

        Pour un NFA, chaque étape est l'ensemble des états actifs.

        Examples
        --------
        >>> # dfa.describe_run("abba")   ->   '1 → 2 → 3 → 3 → 3 → accept'
        """
        word = list(word)
        steps = self.trace(word)

        def show(s: FrozenSet[Any]) -> str:
            names = [state_name(q) for q in sorted_states(s)]
            if not names:
                return "∅"
            return names[0] if len(names) == 1 else "{" + ", ".join(names) + "}"

        verdict = "reject"
        if len(steps) == len(word) + 1 and steps[-1] & self._finals():
            verdict = "accept"
        return " → ".join([show(s) for s in steps] + [verdict])

    def shortest_words(self, sep: str = "") -> List[str]:
        """Tous les plus courts mots acceptés (distincts, triés).

        On calcule, pour chaque état, la distance (en lettres) jusqu'à un état
        final par un parcours 0-1 sur le graphe renversé, puis on énumère les
        chemins qui suivent exactement ces distances.

        Parameters
        ----------
        sep : str, default ''
            Séparateur inséré entre les symboles (utile pour des symboles de
            plusieurs caractères).

        Returns
        -------
        list of str
            Liste vide si le langage est vide.

        Complexity
        ----------
        O(|Q| + |E|) pour les distances, plus la taille de la sortie.
        """
        self._require_symbolic()
        edges = list(self._edges())
        inf = float("inf")
        dist = {q: inf for q in self.states}
        radj: Dict[Any, List[Any]] = {q: [] for q in self.states}
        for s, a, d in edges:
            radj[d].append((s, 0 if a == EPSILON else 1))
        dq = deque()
        for f in self._finals():
            dist[f] = 0
            dq.append(f)
        while dq:  # parcours 0-1
            q = dq.popleft()
            for p, w in radj[q]:
                if dist[q] + w < dist[p]:
                    dist[p] = dist[q] + w
                    (dq.appendleft if w == 0 else dq.append)(p)
        if dist[self.initial_state] == inf:
            return []
        table = self._symbol_edges()
        memo: Dict[Any, FrozenSet[tuple]] = {}
        finals = self._finals()

        def words_from(q: Any) -> FrozenSet[tuple]:
            if q in memo:
                return memo[q]
            result = set()
            for r in self._closure([q]):
                if dist[r] != dist[q]:
                    continue
                if dist[r] == 0 and r in finals:
                    result.add(())
                for a, targets in table[r].items():
                    if a == EPSILON:
                        continue
                    for t in targets:
                        if dist[t] + 1 == dist[r]:
                            for w in words_from(t):
                                result.add((a,) + w)
            memo[q] = frozenset(result)
            return memo[q]

        return sorted(sep.join(w) for w in words_from(self.initial_state))

"""Minimisation : états distinguables, classes de Myhill–Nerode, algorithme de Moore."""

from __future__ import annotations

from typing import Any, Dict, FrozenSet, Tuple

from automata_extensions.utils import sorted_states


class MinimisationMixin:
    """Table des paires, classes d'équivalence, minimisation (Moore, Brzozowski)."""

    # ------------------------------------------------------------------
    # États distinguables (table de marquage)
    # ------------------------------------------------------------------
    def distinguishable_pairs(self) -> Dict[FrozenSet[Any], int]:
        """Paires d'états distinguables, avec le tour où elles sont marquées.

        On travaille sur le DFA complet équivalent.  Tour 0 : une paire est
        marquée si exactement un de ses états est final.  Tour k : une paire
        non marquée ``{p, q}`` est marquée s'il existe une lettre ``a`` telle
        que ``{δ(p,a), δ(q,a)}`` est déjà marquée.

        Returns
        -------
        dict
            ``frozenset({p, q}) -> tour`` pour chaque paire distinguable.

        Complexity
        ----------
        O(|Q|² · |Σ| · r) où r est le nombre de tours (≤ |Q|).

        References
        ----------
        Hopcroft, Motwani, Ullman. *Introduction to Automata Theory*, §4.4.
        """
        dfa = self._complete_dfa()
        states = sorted_states(dfa.states)
        symbols = sorted(dfa.input_symbols)
        pairs = [
            (states[i], states[j]) for i in range(len(states)) for j in range(i + 1, len(states))
        ]
        marked: Dict[FrozenSet[Any], int] = {}
        for p, q in pairs:
            if (p in dfa.final_states) != (q in dfa.final_states):
                marked[frozenset((p, q))] = 0
        rnd = 0
        while True:
            rnd += 1
            changed = False
            for p, q in pairs:  # ordre lexicographique, marquage immédiat
                pair = frozenset((p, q))
                if pair in marked:
                    continue
                for a in symbols:
                    succ = frozenset((dfa.transitions[p][a], dfa.transitions[q][a]))
                    if len(succ) == 2 and succ in marked:
                        marked[pair] = rnd
                        changed = True
                        break
            if not changed:
                return marked

    def pair_table_str(self, show_round: bool = False) -> str:
        """Table triangulaire des paires.

        ``X`` (ou le numéro du tour) = paire distinguable, ``.`` = états équivalents.

        Parameters
        ----------
        show_round : bool, default False
            Afficher le numéro du tour de marquage au lieu de ``X``.

        Returns
        -------
        str
            La table, sans retour à la ligne final.

        Complexity
        ----------
        O(|Q|² · |Σ| · r).
        """
        dfa = self._complete_dfa()
        states = sorted_states(dfa.states)
        marked = self.distinguishable_pairs()
        labels = [str(state) for state in states]
        w = max((len(label) for label in labels), default=1)

        def cell(text: str) -> str:
            return text.rjust(w + 2)

        lines = [" " * w + "".join(cell(label) for label in labels[:-1])]
        for i in range(1, len(states)):
            row = labels[i].ljust(w)
            for j in range(i):
                pair = frozenset((states[i], states[j]))
                if pair in marked:
                    row += cell(str(marked[pair]) if show_round else "X")
                else:
                    row += cell(".")
            lines.append(row)
        return "\n".join(lines)

    def print_pair_table(self, show_round: bool = False) -> None:
        """Affiche la table des paires (voir :meth:`pair_table_str`)."""
        print(self.pair_table_str(show_round=show_round))

    # ------------------------------------------------------------------
    # Classes d'équivalence et minimisation
    # ------------------------------------------------------------------
    @staticmethod
    def _moore_partition(dfa, states) -> Dict[Any, int]:
        """Partition stable des états par raffinement (algorithme de Moore)."""
        symbols = sorted(dfa.input_symbols)
        block = {q: int(q in dfa.final_states) for q in states}
        count = len(set(block.values()))
        while True:
            signature = {
                q: (block[q],) + tuple(block[dfa.transitions[q][a]] for a in symbols)
                for q in states
            }
            ids: Dict[Tuple, int] = {}
            new_block = {q: ids.setdefault(signature[q], len(ids)) for q in states}
            if len(ids) == count:
                return new_block
            block, count = new_block, len(ids)

    def equivalence_classes(self) -> FrozenSet[FrozenSet[Any]]:
        """Classes d'équivalence de Myhill–Nerode des états (partition stable).

        Deux états sont équivalents s'ils acceptent le même langage.  On
        travaille sur le DFA complet équivalent (le puits ``⊥`` peut donc
        apparaître) et sur *tous* ses états.

        Complexity
        ----------
        O(|Q|² · |Σ|) au pire.
        """
        dfa = self._complete_dfa()
        block = self._moore_partition(dfa, sorted_states(dfa.states))
        groups: Dict[int, set] = {}
        for q, b in block.items():
            groups.setdefault(b, set()).add(q)
        return frozenset(frozenset(g) for g in groups.values())

    def is_minimal(self) -> bool:
        """Teste si le DFA complet équivalent est minimal.

        Minimal = tous les états accessibles et classes d'équivalence réduites à un état.

        Complexity
        ----------
        O(|Q|² · |Σ|).
        """
        dfa = self._complete_dfa()
        return len(dfa.accessible_states()) == len(dfa.states) and all(
            len(c) == 1 for c in dfa.equivalence_classes()
        )

    def minimize(self):
        """Minimise l'automate en fusionnant les états équivalents.

        Étapes : déterminisation et complétion si besoin, suppression des états
        inaccessibles, puis fusion des classes d'équivalence (algorithme de
        Moore).  Les états du résultat sont les *classes* (``frozenset`` des états
        fusionnés), ce qui permet de voir quels états ont été regroupés.

        Returns
        -------
        ExtendedDFA
            Le DFA complet minimal.

        Complexity
        ----------
        O(|Q|² · |Σ|) au pire.

        References
        ----------
        Moore, E. F. (1956). Gedanken-experiments on sequential machines.
        """
        dfa = self._complete_dfa()
        reachable = sorted_states(dfa.accessible_states())
        block = self._moore_partition(dfa, reachable)
        classes: Dict[int, set] = {}
        for q, b in block.items():
            classes.setdefault(b, set()).add(q)
        name = {b: frozenset(members) for b, members in classes.items()}
        edges = []
        for b, members in classes.items():
            rep = sorted_states(members)[0]
            for a in sorted(dfa.input_symbols):
                edges.append((name[b], a, name[block[dfa.transitions[rep][a]]]))
        return type(dfa)._build(
            states=set(name.values()),
            input_symbols=dfa.input_symbols,
            edges=edges,
            initial_state=name[block[dfa.initial_state]],
            final_states={
                name[b] for b, m in classes.items() if next(iter(m)) in dfa.final_states
            },
        )

    @staticmethod
    def _reverse_subset_construction(automaton):
        """Déterminise l'automate renversé, avec *plusieurs états initiaux*.

        L'état de départ est l'ensemble des états finaux de ``automaton`` ; un
        sous-ensemble est acceptant s'il contient l'état initial.  Aucun état
        artificiel n'est ajouté (contrairement à ``reverse()`` suivi de
        ``to_dfa()``), ce qui est indispensable pour l'algorithme de Brzozowski.
        """
        from automata_extensions.fa.dfa import ExtendedDFA

        reverse = {}
        for src, sym, dst in automaton._edges():
            reverse.setdefault((dst, sym), set()).add(src)
        symbols = sorted(automaton.input_symbols)
        start = frozenset(automaton._finals())
        seen = {start}
        stack = [start]
        edges = []
        while stack:
            subset = stack.pop()
            for a in symbols:
                target = frozenset(p for q in subset for p in reverse.get((q, a), ()))
                if target:
                    edges.append((subset, a, target))
                    if target not in seen:
                        seen.add(target)
                        stack.append(target)
        return ExtendedDFA._build(
            states=seen,
            input_symbols=automaton.input_symbols,
            edges=edges,
            initial_state=start,
            final_states={q for q in seen if automaton.initial_state in q},
        )

    def brzozowski_minimize(self):
        """Automate minimal par l'algorithme de Brzozowski (double renversement).

        On renverse puis on déterminise (sous-ensembles accessibles), et on
        recommence : le résultat est le DFA minimal *émondé* (donc partiel s'il
        y a un état puits).  Les transitions ε sont d'abord supprimées.

        Returns
        -------
        ExtendedDFA
            DFA minimal dont les états sont renumérotés ``0, 1, ...``.

        Complexity
        ----------
        Exponentielle dans le pire cas (deux déterminisations).

        References
        ----------
        Brzozowski, J. (1962). Canonical regular expressions and minimal state graphs.
        """
        first = self._reverse_subset_construction(self.remove_epsilon_transitions())
        second = self._reverse_subset_construction(first)
        return second.rename_states()

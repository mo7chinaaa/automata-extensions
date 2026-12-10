"""Transformations structurelles : sous-automate, émondage, complétion, renversement.

Ces algorithmes reposent sur trois points d'accroche fournis par les classes
concrètes : ``_edges()``, ``_finals()`` et le constructeur de classe
``_build(...)`` qui crée un automate du même type à partir d'une liste d'arêtes.
"""

from __future__ import annotations

from typing import Any, Callable, Iterable, Mapping, Union

from automata_extensions.utils import EPSILON, TRAP, fresh_state, sorted_states


class StructureMixin:
    """Sous-automate induit, émondage, complétion, renversement, renommage."""

    #: Les algorithmes « sur les mots » n'ont pas de sens pour un GNFA.
    _symbolic = True

    def _require_symbolic(self) -> None:
        if not self._symbolic:
            raise TypeError(
                f"{type(self).__name__} : opération non définie pour les automates "
                "dont les transitions sont des expressions rationnelles"
            )

    # ------------------------------------------------------------------
    # Sous-automates
    # ------------------------------------------------------------------
    def induced_subautomaton(self, states: Iterable[Any]):
        """Extrait le sous-automate induit par un ensemble d'états.

        Les arêtes entre états conservés sont gardées ; l'état initial doit
        faire partie de ``states``.  Pour un DFA le résultat peut être partiel.

        Raises
        ------
        ValueError
            Si ``states`` ne contient pas l'état initial ou contient un état inconnu.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        self._require_symbolic()
        keep = frozenset(states)
        if self.initial_state not in keep:
            raise ValueError("le sous-automate doit contenir l'état initial")
        if not keep <= frozenset(self.states):
            raise ValueError(
                "états inconnus : " + ", ".join(map(str, keep - frozenset(self.states)))
            )
        edges = [(s, a, d) for s, a, d in self._edges() if s in keep and d in keep]
        return self._build(
            states=keep,
            input_symbols=self.input_symbols,
            edges=edges,
            initial_state=self.initial_state,
            final_states=self._finals() & keep,
        )

    def trim(self):
        """Émonde l'automate : supprime les états non utiles.

        Seuls les états accessibles *et* co-accessibles sont conservés.  Si le
        langage est vide, on conserve uniquement l'état initial (un automate
        doit toujours avoir un état initial), sans aucune transition.  Un DFA émondé est en général
        partiel.

        Returns
        -------
        Self
            Un nouvel automate émondé reconnaissant le même langage.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        useful = self.useful_states()
        if not useful:  # langage vide : seul l'état initial subsiste, sans transition
            return self._build(
                states={self.initial_state},
                input_symbols=self.input_symbols,
                edges=[],
                initial_state=self.initial_state,
                final_states=set(),
            )
        return self.induced_subautomaton(useful)  # l'état initial est utile

    def rename_states(self, mapping: Union[Mapping[Any, Any], Callable[[Any], Any], None] = None):
        """Renomme les états (bijection obligatoire).

        Parameters
        ----------
        mapping : dict or callable, optional
            Ancien nom → nouveau nom.  Par défaut, les états sont numérotés
            ``0, 1, 2, ...`` dans l'ordre de tri.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        self._require_symbolic()
        if mapping is None:
            mapping = {q: i for i, q in enumerate(sorted_states(self.states))}
        fn = mapping if callable(mapping) else mapping.__getitem__
        new = {q: fn(q) for q in self.states}
        if len(set(new.values())) != len(new):
            raise ValueError("le renommage n'est pas injectif")
        return self._build(
            states=set(new.values()),
            input_symbols=self.input_symbols,
            edges=[(new[s], a, new[d]) for s, a, d in self._edges()],
            initial_state=new[self.initial_state],
            final_states={new[q] for q in self._finals()},
        )

    # ------------------------------------------------------------------
    # Prédicats structurels
    # ------------------------------------------------------------------
    def is_deterministic(self) -> bool:
        """Teste le déterminisme.

        Pas de transition ε et au plus une transition par couple (état, lettre).

        Complexity
        ----------
        O(|E|).
        """
        self._require_symbolic()
        seen = set()
        for s, a, _ in self._edges():
            if a == EPSILON or (s, a) in seen:
                return False
            seen.add((s, a))
        return True

    def is_complete(self) -> bool:
        """Teste si chaque état possède une transition pour chaque lettre.

        Complexity
        ----------
        O(|E|).
        """
        self._require_symbolic()
        have = {(s, a) for s, a, _ in self._edges() if a != EPSILON}
        return all((q, a) in have for q in self.states for a in self.input_symbols)

    def complete(self, trap_state: Any = TRAP):
        """Complète l'automate avec un état puits.

        Pour chaque couple (état, lettre) sans transition, on ajoute une
        transition vers un état puits qui boucle sur toutes les lettres.  Si
        l'automate est déjà complet, une copie est renvoyée.

        Parameters
        ----------
        trap_state : hashable, default '⊥'
            Nom du puits (modifié automatiquement s'il existe déjà).

        Complexity
        ----------
        O(|Q| · |Σ| + |E|).
        """
        self._require_symbolic()
        if self.is_complete():
            return self.copy()
        trap = fresh_state(self.states, trap_state)
        edges = list(self._edges())
        have = {(s, a) for s, a, _ in edges if a != EPSILON}
        for q in sorted_states(self.states):
            for a in sorted(self.input_symbols):
                if (q, a) not in have:
                    edges.append((q, a, trap))
        for a in sorted(self.input_symbols):
            edges.append((trap, a, trap))
        return self._build(
            states=set(self.states) | {trap},
            input_symbols=self.input_symbols,
            edges=edges,
            initial_state=self.initial_state,
            final_states=self._finals(),
        )

    def reverse(self):
        """Automate renversé : arêtes inversées, initial ↔ finaux.

        Le résultat est toujours un NFA (plusieurs états finaux deviennent
        plusieurs états de départ, simulés par des transitions ε depuis un
        nouvel état initial).  ``L(reverse(A)) = { mirror(w) | w ∈ L(A) }``.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        from automata_extensions.fa.nfa import ExtendedNFA

        self._require_symbolic()
        finals = sorted_states(self._finals())
        edges = [(d, a, s) for s, a, d in self._edges()]
        states = set(self.states)
        if len(finals) == 1:
            initial = finals[0]
        else:
            initial = fresh_state(states, "init")
            states.add(initial)
            edges += [(initial, EPSILON, f) for f in finals]
        return ExtendedNFA._build(
            states=states,
            input_symbols=self.input_symbols,
            edges=edges,
            initial_state=initial,
            final_states={self.initial_state},
        )

    def is_prefix_closed(self) -> bool:
        """Teste si le langage est préfixe clos.

        Préfixe clos : tout préfixe d'un mot du langage appartient au langage.

        Sur un DFA, le langage est préfixe clos si et seulement si tous les états
        *utiles* sont finaux.  Un NFA est d'abord déterminisé.

        Complexity
        ----------
        O(|Q| + |E|) pour un DFA.
        """
        dfa = self.to_dfa()
        return dfa.useful_states() <= dfa.final_states

    def largest_prefix_closed_sublanguage(self):
        """Plus grand sous-langage préfixe clos : ``{ w ∈ L | tout préfixe de w est dans L }``.

        On ne garde que les états atteignables depuis l'état initial en ne
        traversant que des états finaux (les transitions qui sortent de cette
        zone violent la propriété et sont supprimées).  Si l'état initial n'est
        pas final, le résultat est le langage vide.

        Returns
        -------
        ExtendedDFA
            DFA partiel dont tous les états sont finaux.

        Complexity
        ----------
        O(|Q| · |Σ|) après déterminisation.
        """
        dfa = self.to_dfa()
        if dfa.initial_state not in dfa.final_states:
            return dfa._build(
                states={dfa.initial_state},
                input_symbols=dfa.input_symbols,
                edges=[],
                initial_state=dfa.initial_state,
                final_states=set(),
            )
        adjacency = dfa._adjacency()
        kept = {dfa.initial_state}
        stack = [dfa.initial_state]
        while stack:
            q = stack.pop()
            for _, t in adjacency[q]:
                if t in dfa.final_states and t not in kept:
                    kept.add(t)
                    stack.append(t)
        return dfa._build(
            states=kept,
            input_symbols=dfa.input_symbols,
            edges=[(s, a, t) for s, a, t in dfa._edges() if s in kept and t in kept],
            initial_state=dfa.initial_state,
            final_states=kept,
        )

    def _complete_dfa(self):
        """DFA complet équivalent (déterminise puis complète si besoin)."""
        return self.to_dfa().complete()

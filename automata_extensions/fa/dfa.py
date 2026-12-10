"""``ExtendedDFA`` : automate fini déterministe enrichi."""

from __future__ import annotations

from typing import Any, Iterable, Tuple

from automata.fa.dfa import DFA

from automata_extensions.utils import EPSILON

from .base import ExtendedFA


class ExtendedDFA(ExtendedFA, DFA):
    """DFA de automata-lib enrichi par tous les algorithmes d'``ExtendedFA``."""

    @classmethod
    def _build(
        cls,
        *,
        states: Iterable[Any],
        input_symbols: Iterable[str],
        edges: Iterable[Tuple[Any, str, Any]],
        initial_state: Any,
        final_states: Iterable[Any],
    ) -> "ExtendedDFA":
        """Construit un DFA à partir d'une liste d'arêtes ``(source, lettre, cible)``.

        Raises
        ------
        ValueError
            Si une arête est une transition ε ou si deux arêtes sortent d'un
            même état avec la même lettre vers des cibles différentes.
        """
        states = set(states)
        symbols = set(input_symbols)
        transitions = {q: {} for q in states}
        for src, sym, dst in edges:
            if sym == EPSILON:
                raise ValueError("un DFA ne peut pas avoir de transition ε")
            if transitions[src].get(sym, dst) != dst:
                raise ValueError(f"non déterministe : ({src!r}, {sym!r})")
            transitions[src][sym] = dst
        partial = any(len(t) != len(symbols) for t in transitions.values())
        return cls(
            states=states,
            input_symbols=symbols,
            transitions=transitions,
            initial_state=initial_state,
            final_states=set(final_states),
            allow_partial=partial,
        )

    # -- conversions -----------------------------------------------------
    def to_dfa(self) -> "ExtendedDFA":
        """Un DFA est déjà déterministe : renvoie une copie."""
        return self.copy()

    def determinize(self) -> "ExtendedDFA":
        """Alias de :meth:`to_dfa` (déjà déterministe)."""
        return self.to_dfa()

    def to_nfa(self):
        """Voit le DFA comme un NFA équivalent."""
        from .nfa import ExtendedNFA

        return ExtendedNFA.from_dfa(self)

    def remove_epsilon_transitions(self) -> "ExtendedDFA":
        """Un DFA n'a pas de transition ε : renvoie une copie."""
        return self.copy()

    def complement(self, *, retain_names: bool = True, minify: bool = False) -> "ExtendedDFA":
        """Complément du langage : complète l'automate puis échange finals/non finals.

        Contrairement à ``DFA.complement`` d'automata-lib, les noms d'états sont
        conservés et l'automate n'est pas minimisé par défaut (pour que le
        résultat reste lisible : on voit le puits ``⊥`` ajouté).

        Parameters
        ----------
        retain_names : bool, default True
            Conserver les noms d'états (utilisé seulement si ``minify=True``).
        minify : bool, default False
            Minimiser le résultat (comportement d'automata-lib).

        Complexity
        ----------
        O(|Q| · |Σ|).
        """
        if minify:
            return super().complement(retain_names=retain_names, minify=True)
        complete = self.complete()
        return self._build(
            states=complete.states,
            input_symbols=complete.input_symbols,
            edges=list(complete._edges()),
            initial_state=complete.initial_state,
            final_states=set(complete.states) - set(complete.final_states),
        )

    # -- opérations sur les langages absentes d'automata-lib -----------------
    def concatenate(self, other):
        """Concaténation ``L₁·L₂`` (le résultat est un NFA, avec des transitions ε).

        Parameters
        ----------
        other : ExtendedDFA or ExtendedNFA
            Second automate (même alphabet).

        Returns
        -------
        ExtendedNFA

        Complexity
        ----------
        O(|Q₁| + |Q₂| + |E₁| + |E₂|).
        """
        return self.to_nfa().concatenate(other.to_nfa())

    def kleene_star(self):
        """Étoile de Kleene ``L*`` (le résultat est un NFA)."""
        return self.to_nfa().kleene_star()

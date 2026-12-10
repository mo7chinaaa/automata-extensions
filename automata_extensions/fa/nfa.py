"""``ExtendedNFA`` : automate fini non déterministe (avec transitions ε) enrichi."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Iterable, Tuple

from automata.fa.nfa import NFA

from automata_extensions.utils import EPSILON

from .base import ExtendedFA

if TYPE_CHECKING:  # pragma: no cover
    from .dfa import ExtendedDFA


class ExtendedNFA(ExtendedFA, NFA):
    """NFA de automata-lib enrichi par tous les algorithmes d'``ExtendedFA``."""

    def __init__(self, *, states, input_symbols, transitions, initial_state, final_states):
        """Comme ``NFA``, mais une cible donnée sous forme de chaîne ``'q2'`` est un seul état.

        automata-lib itère sur les caractères d'une chaîne ; on normalise donc
        les cibles en ensembles d'états avant de construire l'automate.
        """
        normalized = {
            src: {sym: ({tgt} if isinstance(tgt, str) else set(tgt)) for sym, tgt in row.items()}
            for src, row in transitions.items()
        }
        super().__init__(
            states=states,
            input_symbols=input_symbols,
            transitions=normalized,
            initial_state=initial_state,
            final_states=final_states,
        )

    @classmethod
    def _build(
        cls,
        *,
        states: Iterable[Any],
        input_symbols: Iterable[str],
        edges: Iterable[Tuple[Any, str, Any]],
        initial_state: Any,
        final_states: Iterable[Any],
    ) -> "ExtendedNFA":
        """Construit un NFA à partir d'arêtes ``(source, symbole, cible)`` (ε = ``''``)."""
        states = set(states)
        transitions = {q: {} for q in states}
        for src, sym, dst in edges:
            transitions[src].setdefault(sym, set()).add(dst)
        return cls(
            states=states,
            input_symbols=set(input_symbols) - {EPSILON},
            transitions=transitions,
            initial_state=initial_state,
            final_states=set(final_states),
        )

    # -- constructions à partir de grammaires -----------------------------
    @classmethod
    def from_grammar(cls, grammar, input_symbols=None) -> "ExtendedNFA":
        """NFA reconnaissant le langage d'une :class:`~automata_extensions.grammar.Grammar`."""
        return grammar.to_nfa(input_symbols)

    @classmethod
    def from_grammar_string(cls, text: str, input_symbols=None) -> "ExtendedNFA":
        """NFA construit à partir d'une grammaire écrite en texte.

        Examples
        --------
        >>> nfa = ExtendedNFA.from_grammar_string("S -> abS | a | b")
        >>> nfa.accepts_input("aba")
        True
        """
        from automata_extensions.grammar.grammar import Grammar

        return Grammar.from_string(text).to_nfa(input_symbols)

    # -- conversions -----------------------------------------------------
    def to_dfa(self):
        """Déterminise par la construction des sous-ensembles.

        Seuls les sous-ensembles accessibles sont construits ; leurs noms sont
        les ensembles d'états du NFA.  Le DFA obtenu est en général partiel.

        Returns
        -------
        ExtendedDFA

        Complexity
        ----------
        O(2^|Q| · |Σ|) dans le pire cas.

        References
        ----------
        Rabin, Scott (1959). Finite automata and their decision problems.
        """
        from .dfa import ExtendedDFA

        return ExtendedDFA.from_nfa(self, retain_names=True, minify=False)

    def determinize(self):
        """Alias de :meth:`to_dfa`."""
        return self.to_dfa()

    def to_nfa(self) -> "ExtendedNFA":
        """Un NFA est déjà un NFA : renvoie une copie."""
        return self.copy()

    def complement(self):
        """Complément (``to_dfa().complement()``) : renvoie un DFA."""
        return self.to_dfa().complement()

    def remove_epsilon_transitions(self) -> "ExtendedNFA":
        """Supprime les transitions ε (même ensemble d'états).

        ``δ'(q, a) = ε-fermeture(δ(ε-fermeture(q), a))`` ; un état devient
        final si sa ε-fermeture contient un état final.

        Complexity
        ----------
        O(|Q| · |Σ| · (|Q| + |E|)).
        """
        table = self._symbol_edges()
        finals = self._finals()
        edges = []
        new_finals = set()
        for q in self.states:
            closure = self._closure([q])
            if closure & finals:
                new_finals.add(q)
            for a in sorted(self.input_symbols):
                targets = set()
                for p in closure:
                    targets.update(table[p].get(a, ()))
                for t in self._closure(targets) if targets else ():
                    edges.append((q, a, t))
        return self._build(
            states=self.states,
            input_symbols=self.input_symbols,
            edges=edges,
            initial_state=self.initial_state,
            final_states=new_finals,
        )

    # -- opérations sur les langages absentes d'automata-lib -----------------
    def difference(self, other) -> "ExtendedDFA":
        """Différence ``L₁ \\ L₂`` = ``L₁ ∩ ¬L₂`` (renvoie un DFA complet).

        Complexity
        ----------
        O(|Q₁| · |Q₂| · |Σ|) après déterminisation.
        """
        return self.product(other, "difference")

    def symmetric_difference(self, other) -> "ExtendedDFA":
        """Différence symétrique ``(L₁ \\ L₂) ∪ (L₂ \\ L₁)`` (renvoie un DFA complet)."""
        return self.product(other, "symmetric_difference")

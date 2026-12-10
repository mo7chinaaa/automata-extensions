"""Conversion automate → grammaire régulière (linéaire à droite)."""

from __future__ import annotations

from typing import Any, Dict

from automata_extensions.grammar.grammar import Grammar, Term
from automata_extensions.utils import EPSILON, sorted_states, state_key, state_name


class GrammaireMixin:
    """Automate fini → grammaire linéaire à droite."""

    def _nonterminal_names(self) -> Dict[Any, str]:
        """Nom de non-terminal (unique) pour chaque état."""
        names: Dict[Any, str] = {}
        used = set()
        for q in sorted_states(self.states):
            base = state_name(q)
            name, k = base, 1
            while name in used:
                k += 1
                name = f"{base}_{k}"
            used.add(name)
            names[q] = name
        return names

    def to_grammar(self) -> Grammar:
        """Grammaire linéaire à droite engendrant le langage de l'automate.

        Un non-terminal par état ; la transition ``p --a--> q`` donne la règle
        ``P -> a Q`` (une transition ε donne la règle unitaire ``P -> Q``) et
        chaque état final ``p`` ajoute ``P -> ε``.  L'axiome est l'état initial.

        Returns
        -------
        Grammar
            Utiliser ``print(g)`` pour l'afficher et ``g.simplify(...)`` pour la simplifier.

        Complexity
        ----------
        O(|Q| + |E|).

        References
        ----------
        Hopcroft, Motwani, Ullman. *Introduction to Automata Theory*, §6.
        """
        self._require_symbolic()
        names = self._nonterminal_names()
        rules: Dict[str, list] = {names[q]: [] for q in self.states}
        edges = sorted(self._edges(), key=lambda e: (state_key(e[0]), e[1], state_key(e[2])))
        for src, sym, dst in edges:
            rhs = (names[dst],) if sym == EPSILON else (Term(sym), names[dst])
            rules[names[src]].append(rhs)
        for f in self._finals():
            rules[names[f]].append(())
        return Grammar(names[self.initial_state], rules)

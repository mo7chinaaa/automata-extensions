"""``ExtendedGNFA`` : automate généralisé (transitions étiquetées par des expressions)."""

from __future__ import annotations

from typing import Any, Dict, Optional, Sequence

from automata.fa.gnfa import GNFA

from automata_extensions.regex.ast import EMPTY, EPS, Regex, concat, parse, star, union
from automata_extensions.utils import sorted_states

from .base import ExtendedFA


class ExtendedGNFA(ExtendedFA, GNFA):
    """GNFA enrichi.

    Seuls les algorithmes de graphe (accessibilité, cycles...) et les
    conversions vers une expression rationnelle ont un sens ici ; les
    algorithmes sur les mots lèvent ``TypeError``.
    """

    _symbolic = False

    def to_gnfa(self) -> "ExtendedGNFA":
        """Un GNFA est déjà un GNFA : renvoie une copie."""
        return self.copy()

    def _label_table(self) -> Dict[tuple, Regex]:
        return {
            (s, d): (EPS if lab == "" else parse(lab)) for s, d, lab in self.iter_transitions()
        }

    @staticmethod
    def _label_text(regex: Regex) -> Optional[str]:
        if regex == EMPTY:
            return None
        return "" if regex == EPS else str(regex)

    def eliminate_state(self, state: Any) -> "ExtendedGNFA":
        """Élimine un état intermédiaire en recollant les étiquettes (méthode d'élimination).

        Pour tous les états ``i`` et ``j`` restants, l'étiquette de ``i → j`` devient

            ``R(i,j) | R(i,q) · R(q,q)* · R(q,j)``

        où ``q`` est l'état éliminé.

        Parameters
        ----------
        state : state
            État à éliminer (ni l'état initial, ni l'état final).

        Returns
        -------
        ExtendedGNFA
            Nouveau GNFA avec un état de moins, reconnaissant le même langage.

        Raises
        ------
        ValueError
            Si ``state`` est l'état initial, l'état final ou inconnu.

        Complexity
        ----------
        O(|Q|²) opérations sur les expressions.

        References
        ----------
        Hopcroft, Motwani, Ullman. *Introduction to Automata Theory*, §3.2.2.
        """
        if state not in self.states:
            raise ValueError(f"état inconnu : {state!r}")
        if state in (self.initial_state, self.final_state):
            raise ValueError("on ne peut pas éliminer l'état initial ou l'état final")
        labels = self._label_table()
        loop = star(labels.get((state, state), EMPTY))
        remaining = [q for q in self.states if q != state]
        transitions: Dict[Any, Dict[Any, Optional[str]]] = {}
        for i in remaining:
            if i == self.final_state:
                continue
            row: Dict[Any, Optional[str]] = {}
            for j in remaining:
                if j == self.initial_state:
                    continue
                via = concat(labels.get((i, state), EMPTY), loop, labels.get((state, j), EMPTY))
                row[j] = self._label_text(union(labels.get((i, j), EMPTY), via))
            transitions[i] = row
        return type(self)(
            states=set(remaining),
            input_symbols=self.input_symbols,
            transitions=transitions,
            initial_state=self.initial_state,
            final_state=self.final_state,
        )

    def eliminate_all(self, order: Optional[Sequence[Any]] = None) -> "ExtendedGNFA":
        """Élimine tous les états intermédiaires (il reste l'initial et le final).

        L'étiquette de l'unique transition restante est l'expression rationnelle du langage.
        """
        inner = [
            q
            for q in sorted_states(self.states)
            if q not in (self.initial_state, self.final_state)
        ]
        gnfa = self
        for q in inner if order is None else order:
            gnfa = gnfa.eliminate_state(q)
        return gnfa

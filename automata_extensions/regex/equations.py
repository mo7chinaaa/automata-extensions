"""Systèmes d'équations linéaires sur les langages et lemme d'Arden.

Un automate fini ``A`` définit un système d'équations, une par état :

    X_q = Σ_t  c(q, t) · X_t  +  k(q)

où ``c(q, t)`` est l'union des lettres des transitions ``q → t`` et ``k(q)``
vaut ``ε`` si ``q`` est final (``∅`` sinon).  ``X_q`` est le langage accepté
à partir de ``q``.  Le lemme d'Arden permet d'éliminer les inconnues une à une.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

from automata_extensions.regex.ast import EMPTY, EPS, Regex, concat, star, union
from automata_extensions.utils import sorted_states, state_name


def arden_lemma(a: Regex, b: Regex) -> Regex:
    """Plus petite solution de l'équation ``X = a·X + b`` : ``X = a*·b``.

    Si ``ε ∉ L(a)`` c'est l'unique solution (lemme d'Arden).

    Examples
    --------
    >>> from automata_extensions.regex.ast import parse
    >>> str(arden_lemma(parse("a"), parse("b")))
    'a*b'
    """
    return concat(star(a), b)


class EquationSystem:
    """Système d'équations ``X_q = Σ c(q,t) X_t + k(q)`` associé à un automate.

    Parameters
    ----------
    coefficients : dict
        ``coefficients[q][t]`` = expression ``c(q, t)`` (absente si ``∅``).
    constants : dict
        ``constants[q]`` = expression ``k(q)``.
    initial : state
        Inconnue dont on veut le langage (état initial de l'automate).
    """

    def __init__(
        self,
        coefficients: Dict[Any, Dict[Any, Regex]],
        constants: Dict[Any, Regex],
        initial: Any,
    ):
        self.coefficients = {q: dict(row) for q, row in coefficients.items()}
        self.constants = dict(constants)
        self.initial = initial

    @property
    def variables(self) -> List[Any]:
        """Inconnues (états) triées."""
        return sorted_states(self.coefficients)

    def __str__(self) -> str:
        lines = []
        for q in self.variables:
            terms = []
            for t in sorted_states(self.coefficients[q]):
                c = self.coefficients[q][t]
                coef = "" if c == EPS else (f"({c}) " if c._prec() == 0 else f"{c} ")
                terms.append(f"{coef}X{state_name(t)}")
            k = self.constants[q]
            if k != EMPTY:
                terms.append("ε" if k == EPS else str(k))
            lines.append(f"X{state_name(q)} = " + (" + ".join(terms) if terms else "∅"))
        return "\n".join(lines)

    def eliminate(self, variable: Any) -> "EquationSystem":
        """Élimine une inconnue par le lemme d'Arden puis substitution.

        ``X_v = c·X_v + R``  devient  ``X_v = c*·R`` ; on remplace ``X_v`` dans
        toutes les autres équations.

        Complexity
        ----------
        O(n²) opérations sur les expressions pour n inconnues.
        """
        coef = {q: dict(row) for q, row in self.coefficients.items()}
        const = dict(self.constants)
        loop = star(coef[variable].pop(variable, EMPTY))
        row = {t: concat(loop, c) for t, c in coef[variable].items()}
        k = concat(loop, const[variable])
        del coef[variable], const[variable]
        for u in coef:
            c_uv = coef[u].pop(variable, None)
            if c_uv is None:
                continue
            for t, c in row.items():
                coef[u][t] = union(coef[u].get(t, EMPTY), concat(c_uv, c))
            const[u] = union(const[u], concat(c_uv, k))
        return EquationSystem(coef, const, self.initial)

    def solve(self, order: Optional[Sequence[Any]] = None) -> Regex:
        """Langage de l'inconnue initiale, en éliminant les autres dans l'ordre ``order``.

        Parameters
        ----------
        order : sequence of states, optional
            Ordre d'élimination (toutes les inconnues sauf l'initiale).  Par
            défaut, l'ordre naturel.

        Complexity
        ----------
        O(n³) opérations sur les expressions.
        """
        if order is None:
            order = [q for q in self.variables if q != self.initial]
        system = self
        for v in order:
            system = system.eliminate(v)
        loop = star(system.coefficients[self.initial].get(self.initial, EMPTY))
        return concat(loop, system.constants[self.initial])

    def solve_all(self) -> Dict[Any, Regex]:
        """Langage de *chaque* inconnue (langage accepté à partir de chaque état)."""
        return {
            q: EquationSystem(self.coefficients, self.constants, q).solve() for q in self.variables
        }

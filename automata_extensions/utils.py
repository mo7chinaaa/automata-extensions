"""Fonctions utilitaires communes à tous les modules de l'extension."""

from __future__ import annotations

import re
from typing import Any, Iterable, Tuple

from automata.base.automaton import Automaton

#: Symbole utilisé par automata-lib pour les transitions spontanées (ε).
EPSILON = ""
#: Nom par défaut de l'état puits ajouté par ``complete()``.
TRAP = "⊥"

_DIGITS = re.compile(r"(\d+)")


def natural_key(text: str) -> list:
    """Clé de tri « naturel » : ``'2' < '10'`` et ``'q2' < 'q10'``.

    Parameters
    ----------
    text : str
        Texte à trier.

    Returns
    -------
    list
        Clé comparable.
    """
    return [(0, int(p)) if p.isdigit() else (1, p) for p in _DIGITS.split(text) if p]


def state_key(state: Any) -> Tuple:
    """Clé de tri déterministe pour un état de type quelconque.

    Gère les états entiers, chaînes, tuples et ensembles (états issus d'une
    déterminisation).  Le puits ``⊥`` passe toujours en premier.

    Complexity
    ----------
    O(taille de l'état).
    """
    if isinstance(state, str):
        return (-1, ()) if state == TRAP else (1, natural_key(state))
    if isinstance(state, bool):
        return (0, int(state))
    if isinstance(state, int):
        return (0, state)
    if isinstance(state, (set, frozenset)):
        return (2, tuple(sorted(state_key(s) for s in state)))
    if isinstance(state, tuple):
        return (3, tuple(state_key(s) for s in state))
    return (4, natural_key(str(state)))


def sorted_states(states: Iterable[Any]) -> list:
    """Retourne les états triés de façon déterministe (voir :func:`state_key`)."""
    return sorted(states, key=state_key)


def state_name(state: Any) -> str:
    """Nom affichable d'un état (même convention que ``show_diagram``)."""
    return Automaton._get_state_name(state)


def fresh_state(used: Iterable[Any], base: Any = TRAP) -> Any:
    """Renvoie un nom d'état absent de ``used``, dérivé de ``base``.

    Examples
    --------
    >>> fresh_state({'⊥'})
    '⊥1'
    """
    used = set(used)
    if base not in used:
        return base
    i = 1
    while f"{base}{i}" in used:
        i += 1
    return f"{base}{i}"

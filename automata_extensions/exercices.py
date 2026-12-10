"""Génération automatique d'exercices sur les automates, avec leur correction.

Les générateurs sont reproductibles : le même ``seed`` donne le même exercice.

Examples
--------
>>> from automata_extensions.exercices import generer_exercice
>>> ex = generer_exercice("minimisation", seed=1)
>>> print(ex.enonce)             # doctest: +SKIP
>>> ex.solution                  # le DFA minimal  # doctest: +SKIP
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any, Optional

from automata_extensions.fa.dfa import ExtendedDFA
from automata_extensions.fa.nfa import ExtendedNFA
from automata_extensions.regex.ast import parse

TYPES = (
    "determinisation",
    "minimisation",
    "automate_vers_regex",
    "regex_vers_automate",
    "complement",
)


@dataclass
class Exercice:
    """Un exercice : énoncé, données et correction.

    Attributes
    ----------
    type : str
        Un des éléments de :data:`TYPES`.
    enonce : str
        Texte de l'énoncé.
    donnee : object
        Automate ou expression fournis à l'étudiant.
    solution : object
        Correction (automate ou expression).
    """

    type: str
    enonce: str
    donnee: Any
    solution: Any


def random_dfa(
    n_states: int = 5,
    alphabet: str = "ab",
    seed: Optional[int] = None,
    final_ratio: float = 0.4,
) -> ExtendedDFA:
    """DFA complet aléatoire (états ``'0'``, ``'1'``...), avec au moins un état final.

    Parameters
    ----------
    n_states : int
        Nombre d'états (≥ 1).
    alphabet : str
        Lettres.
    seed : int, optional
        Graine du générateur aléatoire.
    final_ratio : float
        Proportion approximative d'états finaux.

    Complexity
    ----------
    O(n · |Σ|).
    """
    if n_states < 1:
        raise ValueError("n_states doit être au moins 1")
    rng = random.Random(seed)
    names = [str(i) for i in range(n_states)]
    transitions = {q: {a: rng.choice(names) for a in alphabet} for q in names}
    finals = {q for q in names if rng.random() < final_ratio} or {rng.choice(names)}
    return ExtendedDFA(
        states=set(names),
        input_symbols=set(alphabet),
        transitions=transitions,
        initial_state="0",
        final_states=finals,
    )


def random_nfa(
    n_states: int = 4,
    alphabet: str = "ab",
    seed: Optional[int] = None,
    density: float = 1.5,
    epsilon: bool = False,
) -> ExtendedNFA:
    """NFA aléatoire.

    Parameters
    ----------
    density : float
        Nombre moyen de transitions sortantes par (état, lettre).
    epsilon : bool
        Ajouter quelques transitions ε.
    """
    rng = random.Random(seed)
    names = [str(i) for i in range(n_states)]
    transitions = {q: {} for q in names}
    for q in names:
        for a in alphabet:
            targets = {t for t in names if rng.random() < density / n_states}
            if targets:
                transitions[q][a] = targets
        if epsilon and rng.random() < 0.3:
            transitions[q][""] = {rng.choice(names)}
    finals = {q for q in names if rng.random() < 0.4} or {names[-1]}
    return ExtendedNFA(
        states=set(names),
        input_symbols=set(alphabet),
        transitions=transitions,
        initial_state="0",
        final_states=finals,
    )


def random_regex(alphabet: str = "ab", depth: int = 3, seed: Optional[int] = None) -> str:
    """Expression rationnelle aléatoire (déjà simplifiée), dans la syntaxe d'automata-lib."""
    rng = random.Random(seed)

    def build(d: int) -> str:
        if d == 0 or rng.random() < 0.25:
            return rng.choice(alphabet)
        kind = rng.choice(["concat", "union", "star", "concat"])
        if kind == "star":
            return f"({build(d - 1)})*"
        left, right = build(d - 1), build(d - 1)
        return f"({left}|{right})" if kind == "union" else left + right

    return str(parse(build(depth)))


def generer_exercice(type: str, seed: Optional[int] = None) -> Exercice:
    """Génère un exercice de l'un des types de :data:`TYPES`, avec sa correction.

    Raises
    ------
    ValueError
        Si ``type`` est inconnu.
    """
    if type not in TYPES:
        raise ValueError(f"type inconnu {type!r} ; choisir parmi {TYPES}")
    if type == "determinisation":
        nfa = random_nfa(4, seed=seed)
        return Exercice(type, "Déterminiser le NFA donné.", nfa, nfa.to_dfa())
    if type == "minimisation":
        dfa = random_dfa(6, seed=seed)
        return Exercice(
            type, "Minimiser le DFA donné (donner les classes d'états).", dfa, dfa.minimize()
        )
    if type == "automate_vers_regex":
        dfa = random_dfa(3, seed=seed)
        return Exercice(
            type,
            "Donner une expression rationnelle du langage reconnu.",
            dfa,
            dfa.to_regex_optimum(),
        )
    if type == "regex_vers_automate":
        regex = random_regex(seed=seed)
        return Exercice(
            type,
            "Construire un DFA minimal reconnaissant le langage de l'expression donnée.",
            regex,
            parse(regex).to_dfa({"a", "b"}).minimize(),
        )
    dfa = random_dfa(4, seed=seed)
    return Exercice(
        type,
        "Construire un automate reconnaissant le complément du langage.",
        dfa,
        dfa.complement(),
    )

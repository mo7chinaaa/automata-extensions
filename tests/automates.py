"""Automates réutilisés dans les tests (la plupart viennent des TD et cours)."""

from automata_extensions.fa import ExtendedDFA as DFA
from automata_extensions.fa import ExtendedNFA as NFA


def graphe():
    """DFA partiel avec états inaccessible (5), mort (6) et un langage fini {aab, bab}."""
    return DFA(
        states={"0", "1", "2", "3", "4", "5", "6"},
        input_symbols={"a", "b"},
        transitions={
            "0": {"a": "1", "b": "2"},
            "1": {"a": "3"},
            "2": {"a": "3", "b": "6"},
            "3": {"b": "4"},
            "4": {},
            "5": {"a": "0"},
            "6": {"b": "6"},
        },
        initial_state="0",
        final_states={"4"},
        allow_partial=True,
    )


def td3_a():
    """Fig. 3.1 a : langage a a*."""
    return DFA(
        states={"1", "2", "3"},
        input_symbols={"a", "b"},
        transitions={
            "1": {"a": "2", "b": "3"},
            "2": {"a": "2", "b": "3"},
            "3": {"a": "3", "b": "3"},
        },
        initial_state="1",
        final_states={"2"},
    )


def td3_b():
    """Fig. 3.1 b : au moins deux a."""
    return DFA(
        states={"1", "2", "3"},
        input_symbols={"a", "b"},
        transitions={
            "1": {"a": "2", "b": "1"},
            "2": {"a": "3", "b": "2"},
            "3": {"a": "3", "b": "3"},
        },
        initial_state="1",
        final_states={"3"},
    )


def td3_d():
    """Fig. 3.1 d : nombre de a congru à 1 modulo 3."""
    return DFA(
        states={"1", "2", "3"},
        input_symbols={"a", "b"},
        transitions={
            "1": {"a": "2", "b": "1"},
            "2": {"a": "3", "b": "2"},
            "3": {"a": "1", "b": "3"},
        },
        initial_state="1",
        final_states={"2"},
    )


def td3_e():
    """Fig. 3.1 e : NFA sur {a}, longueur congrue à 1 modulo 3."""
    return NFA(
        states={"1", "2", "3"},
        input_symbols={"a"},
        transitions={"1": {"a": {"2"}}, "2": {"a": {"3"}}, "3": {"a": {"1"}}},
        initial_state="1",
        final_states={"2"},
    )


def cours6():
    """Cours 6 : DFA à 8 états (l'état 4 est inaccessible), minimal à 5 états."""
    return DFA(
        states={str(i) for i in range(1, 9)},
        input_symbols={"a", "b"},
        transitions={
            "1": {"a": "2", "b": "6"},
            "2": {"a": "7", "b": "3"},
            "3": {"a": "1", "b": "3"},
            "4": {"a": "3", "b": "7"},
            "5": {"a": "8", "b": "6"},
            "6": {"a": "3", "b": "7"},
            "7": {"a": "7", "b": "5"},
            "8": {"a": "7", "b": "3"},
        },
        initial_state="1",
        final_states={"3"},
    )


def cours6_bis():
    """Cours 6 (bis) : 7 états, minimal à 5 états."""
    return DFA(
        states={str(i) for i in range(1, 8)},
        input_symbols={"a", "b"},
        transitions={
            "1": {"a": "2", "b": "4"},
            "2": {"a": "3", "b": "5"},
            "3": {"a": "3", "b": "6"},
            "4": {"a": "5", "b": "4"},
            "5": {"a": "6", "b": "7"},
            "6": {"a": "6", "b": "7"},
            "7": {"a": "7", "b": "7"},
        },
        initial_state="1",
        final_states={"1", "2", "3", "5", "6"},
    )


def troisieme_en_partant_de_la_fin():
    """Cours 7 : NFA des mots dont l'avant-avant-dernière lettre est 1 (8 états en DFA)."""
    return NFA(
        states={"0", "1", "2", "3"},
        input_symbols={"0", "1"},
        transitions={
            "0": {"0": {"0"}, "1": {"0", "1"}},
            "1": {"0": {"2"}, "1": {"2"}},
            "2": {"0": {"3"}, "1": {"3"}},
        },
        initial_state="0",
        final_states={"3"},
    )


def eps_slide13():
    """Cours 8 : a* b* c* avec transitions ε."""
    return NFA(
        states={"0", "1", "2"},
        input_symbols={"a", "b", "c"},
        transitions={
            "0": {"": {"1"}, "a": {"0"}},
            "1": {"": {"2"}, "b": {"1"}},
            "2": {"c": {"2"}},
        },
        initial_state="0",
        final_states={"2"},
    )


def fig_8_1_a():
    """TD8 fig. 8.1 a (ε-NFA)."""
    return NFA(
        states={"0", "1", "2", "3", "4"},
        input_symbols={"a", "b"},
        transitions={
            "0": {"a": {"1"}, "": {"3"}},
            "1": {"a": {"2"}, "b": {"0"}},
            "2": {"b": {"1"}},
            "3": {"a": {"4"}},
            "4": {"b": {"3"}, "": {"2"}},
        },
        initial_state="0",
        final_states={"1", "2", "3", "4"},
    )


def vide():
    """Langage vide."""
    return DFA(
        states={"q"},
        input_symbols={"a", "b"},
        transitions={"q": {"a": "q", "b": "q"}},
        initial_state="q",
        final_states=set(),
    )


def tout():
    """Langage universel Σ*."""
    return DFA(
        states={"q"},
        input_symbols={"a", "b"},
        transitions={"q": {"a": "q", "b": "q"}},
        initial_state="q",
        final_states={"q"},
    )


def regex_nfa(regex, symbols="ab"):
    return NFA.from_regex(regex, input_symbols=set(symbols))


def mots(alphabet="ab", n=6):
    """Tous les mots de longueur ≤ n."""
    from itertools import product

    out = [""]
    for k in range(1, n + 1):
        out += ["".join(p) for p in product(alphabet, repeat=k)]
    return out


def langage(automate, n=6):
    """Mots de longueur ≤ n acceptés (pour comparer des langages à la main)."""
    return {
        w for w in mots("".join(sorted(automate.input_symbols)), n) if automate.accepts_input(w)
    }

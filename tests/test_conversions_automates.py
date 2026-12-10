"""Conversions entre types d'automates : déterminisation, suppression des ε, complément."""

import pytest

from automata_extensions.fa import ExtendedDFA as DFA, ExtendedNFA as NFA
from automates import (
    eps_slide13,
    fig_8_1_a,
    graphe,
    langage,
    regex_nfa,
    td3_a,
    td3_b,
    td3_e,
    troisieme_en_partant_de_la_fin,
)


def table(automate):
    """Transitions sous forme {(état, lettre): ensemble d'états} pour comparer à des figures."""
    out = {}
    for s, a, d in automate._edges():
        out.setdefault((s, a), set()).add(d)
    return out


def test_remove_epsilon_transitions_figure_du_cours():
    # Cours 8, slide 13 : a* b* c* — le diagramme du cours donne exactement ces transitions
    res = eps_slide13().remove_epsilon_transitions()
    assert table(res) == {
        ("0", "a"): {"0", "1", "2"},
        ("0", "b"): {"1", "2"},
        ("0", "c"): {"2"},
        ("1", "b"): {"1", "2"},
        ("1", "c"): {"2"},
        ("2", "c"): {"2"},
    }
    assert res.final_states == frozenset({"0", "1", "2"})


def test_remove_epsilon_transitions_ne_garde_aucun_epsilon():
    res = fig_8_1_a().remove_epsilon_transitions()
    assert all(a != "" for _, a, _ in res._edges())
    assert res.states == fig_8_1_a().states


@pytest.mark.parametrize("fabrique", [eps_slide13, fig_8_1_a, troisieme_en_partant_de_la_fin])
def test_remove_epsilon_conserve_le_langage(fabrique):
    nfa = fabrique()
    assert nfa.remove_epsilon_transitions().language_equals(nfa)


def test_remove_epsilon_etat_initial_final_si_closure_finale():
    # 0 --ε--> 1 (final) : 0 devient final
    nfa = NFA(
        states={"0", "1"},
        input_symbols={"a"},
        transitions={"0": {"": {"1"}}, "1": {}},
        initial_state="0",
        final_states={"1"},
    )
    assert nfa.remove_epsilon_transitions().final_states == frozenset({"0", "1"})


def test_remove_epsilon_sur_dfa_renvoie_une_copie():
    d = td3_a()
    r = d.remove_epsilon_transitions()
    assert r is not d and r.transitions == d.transitions


def test_to_dfa_subset_construction_sorties_du_cours():
    # Cours 7, slide 17 : 8 sous-ensembles accessibles
    dfa = troisieme_en_partant_de_la_fin().to_dfa()
    attendus = [
        {"0"},
        {"0", "1"},
        {"0", "1", "2"},
        {"0", "2"},
        {"0", "1", "2", "3"},
        {"0", "2", "3"},
        {"0", "1", "3"},
        {"0", "3"},
    ]  # les 8 états du diagramme du cours
    assert dfa.states == frozenset(frozenset(e) for e in attendus)
    assert dfa.initial_state == frozenset({"0"})
    assert dfa.final_states == frozenset(frozenset(e) for e in attendus if "3" in e)


def test_to_dfa_ferme_par_epsilon():
    # Cours 8, slide 13 : l'état initial du DFA est l'ε-fermeture de 0
    dfa = eps_slide13().to_dfa()
    assert dfa.initial_state == frozenset({"0", "1", "2"})
    assert len(dfa.states) == 3


def test_to_dfa_donne_un_automate_partiel_deterministe():
    dfa = fig_8_1_a().to_dfa()
    assert dfa.is_deterministic() and dfa.language_equals(fig_8_1_a())


def test_determinize_est_un_alias():
    nfa = fig_8_1_a()
    assert nfa.determinize().states == nfa.to_dfa().states
    assert td3_a().determinize().language_equals(td3_a())


def test_dfa_to_nfa():
    n = td3_b().to_nfa()
    assert isinstance(n, NFA) and n.language_equals(td3_b())


def test_nfa_to_nfa_est_une_copie():
    n = td3_e()
    assert n.to_nfa() is not n and n.to_nfa().language_equals(n)


def test_complement_dfa_garde_les_noms_et_ajoute_le_puits():
    c = graphe().complement()
    assert "⊥" in c.states and set(graphe().states) <= set(c.states)
    assert c.product(graphe(), "intersection").is_empty()
    assert langage(c, 4) | langage(graphe(), 4) == set(__import__("automates").mots("ab", 4))


def test_complement_dfa_complet_ne_change_pas_les_etats():
    assert td3_a().complement().states == td3_a().states


def test_complement_avec_minify():
    c = td3_b().complement(minify=True)
    assert c.language_equals(td3_b().complement())
    assert len(c.states) <= len(td3_b().states)


def test_complement_d_un_nfa_est_un_dfa():
    c = regex_nfa("(a|b)*ab").complement()
    assert isinstance(c, DFA) and c.accepts_input("ba") and not c.accepts_input("ab")


def test_double_complement():
    assert td3_b().complement().complement().language_equals(td3_b())
    assert (~td3_b()).language_equals(td3_b().complement())  # opérateur ~ de la bibliothèque


def test_les_cibles_en_chaine_sont_un_seul_etat():
    nfa = NFA(
        states={"depart", "milieu", "fin"},
        input_symbols={"a"},
        transitions={"depart": {"a": "milieu"}, "milieu": {"a": "fin"}, "fin": {}},
        initial_state="depart",
        final_states={"fin"},
    )
    assert nfa.accepts_input("aa") and not nfa.accepts_input("a")
    assert nfa.transitions["depart"]["a"] == frozenset({"milieu"})


def test_constructeur_nfa_accepte_les_ensembles():
    nfa = NFA(
        states={"0", "1"},
        input_symbols={"a"},
        transitions={"0": {"a": frozenset({"0", "1"})}, "1": {}},
        initial_state="0",
        final_states={"1"},
    )
    assert nfa.accepts_input("aaa")


def test_pas_de_transition_epsilon_dans_un_dfa():
    with pytest.raises(ValueError):
        DFA._build(
            states={"0", "1"},
            input_symbols={"a"},
            edges=[("0", "", "1")],
            initial_state="0",
            final_states={"1"},
        )


def test_build_dfa_non_deterministe_refuse():
    with pytest.raises(ValueError):
        DFA._build(
            states={"0", "1", "2"},
            input_symbols={"a"},
            edges=[("0", "a", "1"), ("0", "a", "2")],
            initial_state="0",
            final_states={"1"},
        )

import pytest

from automata_extensions.fa import ExtendedDFA as DFA, ExtendedNFA as NFA
from automates import eps_slide13, graphe, td3_a, td3_b, td3_e, vide


def test_induced_subautomaton():
    sub = graphe().induced_subautomaton({"0", "1", "3", "4"})
    assert sub.states == frozenset({"0", "1", "3", "4"})
    assert sub.accepts_input("aab") and not sub.accepts_input("bab")


def test_induced_subautomaton_exige_l_etat_initial():
    with pytest.raises(ValueError):
        graphe().induced_subautomaton({"1", "3"})


def test_induced_subautomaton_etat_inconnu():
    with pytest.raises(ValueError):
        graphe().induced_subautomaton({"0", "zzz"})


def test_trim_conserve_le_langage():
    g = graphe()
    t = g.trim()
    assert t.states == frozenset("01234")
    assert t.language_equals(g)
    assert isinstance(t, DFA)


def test_trim_ne_modifie_pas_l_original():
    g = graphe()
    g.trim()
    assert len(g.states) == 7


def test_trim_langage_vide_garde_l_etat_initial():
    t = vide().trim()
    assert t.states == frozenset({"q"})
    assert t.is_empty()
    assert list(t._edges()) == []  # aucune transition : rien n'est utile


def test_trim_est_idempotent():
    t = graphe().trim()
    assert t.trim().states == t.states


def test_rename_states_par_defaut():
    r = td3_a().rename_states()
    assert r.states == frozenset({0, 1, 2})
    assert r.language_equals(td3_a())


def test_rename_states_avec_dictionnaire():
    r = td3_a().rename_states({"1": "x", "2": "y", "3": "z"})
    assert r.initial_state == "x" and r.final_states == frozenset({"y"})


def test_rename_states_non_injectif():
    with pytest.raises(ValueError):
        td3_a().rename_states(lambda q: "same")


def test_is_deterministic():
    assert td3_a().is_deterministic()
    assert td3_e().is_deterministic()  # un NFA peut être déterministe
    assert not eps_slide13().is_deterministic()  # transitions epsilon
    nd = NFA(
        states={"0", "1", "2"},
        input_symbols={"a"},
        transitions={"0": {"a": {"1", "2"}}, "1": {}, "2": {}},
        initial_state="0",
        final_states={"1"},
    )
    assert not nd.is_deterministic()


def test_is_complete():
    assert td3_a().is_complete()
    assert not graphe().is_complete()


def test_complete_ajoute_un_puits():
    c = graphe().complete()
    assert c.is_complete()
    assert "⊥" in c.states
    assert c.language_equals(graphe())


def test_complete_sur_automate_deja_complet_renvoie_une_copie():
    a = td3_a()
    c = a.complete()
    assert c.states == a.states and c is not a


def test_complete_choisit_un_nom_libre_pour_le_puits():
    d = DFA(
        states={"⊥", "p"},
        input_symbols={"a"},
        transitions={"⊥": {}, "p": {"a": "⊥"}},
        initial_state="p",
        final_states={"⊥"},
        allow_partial=True,
    )
    c = d.complete()
    assert len(c.states) == 3 and "⊥1" in c.states


def test_complete_un_nfa():
    n = NFA(
        states={"0", "1"},
        input_symbols={"a", "b"},
        transitions={"0": {"a": {"1"}}, "1": {}},
        initial_state="0",
        final_states={"1"},
    )
    c = n.complete()
    assert c.is_complete() and c.accepts_input("a") and not c.accepts_input("b")


def test_reverse_est_le_miroir():
    d = graphe().trim()
    r = d.reverse()
    # le langage de d est {aab, bab} : son miroir est {baa, bab}
    assert r.accepts_input("baa") and r.accepts_input("bab")
    assert not r.accepts_input("aab")
    assert isinstance(r, NFA)


def test_reverse_plusieurs_finals():
    d = cours6_bis_like()
    r = d.reverse()
    for w in ["", "a", "ab", "ba", "bb", "aab"]:
        assert r.accepts_input(w) == d.accepts_input(w[::-1])


def cours6_bis_like():
    from automates import cours6_bis

    return cours6_bis()


def test_reverse_deux_fois_conserve_le_langage():
    d = td3_b()
    assert d.reverse().reverse().to_dfa().language_equals(d)


def test_methodes_ne_modifient_pas_self():
    d = td3_b()
    before = (d.states, d.transitions, d.final_states)
    d.complete(), d.trim(), d.reverse(), d.minimize(), d.complement(), d.to_regex()
    assert (d.states, d.transitions, d.final_states) == before


def test_chainage():
    d = graphe().trim().complete().minimize()
    assert d.is_complete() and d.is_minimal()

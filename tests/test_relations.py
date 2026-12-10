import pytest

from automata_extensions.fa import ExtendedDFA as DFA, ExtendedNFA as NFA
from automates import (
    cours6,
    langage,
    mots,
    regex_nfa,
    td3_a,
    td3_b,
    td3_d,
    td3_e,
    tout,
    vide,
)


def au_moins_un_a(w):
    return "a" in w


def commence_par_a_puis_que_des_a(w):
    return w != "" and set(w) == {"a"}


def deux_a_au_moins(w):
    return w.count("a") >= 2


@pytest.mark.parametrize(
    "mode, predicat",
    [
        ("intersection", lambda w: commence_par_a_puis_que_des_a(w) and deux_a_au_moins(w)),
        ("union", lambda w: commence_par_a_puis_que_des_a(w) or deux_a_au_moins(w)),
        ("difference", lambda w: commence_par_a_puis_que_des_a(w) and not deux_a_au_moins(w)),
        ("symmetric_difference", lambda w: commence_par_a_puis_que_des_a(w) != deux_a_au_moins(w)),
    ],
)
def test_product_tous_les_modes(mode, predicat):
    p = td3_a().product(td3_b(), mode)
    attendu = {w for w in mots("ab", 6) if predicat(w)}
    assert langage(p) == attendu


def test_product_est_complet_et_paresseux():
    p = td3_a().product(td3_b())
    assert p.is_complete()
    assert p.is_trim() or p.accessible_states() == p.states  # seuls les états accessibles
    assert all(isinstance(q, tuple) and len(q) == 2 for q in p.states)


def test_product_mode_inconnu():
    with pytest.raises(ValueError):
        td3_a().product(td3_b(), "xor")


def test_product_alphabets_differents():
    autre = DFA(
        states={"q"},
        input_symbols={"a", "b", "c"},
        transitions={"q": {"a": "q", "b": "q", "c": "q"}},
        initial_state="q",
        final_states={"q"},
    )
    with pytest.raises(ValueError):
        td3_a().product(autre)


def test_distinguishing_word_plus_court():
    assert td3_a().distinguishing_word(td3_b()) == "a"
    w = td3_a().distinguishing_word(td3_d())
    assert td3_a().accepts_input(w) != td3_d().accepts_input(w)


def test_distinguishing_word_langages_egaux():
    assert cours6().distinguishing_word(cours6().minimize()) is None


def test_language_equals_et_is_equivalent():
    assert cours6().language_equals(cours6().minimize())
    assert td3_b().is_equivalent(regex_nfa("b*ab*a(a|b)*"))
    assert not td3_a().language_equals(td3_b())


def test_language_equals_nfa_et_dfa():
    assert td3_e().language_equals(regex_nfa("(aaa)*a", "a").to_dfa())


def test_language_subset():
    assert td3_b().language_subset(regex_nfa("(a|b)*a(a|b)*"))
    assert not td3_a().language_subset(td3_b())
    assert vide().language_subset(td3_a())
    assert td3_a().language_subset(tout())


def test_language_disjoint():
    assert td3_a().language_disjoint(regex_nfa("b*"))
    assert not td3_a().language_disjoint(td3_b())


def test_is_universal():
    assert tout().is_universal()
    assert not td3_a().is_universal()
    assert td3_a().union(td3_a().complement()).is_universal()
    assert not vide().is_universal()


def test_is_isomorphic_copie_renommee():
    a = td3_d()
    b = a.rename_states({"1": "p", "2": "q", "3": "r"})
    assert a.is_isomorphic(b)


def test_is_isomorphic_langage_different():
    assert not td3_a().is_isomorphic(td3_b())


def test_is_isomorphic_finals_differents():
    a = td3_d()
    b = DFA(
        states=a.states,
        input_symbols=a.input_symbols,
        transitions=a.transitions,
        initial_state=a.initial_state,
        final_states={"3"},
    )
    assert not a.is_isomorphic(b)


def test_is_isomorphic_exige_deterministe():
    nd = regex_nfa("(a|b)*a")
    with pytest.raises(TypeError):
        nd.is_isomorphic(nd)


def test_is_isomorphic_alphabets_differents():
    autre = DFA(
        states={"1", "2", "3"},
        input_symbols={"a", "c"},
        transitions={q: {"a": "1", "c": "2"} for q in "123"},
        initial_state="1",
        final_states={"2"},
    )
    assert not td3_d().is_isomorphic(autre)


def machine():
    return NFA(
        states={"m0", "m1", "m2"},
        input_symbols={"jeton", "cafe", "rendre"},
        transitions={
            "m0": {"jeton": {"m1"}},
            "m1": {"cafe": {"m2"}, "rendre": {"m0"}},
            "m2": {"jeton": {"m1"}},
        },
        initial_state="m0",
        final_states={"m0"},
    )


def utilisateur():
    return NFA(
        states={"u0", "u1"},
        input_symbols={"jeton", "cafe", "boire"},
        transitions={"u0": {"jeton": {"u1"}}, "u1": {"cafe": {"u0"}, "boire": {"u1"}}},
        initial_state="u0",
        final_states={"u0"},
    )


def test_synchronized_product_synchronise_les_lettres_communes():
    p = machine().synchronized_product(utilisateur())
    assert p.initial_state == "(m0,u0)"
    assert p.accepts_input(["jeton"]) is False  # « jeton » seule ne ramène pas aux finals
    assert p.transitions["(m0,u0)"] == {"jeton": frozenset({"(m1,u1)"})}


def test_synchronized_product_entrelace_les_lettres_privees():
    p = machine().synchronized_product(utilisateur())
    # « rendre » n'existe que dans la machine, « boire » que chez l'utilisateur
    assert p.transitions["(m1,u1)"]["rendre"] == frozenset({"(m0,u1)"})
    assert p.transitions["(m1,u1)"]["boire"] == frozenset({"(m1,u1)"})
    assert p.transitions["(m1,u1)"]["cafe"] == frozenset({"(m2,u0)"})


def test_synchronized_product_finals_et_alphabet():
    p = machine().synchronized_product(utilisateur())
    assert p.final_states == frozenset({"(m0,u0)"})
    assert p.input_symbols == frozenset({"jeton", "cafe", "rendre", "boire"})
    assert p.is_trim() or p.accessible_states() == p.states


def test_synchronized_product_bloque_si_une_lettre_commune_n_est_pas_possible():
    p = machine().synchronized_product(utilisateur())
    # depuis (m2,u0), « cafe » est commune mais impossible ; seul « jeton » reste
    assert set(p.transitions["(m2,u0)"]) == {"jeton"}

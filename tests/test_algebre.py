import pytest

from automata_extensions.fa import ExtendedDFA as DFA
from automates import langage, regex_nfa, td3_a, td3_b, td3_d


def test_quotient_a_gauche_par_un_mot():
    q = td3_a().quotient_by_word("a")  # a⁻¹(aa*) = a*
    assert langage(q, 4) == {"", "a", "aa", "aaa", "aaaa"}
    assert isinstance(q, DFA)


def test_quotient_a_gauche_mot_vide_ne_change_rien():
    assert td3_b().quotient_by_word("").language_equals(td3_b())


def test_quotient_a_gauche_langage_vide_si_mot_impossible():
    q = td3_a().quotient_by_word("b")
    assert q.is_empty()


def test_quotient_a_gauche_nfa():
    nfa = regex_nfa("(a|b)*ab")
    q = nfa.quotient_by_word("a")
    assert q.accepts_input("b") and q.accepts_input("aab")
    for w in ["", "a", "bb", "ba"]:
        assert q.accepts_input(w) == nfa.accepts_input("a" + w)


def test_quotient_a_droite_construction_duale():
    nfa = regex_nfa("(a|b)*ab")
    q = nfa.right_quotient_by_word("b")  # L b⁻¹ : mots w tels que wb ∈ L
    for w in ["", "a", "b", "aa", "ba", "aba"]:
        assert q.accepts_input(w) == nfa.accepts_input(w + "b")


def test_quotient_a_droite_dfa():
    q = td3_b().right_quotient_by_word("a")
    for w in ["", "a", "b", "aa", "ab", "ba"]:
        assert q.accepts_input(w) == td3_b().accepts_input(w + "a")


def test_classes_de_myhill_nerode():
    classes = td3_d().myhill_nerode_classes()
    assert list(classes) == ["", "a", "aa"]  # nombre de a modulo 3
    assert len(classes) == 3


def test_classes_de_myhill_nerode_langage_regulier():
    classes = regex_nfa("(a|b)*ab").myhill_nerode_classes()
    assert len(classes) == 3
    assert "" in classes and "a" in classes and "ab" in classes


def test_automate_residuel():
    r = td3_d().residual_automaton()
    assert r.states == frozenset({"ε", "a", "aa"})
    assert r.initial_state == "ε"
    assert r.is_minimal() and r.language_equals(td3_d())


def test_monoide_de_transition_mod_2():
    pair = regex_nfa("(aa)*", "a")
    m = pair.syntactic_monoid()
    assert len(m) == 2
    assert m.is_commutative()
    assert not m.is_aperiodic()  # groupe Z/2
    assert m.idempotents() == [""]


def test_monoide_syntaxique_au_moins_deux_a():
    m = td3_b().syntactic_monoid()
    assert len(m) == 3  # ε, a, aa (b agit comme l'identité)
    assert m.is_aperiodic() and m.is_commutative()
    assert sorted(m.idempotents(), key=len) == ["", "aa"]


def test_monoide_de_transition_n_est_pas_minimise():
    assert len(td3_b().transition_monoid()) == 3


def test_monoide_non_commutatif():
    m = regex_nfa("(a|b)*ab").syntactic_monoid()
    assert not m.is_commutative()
    assert m.is_aperiodic()  # langage sans étoile


def test_produit_et_element_d_un_mot():
    m = td3_b().syntactic_monoid()
    f = m.word_to_element("a")
    assert m.product(f, f) == m.word_to_element("aa")
    assert m.product(m.identity(), f) == f


def test_table_de_cayley():
    table = regex_nfa("(aa)*", "a").syntactic_monoid().cayley_table()
    assert "ε" in table and table.count("\n") >= 3


def test_merge_states_morphisme_de_fusion():
    from automates import cours6

    d = cours6()
    q = d.merge_states(d.equivalence_classes())  # congruence : le langage est conservé
    assert len(q.states) == 5 and q.language_equals(d)
    triv = td3_b().merge_states([{"1"}, {"2"}, {"3"}])  # partition en singletons
    assert triv.language_equals(td3_b())
    assert triv.initial_state == frozenset({"1"})


def test_merge_states_incompatible_pour_un_dfa():
    with pytest.raises(ValueError):
        td3_d().merge_states([{"1", "2"}, {"3"}])  # 1 --a--> 2 mais 2 --a--> 3


def test_merge_states_partition_invalide():
    with pytest.raises(ValueError):
        td3_a().merge_states([{"1"}, {"2"}])


def test_project_morphisme_lettre_a_lettre():
    nfa = regex_nfa("ab*")
    img = nfa.project({"a": "x", "b": "y"})
    assert img.accepts_input("xyy") and not img.accepts_input("ab")
    assert img.input_symbols == frozenset({"x", "y"})


def test_project_efface_une_lettre():
    img = regex_nfa("ab*").project({"b": ""})
    assert img.accepts_input("a") and not img.accepts_input("ab")


def test_project_image_trop_longue():
    with pytest.raises(ValueError):
        regex_nfa("a").project({"a": "xy"})

"""Tests des algorithmes ajoutés : préfixes clos, GNFA, opérations, Thompson, Arden, exercices."""

import pytest

from automata_extensions.exercices import (
    TYPES,
    generer_exercice,
    random_dfa,
    random_nfa,
    random_regex,
)
from automata_extensions.fa import ExtendedGNFA, ExtendedNFA as NFA
from automata_extensions.regex.ast import EMPTY, parse
from automata_extensions.regex.equations import EquationSystem, arden_lemma
from automates import langage, mots, regex_nfa, td3_a, td3_b, td3_d, tout, vide


# ----------------------------------------------------------------------
# Langages préfixes clos
# ----------------------------------------------------------------------
def test_is_prefix_closed():
    assert regex_nfa("a*").to_dfa().is_prefix_closed()
    assert (
        regex_nfa("(ab)*a?").to_dfa().is_prefix_closed()
    )  # tous les préfixes de abab sont dans L
    assert not regex_nfa("ab").is_prefix_closed()  # le préfixe « a » n'est pas dans le langage
    assert tout().is_prefix_closed()
    assert vide().is_prefix_closed()
    assert not td3_a().is_prefix_closed()  # aa* : le préfixe vide n'est pas dans le langage


def test_is_prefix_closed_definition_par_les_mots():
    for rx in ["a*", "a*b?", "(a|b)*", "aa*", "ab", "a?b?", "(ab)*"]:
        nfa = regex_nfa(rx)
        L = langage(nfa, 6)
        par_definition = all(w[:i] in L for w in L for i in range(len(w) + 1))
        assert nfa.is_prefix_closed() == par_definition, rx


def test_is_prefix_closed_sur_un_nfa():
    assert regex_nfa("a*b?").is_prefix_closed()


def test_largest_prefix_closed_sublanguage():
    nfa = regex_nfa("a*b?|ba")
    res = nfa.largest_prefix_closed_sublanguage()
    L = langage(nfa, 6)
    attendu = {w for w in L if all(w[:i] in L for i in range(len(w) + 1))}
    assert langage(res, 6) == attendu
    assert res.is_prefix_closed() and res.final_states == res.states


@pytest.mark.parametrize("rx", ["a*b", "aa*", "(ab)*a", "b*ab*", "()"])
def test_largest_prefix_closed_est_inclus_et_clos(rx):
    nfa = regex_nfa(rx)
    res = nfa.largest_prefix_closed_sublanguage()
    assert res.is_prefix_closed()
    assert langage(res, 6) <= langage(nfa, 6)


def test_largest_prefix_closed_initial_non_final_donne_le_vide():
    assert td3_a().largest_prefix_closed_sublanguage().is_empty()


def test_largest_prefix_closed_d_un_langage_deja_clos_est_lui_meme():
    nfa = regex_nfa("a*b?")
    assert nfa.largest_prefix_closed_sublanguage().language_equals(nfa.to_dfa())


# ----------------------------------------------------------------------
# GNFA : élimination d'un état
# ----------------------------------------------------------------------
def gnfa(rx="(a|b)*abb", symbols="ab"):
    return regex_nfa(rx, symbols).to_gnfa()


def test_to_gnfa_est_normalise():
    g = gnfa()
    assert isinstance(g, ExtendedGNFA)
    assert not any(d == g.initial_state for _, d, _ in g.iter_transitions())
    assert not any(s == g.final_state for s, _, _ in g.iter_transitions())


def test_eliminate_state_retire_un_etat_et_garde_le_langage():
    g = gnfa("ab*c", "abc")
    q = next(q for q in sorted(g.states, key=str) if q not in (g.initial_state, g.final_state))
    h = g.eliminate_state(q)
    assert len(h.states) == len(g.states) - 1
    ref = regex_nfa("ab*c", "abc")
    assert NFA.from_regex(h.to_regex(), input_symbols={"a", "b", "c"}).language_equals(ref)


def test_eliminate_state_ne_modifie_pas_l_original():
    g = gnfa()
    n = len(g.states)
    q = next(q for q in g.states if q not in (g.initial_state, g.final_state))
    g.eliminate_state(q)
    assert len(g.states) == n


def test_eliminate_state_refuse_initial_final_et_inconnu():
    g = gnfa()
    with pytest.raises(ValueError):
        g.eliminate_state(g.initial_state)
    with pytest.raises(ValueError):
        g.eliminate_state(g.final_state)
    with pytest.raises(ValueError):
        g.eliminate_state("inconnu")


@pytest.mark.parametrize("rx", ["(a|b)*abb", "a*b*", "(ab|ba)*", "a?b"])
def test_eliminate_all_donne_l_expression_du_langage(rx):
    g = regex_nfa(rx).to_gnfa().eliminate_all()
    assert len(g.states) == 2
    ((_, _, label),) = list(g.iter_transitions())
    assert NFA.from_regex(label, input_symbols={"a", "b"}).language_equals(regex_nfa(rx))


def test_to_gnfa_depuis_un_dfa():
    assert isinstance(td3_b().to_gnfa(), ExtendedGNFA)


# ----------------------------------------------------------------------
# Opérations sur les langages
# ----------------------------------------------------------------------
def test_difference_et_difference_symetrique_pour_nfa():
    n1, n2 = regex_nfa("a*"), regex_nfa("(a|b)*b")
    d = n1.difference(regex_nfa("aa*"))
    assert langage(d, 4) == {""}
    s = n1.symmetric_difference(n2)
    attendu = langage(n1, 5) ^ langage(n2, 5)
    assert langage(s, 5) == attendu


def test_concatenation_de_dfa():
    c = td3_a().concatenate(td3_a())  # aa*·aa* = aaa*
    assert isinstance(c, NFA)
    assert langage(c, 4) == {"aa", "aaa", "aaaa"}
    assert td3_a().concatenation(td3_a()).language_equals(c)


def test_etoile_de_dfa():
    s = td3_a().kleene_star()
    assert isinstance(s, NFA)
    assert s.accepts_input("") and s.accepts_input("aaa") and not s.accepts_input("b")
    assert td3_a().star().language_equals(s)


def test_etoile_et_concatenation_conservent_les_langages():
    a, b = regex_nfa("ab"), regex_nfa("ba")
    assert a.concatenate(b).language_equals(regex_nfa("abba"))
    assert a.kleene_star().language_equals(regex_nfa("(ab)*"))
    assert a.union(b).language_equals(regex_nfa("ab|ba"))
    assert regex_nfa("a*").intersection(regex_nfa("(aa)*")).language_equals(regex_nfa("(aa)*"))


def test_les_operations_conservent_le_type_etendu():
    a = regex_nfa("ab")
    for r in (a.union(a), a.concatenate(a), a.kleene_star(), a.intersection(a), a.reverse()):
        assert isinstance(r, NFA)


# ----------------------------------------------------------------------
# Thompson
# ----------------------------------------------------------------------
@pytest.mark.parametrize("rx", ["a", "()", "a|b", "ab", "a*", "(a|b)*abb", "a?b*", "((ab)*|b)a*"])
def test_thompson_equivalent_a_la_bibliotheque(rx):
    mine = parse(rx).to_nfa({"a", "b"})
    assert mine.language_equals(NFA.from_regex(rx, input_symbols={"a", "b"}))


def test_thompson_un_seul_etat_initial_et_final():
    nfa = parse("(a|b)*abb").to_nfa()
    assert len(nfa.final_states) == 1
    assert not any(d == nfa.initial_state for _, _, d in nfa._edges())  # pas d'arête entrante
    assert not any(s in nfa.final_states for s, _, _ in nfa._edges())  # pas d'arête sortante


def test_thompson_taille_lineaire():
    r = parse("(a|b)*abb")
    assert len(r.to_nfa().states) <= 2 * r.size()


def test_thompson_langage_vide():
    from automata_extensions.regex.ast import Empty

    assert Empty().to_nfa({"a"}).is_empty()


# ----------------------------------------------------------------------
# Arden et systèmes d'équations
# ----------------------------------------------------------------------
def test_lemme_d_arden():
    assert str(arden_lemma(parse("a"), parse("b"))) == "a*b"
    assert arden_lemma(EMPTY, parse("b")) == parse("b")
    assert arden_lemma(parse("a"), EMPTY) == EMPTY


def test_systeme_d_equations_affichage():
    system = td3_a().equation_system()
    texte = str(system)
    assert texte.splitlines()[0] == "X1 = a X2 + b X3"
    assert "X2 = a X2 + b X3 + ε" in texte
    assert isinstance(system, EquationSystem)


def test_resolution_du_systeme():
    system = td3_b().equation_system()
    assert NFA.from_regex(str(system.solve()), input_symbols={"a", "b"}).language_equals(td3_b())


def test_resolution_de_toutes_les_inconnues_donne_les_langages_residuels():
    d = td3_d()
    solutions = d.equation_system().solve_all()
    assert set(solutions) == {"1", "2", "3"}
    # X_2 = langage accepté à partir de l'état 2 (nombre de a ≡ 0 modulo 3)
    for w in mots("ab", 5):
        assert solutions["2"].matches(w) == (w.count("a") % 3 == 0)


def test_elimination_d_une_inconnue():
    system = td3_a().equation_system().eliminate("3")
    assert "3" not in system.coefficients
    assert "X3" not in str(system)


# ----------------------------------------------------------------------
# Exercices
# ----------------------------------------------------------------------
@pytest.mark.parametrize("type_", TYPES)
def test_generer_exercice_est_reproductible(type_):
    a, b = generer_exercice(type_, seed=7), generer_exercice(type_, seed=7)
    assert a.enonce == b.enonce and str(a.solution) == str(b.solution)


def test_exercices_corrections_valides():
    ex = generer_exercice("minimisation", seed=1)
    assert ex.solution.language_equals(ex.donnee) and ex.solution.is_minimal()
    ex = generer_exercice("determinisation", seed=2)
    assert ex.solution.language_equals(ex.donnee)
    ex = generer_exercice("automate_vers_regex", seed=3)
    assert (
        NFA.from_regex(ex.solution, input_symbols={"a", "b"}).language_equals(ex.donnee)
        or ex.solution == "∅"
    )
    ex = generer_exercice("regex_vers_automate", seed=4)
    assert ex.solution.language_equals(NFA.from_regex(ex.donnee, input_symbols={"a", "b"}))
    ex = generer_exercice("complement", seed=5)
    assert ex.solution.product(ex.donnee, "intersection").is_empty()


def test_type_d_exercice_inconnu():
    with pytest.raises(ValueError):
        generer_exercice("inconnu")


def test_generateurs_aleatoires():
    d = random_dfa(5, "abc", seed=0)
    assert d.is_complete() and d.final_states and len(d.states) == 5
    assert random_dfa(5, seed=1).transitions == random_dfa(5, seed=1).transitions
    n = random_nfa(5, seed=2, epsilon=True)
    assert isinstance(n, NFA)
    assert isinstance(random_regex(seed=3), str)
    with pytest.raises(ValueError):
        random_dfa(0)

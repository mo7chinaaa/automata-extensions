"""Tests aléatoires : chaque algorithme est confronté à sa définition « à la force brute »."""

import pytest

from automata_extensions.exercices import random_dfa, random_nfa
from automata_extensions.fa import ExtendedNFA as NFA
from automates import mots

GRAINES = range(25)
N = 6  # longueur maximale des mots testés


def tous(automate, n=N):
    return {
        w for w in mots("".join(sorted(automate.input_symbols)), n) if automate.accepts_input(w)
    }


@pytest.mark.parametrize("seed", GRAINES)
def test_determinisation_et_suppression_des_epsilon(seed):
    nfa = random_nfa(4, seed=seed, epsilon=True)
    assert tous(nfa.to_dfa()) == tous(nfa)
    assert tous(nfa.remove_epsilon_transitions()) == tous(nfa)
    assert tous(nfa.reverse()) == {w[::-1] for w in tous(nfa)}


@pytest.mark.parametrize("seed", GRAINES)
def test_minimisation_trois_methodes_concordent(seed):
    d = random_dfa(6, seed=seed)
    moore = d.minimize()
    assert tous(moore) == tous(d)
    assert len(moore.states) == len(d.minify().states)
    assert moore.is_minimal()
    b = d.brzozowski_minimize()
    assert b.is_isomorphic(moore.trim())
    assert len(d.myhill_nerode_classes()) == len(moore.states)
    assert len(d.residual_automaton().states) == len(moore.states)


@pytest.mark.parametrize("seed", GRAINES)
def test_operations_booleennes(seed):
    a, b = random_dfa(4, seed=seed), random_dfa(4, seed=seed + 100)
    A, B = tous(a), tous(b)
    assert tous(a.complement()) == set(mots("ab", N)) - A
    for mode, attendu in [
        ("intersection", A & B),
        ("union", A | B),
        ("difference", A - B),
        ("symmetric_difference", A ^ B),
    ]:
        assert tous(a.product(b, mode)) == attendu, mode
    if a.language_subset(b):
        assert A <= B
    else:  # un témoin explicite : mot de a qui n'est pas dans b
        (temoin,) = a.product(b, "difference").shortest_words()[:1]
        assert a.accepts_input(temoin) and not b.accepts_input(temoin)
    assert a.language_equals(b) == (a.distinguishing_word(b) is None)
    assert a.language_disjoint(b) == (not (A & B))
    w = a.distinguishing_word(b)
    if w is not None:
        assert a.accepts_input(w) != b.accepts_input(w)
        plus_courts = [x for x in mots("ab", len(w)) if len(x) < len(w)]
        assert all(a.accepts_input(x) == b.accepts_input(x) for x in plus_courts)


@pytest.mark.parametrize("seed", GRAINES)
def test_structure(seed):
    nfa = random_nfa(5, seed=seed, epsilon=True)
    assert tous(nfa.trim()) == tous(nfa)
    assert nfa.trim().is_trim() or nfa.is_empty()
    assert tous(nfa.complete()) == tous(nfa) and nfa.complete().is_complete()
    assert nfa.is_empty() == (not tous(nfa, 2 * 5 + 1))
    # langage infini <=> un mot accepté de longueur dans [n, 2n)
    n = len(nfa.states)
    infini = any(n <= len(w) < 2 * n for w in tous(nfa, 2 * n))
    assert nfa.is_infinite() == infini


@pytest.mark.parametrize("seed", GRAINES)
def test_plus_courts_mots(seed):
    nfa = random_nfa(5, seed=seed, epsilon=True)
    L = tous(nfa, 8)
    attendu = sorted(w for w in L if len(w) == min(map(len, L))) if L else []
    assert nfa.shortest_words() == attendu


@pytest.mark.parametrize("seed", GRAINES)
def test_langages_prefixes_clos(seed):
    nfa = random_nfa(4, seed=seed)
    L = tous(nfa)
    clos = all(w[:i] in L for w in L for i in range(len(w) + 1))
    assert nfa.is_prefix_closed() == clos
    plus_grand = tous(nfa.largest_prefix_closed_sublanguage())
    assert plus_grand == {w for w in L if all(w[:i] in L for i in range(len(w) + 1))}


@pytest.mark.parametrize("seed", GRAINES)
def test_conversions_vers_les_expressions_rationnelles(seed):
    d = random_dfa(3, seed=seed)
    for texte in (
        d.to_regex(),
        d.to_regex_optimum(),
        d.to_regex_arden(),
        d.to_regex_arden_optimum(),
    ):
        if texte == "∅":
            assert d.is_empty()
        else:
            assert tous(NFA.from_regex(texte, input_symbols={"a", "b"})) == tous(d), texte


@pytest.mark.parametrize("seed", GRAINES)
def test_grammaires(seed):
    nfa = random_nfa(4, seed=seed)
    g = nfa.to_grammar()
    alphabet = nfa.input_symbols
    assert tous(g.to_nfa(alphabet)) == tous(nfa)
    simple = g.simplify(eliminate_epsilon=True, merge_equivalent=True)
    assert tous(simple.to_nfa(alphabet)) == tous(nfa)
    for w in sorted(tous(nfa, 4))[:5]:
        assert simple.derivation(w) is not None


@pytest.mark.parametrize("seed", GRAINES)
def test_quotients_et_monoide(seed):
    d = random_dfa(4, seed=seed)
    for u in ["", "a", "ab", "ba"]:
        gauche = d.quotient_by_word(u)
        droite = d.right_quotient_by_word(u)
        for w in mots("ab", 4):
            assert gauche.accepts_input(w) == d.accepts_input(u + w)
            assert droite.accepts_input(w) == d.accepts_input(w + u)
    m = d.syntactic_monoid()
    assert len(m) >= 1
    assert all(m.word_to_element(w) in m.elements for w in mots("ab", 4))


@pytest.mark.parametrize("seed", GRAINES)
def test_thompson_et_derivees(seed):
    from automata_extensions.exercices import random_regex
    from automata_extensions.regex.ast import parse

    texte = random_regex(depth=4, seed=seed)
    r = parse(texte)
    ref = tous(NFA.from_regex(texte, input_symbols={"a", "b"}))
    assert tous(r.to_nfa({"a", "b"})) == ref
    assert tous(r.to_dfa({"a", "b"})) == ref
    assert {w for w in mots("ab", N) if r.matches(w)} == ref

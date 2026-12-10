import pytest

from automata_extensions.fa import ExtendedNFA as NFA
from automata_extensions.regex.ast import (
    EMPTY,
    EPS,
    Symbol,
    concat,
    parse,
    simplify_regex,
    star,
    union,
)


@pytest.mark.parametrize(
    "texte, attendu",
    [
        ("a(b|c)*", "a(b|c)*"),
        ("b|a", "a|b"),
        ("a|a", "a"),
        ("a*a*", "a*"),
        ("(a*)*", "a*"),
        ("(a|())*", "a*"),
        ("(a*|b)*", "(a|b)*"),
        ("()a", "a"),
        ("a()", "a"),
        ("(a|())b*", "a?b*"),
        ("a+", "aa*"),
        ("a?", "a?"),
        ("a\\*b", "a\\*b"),
        ("()", "()"),
        ("(a|b)*abb", "(a|b)*abb"),
    ],
)
def test_parse_et_simplification(texte, attendu):
    assert str(parse(texte)) == attendu
    assert simplify_regex(texte) == attendu


def test_str_est_stable():
    for t in ["(a|b)*abb", "a?b*", "(ab)?c", "a\\*b|c"]:
        assert str(parse(str(parse(t)))) == str(parse(t))


def test_union_canonique():
    assert parse("b|a|c") == parse("c|b|a")


@pytest.mark.parametrize("texte", ["", "a|", "|a", "(a", "a)", "*a", "a**b(", "\\"])
def test_parse_erreurs(texte):
    with pytest.raises(ValueError):
        parse(texte)


def test_constructeurs_intelligents():
    a, b = Symbol("a"), Symbol("b")
    assert union(a, EMPTY) == a
    assert union() == EMPTY
    assert concat(a, EPS, b) == concat(a, b)
    assert concat(a, EMPTY, b) == EMPTY
    assert concat() == EPS
    assert star(EMPTY) == EPS and star(EPS) == EPS
    assert star(star(a)) == star(a)
    assert union(EPS, star(a)) == star(a)  # ε absorbé


def test_nullable():
    assert parse("a*").nullable()
    assert parse("a?b*").nullable()
    assert not parse("ab").nullable()
    assert parse("()").nullable()
    assert parse("a|()").nullable()
    assert not EMPTY.nullable()


def test_derivees_de_brzozowski():
    r = parse("a*b")
    assert str(r.derivative("a")) == "a*b"
    assert r.derivative("b") == EPS
    assert r.derivative("c") == EMPTY
    assert parse("ab|ac").derivative("a") == parse("b|c")


def test_derivee_par_un_mot_et_matches():
    r = parse("(a|b)*abb")
    assert r.derivative_word("abb").nullable()  # abb ∈ L
    assert not r.derivative_word("abab").nullable()
    assert r.matches("aabb") and r.matches("abb") and not r.matches("abab")
    assert r.matches("") is False


@pytest.mark.parametrize(
    "texte", ["(a|b)*abb", "a*b*", "(ab|ba)*", "a?b?a?", "(a|b)*a(a|b)", "()", "a|b"]
)
def test_to_dfa_direct_equivalent_a_thompson(texte):
    dfa = parse(texte).to_dfa({"a", "b"})
    assert dfa.is_complete()
    assert dfa.language_equals(NFA.from_regex(texte, input_symbols={"a", "b"}))


def test_to_dfa_etats_sont_des_derivees():
    dfa = parse("ab*").to_dfa()
    assert dfa.initial_state == "ab*"
    assert "∅" in dfa.states


def test_to_dfa_nombre_fini_d_etats():
    # le DFA de Brzozowski de (a|b)*abb a au plus 8 états (les dérivées distinctes)
    dfa = parse("(a|b)*abb").to_dfa()
    assert 4 <= len(dfa.states) <= 8 and dfa.is_complete()


def test_to_nfa_thompson():
    nfa = parse("(a|b)*abb").to_nfa()
    assert nfa.accepts_input("aabb") and not nfa.accepts_input("abab")


def test_symboles_reserves_echappes():
    r = parse("\\(a\\)")
    assert r.matches("(a)") and str(r) == "\\(a\\)"


def test_taille_et_symboles():
    r = parse("ab|c*")
    assert r.symbols() == frozenset({"a", "b", "c"})
    assert r.size() > 1
    assert parse("a").simplify() == Symbol("a")

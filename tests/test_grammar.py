import pytest

from automata_extensions.fa import ExtendedDFA as DFA, ExtendedNFA as NFA
from automata_extensions.grammar import Grammar, Term
from automates import langage, td3_a, td3_b, td3_d, td3_e


def dfa(trans, initial, finals, symbols="ab"):
    states = set(trans)
    return DFA(
        states=states,
        input_symbols=set(symbols),
        transitions={q: dict(zip(symbols, targets)) for q, targets in trans.items()},
        initial_state=initial,
        final_states=set(finals),
    )


def simplifie(automate):
    return str(automate.to_grammar().simplify(eliminate_epsilon=True, merge_equivalent=True))


def test_to_grammar_sortie_du_cours():
    assert str(td3_a().to_grammar()) == "1 -> a 2 | b 3\n2 -> a 2 | b 3 | ε\n3 -> a 3 | b 3"


# Sorties exactes du notebook TD11
CAS_TD11 = [
    (td3_a, "1 -> a 1 | a"),
    (td3_b, "1 -> a 2 | b 1\n2 -> a 3 | b 2 | a\n3 -> a 3 | b 3 | a | b"),
    (td3_d, "1 -> a 2 | b 1 | a\n2 -> a 3 | b 2 | b\n3 -> a 1 | b 3"),
    (td3_e, "1 -> a 2 | a\n2 -> a 3\n3 -> a 1"),
    (
        lambda: dfa({"1": "23", "2": "31", "3": "12"}, "1", "2"),  # fig. 3.1 f
        "1 -> a 2 | b 3 | a\n2 -> a 3 | b 1\n3 -> a 1 | b 2 | b",
    ),
    (  # fig. 6.1 a : les états 3 et 4 sont fusionnés
        lambda: dfa({"1": "21", "2": "23", "3": "43", "4": "43"}, "1", "34"),
        "1 -> a 2 | b 1\n2 -> a 2 | b 4 | b\n4 -> a 4 | b 4 | a | b",
    ),
    (  # fig. 6.1 b : états finaux 1 et 4, l'axiome garde ε
        lambda: dfa({"1": "21", "2": "24", "3": "31", "4": "34"}, "1", "14"),
        "1 -> a 2 | b 1 | b | ε\n2 -> a 2 | b 4 | b\n3 -> a 3 | b 1 | b\n4 -> a 3 | b 4 | b",
    ),
    (  # fig. 10.1 b
        lambda: dfa({"1": "21", "2": "12"}, "1", "1"),
        "1 -> a 2 | b 1 | b | ε\n2 -> a 1 | b 2 | a",
    ),
    (  # fig. 10.1 d
        lambda: dfa({"1": "32", "2": "13", "3": "21"}, "1", "2"),
        "1 -> a 3 | b 2 | b\n2 -> a 1 | b 3\n3 -> a 2 | b 1 | a",
    ),
]


@pytest.mark.parametrize("fabrique, attendu", CAS_TD11)
def test_simplify_identique_au_cours(fabrique, attendu):
    assert simplifie(fabrique()) == attendu


@pytest.mark.parametrize("fabrique, _", CAS_TD11)
def test_la_grammaire_simplifiee_engendre_le_meme_langage(fabrique, _):
    automate = fabrique()
    simplifiee = automate.to_grammar().simplify(eliminate_epsilon=True, merge_equivalent=True)
    alphabet = automate.input_symbols
    assert simplifiee.to_nfa(alphabet).language_equals(automate)
    assert automate.to_grammar().to_nfa(alphabet).language_equals(automate)


def test_grammaire_vide_apres_simplification():
    vide = dfa({"1": "11"}, "1", "")
    g = vide.to_grammar().simplify()
    assert str(g) == "1 -> ∅"
    assert g.to_nfa().is_empty()


def test_simplify_sans_option_ne_retire_que_les_symboles_inutiles():
    g = td3_a().to_grammar().simplify()
    assert str(g) == "1 -> a 2\n2 -> a 2 | ε"  # 3 est improductif


def test_transitions_epsilon_donnent_des_regles_unitaires():
    from automates import eps_slide13

    g = eps_slide13().to_grammar()
    assert "0 -> 1 | a 0" in str(g)  # la transition ε 0 → 1 devient la règle unitaire 0 -> 1
    assert g.to_nfa().language_equals(eps_slide13())


# ----------------------------------------------------------------------
# Lecture et NFA
# ----------------------------------------------------------------------
def test_from_string():
    g = Grammar.from_string("S -> aS | b | ε")
    assert g.start == "S"
    assert g.nonterminals == frozenset({"S"})
    assert g.terminals == frozenset({"a", "b"})
    assert str(g) == "S -> a S | b | ε"
    assert g.is_right_linear()


def test_from_string_fleche_unicode_et_commentaires():
    g = Grammar.from_string("# exemple\nS → aS | b  # fin")
    assert str(g) == "S -> a S | b"


def test_from_string_declaration_des_non_terminaux():
    g = Grammar.from_string("N: PH GN\nPH -> GNGN\nGN -> a")
    assert g.productions["PH"] == [("GN", "GN")]


def test_from_string_regles_reparties_sur_plusieurs_lignes():
    g = Grammar.from_string("S -> a\nS -> b")
    assert g.productions["S"] == [(Term("a"),), (Term("b"),)]


@pytest.mark.parametrize("texte", ["", "# rien", "pas une regle"])
def test_from_string_invalide(texte):
    with pytest.raises(ValueError):
        Grammar.from_string(texte)


def test_to_nfa_noms_d_etats_du_cours():
    nfa = NFA.from_grammar_string("S -> abS | bcS | bbS | a | b")
    assert nfa.states == frozenset({"S", "S_1", "S_2", "S_3", "accept"})
    assert nfa.final_states == frozenset({"accept"})
    assert nfa.accepts_input("bcbba") and nfa.accepts_input("a") and not nfa.accepts_input("ab")


def test_to_nfa_langage_vide():
    nfa = NFA.from_grammar_string("S -> AB\nA -> ab\nB -> BB")
    assert nfa.states == frozenset({"q0"}) and nfa.is_empty()


def test_to_nfa_concatenation_de_non_terminaux():
    nfa = NFA.from_grammar_string("S -> AB | aA\nA -> a\nB -> b")
    assert langage(nfa) == {"ab", "aa"}


def test_to_nfa_grammaire_du_tp_phrases():
    nfa = NFA.from_grammar_string("""
        N: PH GN GV AF NF AM NM V C
        PH -> GNGV
        GN -> AFNF|AMNM
        GV -> VC
        V -> fait | etudie | donne
        NF -> etudiante | enseignante
        NM -> etudiant | enseignant
        AF -> une | l'
        AM -> un | l'
        C -> dutennis| duski| descours
        """)
    assert nfa.accepts_input("l'etudiantfaitduski")
    assert nfa.accepts_input("uneenseignantedonnedescours")
    assert not nfa.accepts_input("unetudiantefaitduski")  # un + étudiante : genres différents
    assert not nfa.accepts_input("uneetudiantfaitduski")
    assert not nfa.accepts_input("l'etudiantfaitduskiX")


def test_to_nfa_recursivite_a_droite_au_milieu_d_une_regle():
    nfa = NFA.from_grammar_string("S -> AB\nA -> aA | a\nB -> b")
    assert langage(nfa, 6) == {"a" * k + "b" for k in range(1, 6)}
    assert not nfa.accepts_input("b")


def test_to_nfa_refuse_la_recursivite_non_terminale():
    with pytest.raises(ValueError):
        NFA.from_grammar_string("S -> aSb | ab").to_dfa()


def test_analyse_de_grammaire():
    g = Grammar.from_string("S -> AB | a\nA -> ε | a\nB -> BB\nC -> c")
    assert g.nullable_nonterminals() == frozenset({"A"})
    assert g.productive_nonterminals() == frozenset({"S", "A", "C"})
    assert g.reachable_nonterminals() == frozenset({"S", "A", "B"})
    assert not Grammar.from_string("S -> aSb | ab").is_right_linear()


def test_elimination_des_epsilon_generale():
    g = Grammar.from_string("S -> AB\nA -> a | ε\nB -> b | ε")
    out = g.simplify(eliminate_epsilon=True)
    assert out.to_nfa().language_equals(g.to_nfa())
    assert all(rhs for nt in out.productions for rhs in out.productions[nt] if nt != out.start)


def test_fusion_des_non_terminaux_equivalents():
    g = Grammar.from_string("S -> aA | bB\nA -> a\nB -> a")
    out = g.simplify(merge_equivalent=True)
    assert len(out.nonterminals) == 2


# ----------------------------------------------------------------------
# Dérivations
# ----------------------------------------------------------------------
def test_derivation():
    g = Grammar.from_string("S -> aS | bT\nT -> c | ε")
    assert g.derivation("aabc") == ["S", "a S", "a a S", "a a b T", "a a b c"]
    assert g.derivation("ab") == ["S", "a S", "a b T", "a b"]
    assert g.derivation("ba") is None


def test_parse_tree():
    g = Grammar.from_string("S -> aS | b")
    tree = g.parse_tree("aab")
    assert tree.label == "S"
    assert tree.to_text().splitlines()[0] == "S"
    assert tree.to_text().count("S") == 3
    assert "digraph" in tree.to_dot()
    assert g.parse_tree("ba") is None


def test_derivation_refuse_une_grammaire_non_lineaire():
    with pytest.raises(ValueError):
        Grammar.from_string("S -> aSb | ab").derivation("ab")


def test_derivation_avec_regle_unitaire_cyclique():
    g = Grammar.from_string("S -> T | a\nT -> S")
    assert g.derivation("a") == ["S", "a"]

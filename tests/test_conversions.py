import pytest

from automata_extensions.fa import ExtendedDFA as DFA, ExtendedGNFA, ExtendedNFA as NFA
from automates import (
    cours6,
    cours6_bis,
    eps_slide13,
    fig_8_1_a,
    graphe,
    regex_nfa,
    td3_a,
    td3_b,
    td3_d,
    td3_e,
    troisieme_en_partant_de_la_fin,
    tout,
    vide,
)

AUTOMATES = {
    "td3_a": td3_a,
    "td3_b": td3_b,
    "td3_d": td3_d,
    "td3_e": td3_e,
    "cours6_min": lambda: cours6().minimize(),
    "cours6_bis": cours6_bis,
    "eps_slide13": eps_slide13,
    "fig_8_1_a": fig_8_1_a,
    "graphe": graphe,
    "tout": tout,
    "3e_en_partant_de_la_fin": troisieme_en_partant_de_la_fin,
}
METHODES = ["to_regex", "to_regex_optimum", "to_regex_arden", "to_regex_arden_optimum"]


@pytest.mark.parametrize("methode", METHODES)
@pytest.mark.parametrize("nom", sorted(AUTOMATES))
def test_regex_reconnait_le_meme_langage(nom, methode):
    automate = AUTOMATES[nom]()
    texte = getattr(automate, methode)()
    assert texte != "∅"
    reconnu = NFA.from_regex(texte, input_symbols=set(automate.input_symbols))
    assert reconnu.language_equals(automate), f"{nom}.{methode}() = {texte}"


@pytest.mark.parametrize("methode", METHODES)
def test_langage_vide_donne_le_langage_vide(methode):
    assert getattr(vide(), methode)() == "∅"


def test_resultats_connus():
    assert td3_a().to_regex() == "aa*"
    assert td3_a().to_regex_arden() == "aa*"
    assert tout().to_regex() == "(a|b)*"


def test_langage_du_mot_vide():
    d = DFA(
        states={"q", "p"},
        input_symbols={"a"},
        transitions={"q": {"a": "p"}, "p": {"a": "p"}},
        initial_state="q",
        final_states={"q"},
    )
    assert d.to_regex() == "()"


@pytest.mark.parametrize("nom", ["td3_b", "td3_d", "td3_e", "cours6_min", "fig_8_1_a"])
def test_optimum_jamais_plus_long(nom):
    a = AUTOMATES[nom]()
    assert len(a.to_regex_optimum()) <= len(a.to_regex())
    assert len(a.to_regex_arden_optimum()) <= len(a.to_regex_arden())


def test_optimum_trouve_l_expression_courte_du_cours():
    # le cours obtient (aaa)*a pour la fig. 3.1 e
    assert len(td3_e().to_regex_optimum()) <= len("(aaa)*a")
    assert len(td3_d().to_regex_optimum()) <= len("(b|ab*ab*a)*ab*")


def test_regex_ast_renvoie_un_arbre():
    r = td3_b().regex_ast()
    assert r.matches("baba") and not r.matches("bab")


def test_ordre_d_elimination_personnalise():
    a = td3_b()
    r1 = a.to_regex(order=["1", "2", "3"])
    r2 = a.to_regex(order=["3", "2", "1"])
    for r in (r1, r2):
        assert NFA.from_regex(r, input_symbols={"a", "b"}).language_equals(a)


def test_gnfa_vers_regex():
    g = ExtendedGNFA.from_nfa(regex_nfa("(a|b)*abb"))
    assert NFA.from_regex(g.to_regex(), input_symbols={"a", "b"}).language_equals(
        regex_nfa("(a|b)*abb")
    )


def test_gnfa_refuse_les_algorithmes_sur_les_mots():
    g = ExtendedGNFA.from_nfa(regex_nfa("ab"))
    with pytest.raises(TypeError):
        g.trim()


def test_symboles_speciaux_sont_echappes():
    nfa = NFA(
        states={"0", "1"},
        input_symbols={"+", "-"},
        transitions={"0": {"+": {"1"}, "-": {"1"}}, "1": {}},
        initial_state="0",
        final_states={"1"},
    )
    texte = nfa.to_regex()
    assert "\\+" in texte
    assert NFA.from_regex(texte, input_symbols={"+", "-"}).language_equals(nfa)


def test_regex_symboles_de_plusieurs_caracteres_dans_les_etats():
    nfa = NFA(
        states={"depart", "fin"},
        input_symbols={"a"},
        transitions={"depart": {"a": "fin"}, "fin": {}},  # cible donnée en chaîne : un seul état
        initial_state="depart",
        final_states={"fin"},
    )
    assert nfa.to_regex() == "a"

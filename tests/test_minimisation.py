import pytest

from automates import (
    cours6,
    cours6_bis,
    graphe,
    td3_a,
    td3_b,
    td3_d,
    troisieme_en_partant_de_la_fin,
    vide,
)

# Sorties exactes du notebook Cours06 (table des paires)
TABLE_X = (
    "   1  2  3  4  5  6  7\n2  X\n3  X  X\n4  X  X  X\n5  .  X  X  X\n"
    "6  X  X  X  .  X\n7  X  X  X  X  X  X\n8  X  .  X  X  X  X  X"
)
TABLE_ROUNDS = (
    "   1  2  3  4  5  6  7\n2  1\n3  0  0\n4  1  1  0\n5  .  1  0  1\n"
    "6  1  1  0  .  1\n7  2  1  0  1  1  1\n8  1  .  0  1  1  1  1"
)
TABLE_BIS_ROUNDS = (
    "   1  2  3  4  5  6\n2  1\n3  1  .\n4  0  0  0\n"
    "5  2  1  1  0\n6  2  1  1  0  .\n7  0  0  0  1  0  0"
)


def test_pair_table_str_identique_au_cours():
    assert cours6().pair_table_str(show_round=False) == TABLE_X
    assert cours6().pair_table_str(show_round=True) == TABLE_ROUNDS
    assert cours6_bis().pair_table_str(show_round=True) == TABLE_BIS_ROUNDS


def test_print_pair_table(capsys):
    cours6().print_pair_table(show_round=True)
    assert capsys.readouterr().out == TABLE_ROUNDS + "\n"


def test_distinguishable_pairs():
    pairs = cours6().distinguishable_pairs()
    assert pairs[frozenset({"1", "3"})] == 0  # 3 seul final
    assert frozenset({"1", "5"}) not in pairs  # équivalents
    assert pairs[frozenset({"1", "7"})] == 2


def test_equivalence_classes():
    classes = cours6().equivalence_classes()
    assert classes == frozenset(
        {frozenset("15"), frozenset("28"), frozenset("3"), frozenset("46"), frozenset("7")}
    )


def test_minimize_sorties_du_cours():
    m = cours6().minimize()
    assert m.states == frozenset(
        {frozenset("15"), frozenset("28"), frozenset("3"), frozenset("6"), frozenset("7")}
    )  # l'état 4, inaccessible, a disparu
    assert m.initial_state == frozenset("15")
    assert m.final_states == frozenset({frozenset("3")})


@pytest.mark.parametrize("fabrique", [cours6, cours6_bis, td3_a, td3_b, td3_d, graphe])
def test_minimize_conserve_le_langage_et_est_minimal(fabrique):
    d = fabrique()
    m = d.minimize()
    assert m.is_complete() and m.is_minimal()
    assert m.language_equals(d)


@pytest.mark.parametrize("fabrique", [cours6, cours6_bis, td3_b, td3_d])
def test_minimize_meme_taille_que_hopcroft(fabrique):
    d = fabrique()
    assert len(d.minimize().states) == len(d.minify().states)


def test_minimize_ajoute_un_puits_si_automate_partiel():
    m = graphe().minimize()
    assert any("⊥" in q for q in m.states)
    assert len(m.states) == 5


def test_minimize_depuis_un_nfa():
    m = troisieme_en_partant_de_la_fin().minimize()
    assert len(m.states) == 8
    assert m.language_equals(troisieme_en_partant_de_la_fin())


def test_is_minimal():
    assert not cours6().is_minimal()
    assert cours6().minimize().is_minimal()
    assert td3_a().is_minimal()
    assert not graphe().is_minimal()


def test_brzozowski_donne_le_dfa_minimal_emonde():
    d = graphe()
    b = d.brzozowski_minimize()
    assert b.language_equals(d)
    assert len(b.states) == len(d.minimize().states) - 1  # pas de puits : DFA partiel
    assert b.is_trim()


@pytest.mark.parametrize(
    "fabrique", [cours6, cours6_bis, td3_a, td3_b, td3_d, graphe, troisieme_en_partant_de_la_fin]
)
def test_brzozowski_est_isomorphe_au_minimal_emonde(fabrique):
    a = fabrique()
    b = a.brzozowski_minimize()
    minimal_emonde = a.minimize().trim()
    assert b.language_equals(a.minimize())
    assert len(b.states) == len(minimal_emonde.states)
    assert b.is_isomorphic(minimal_emonde)


def test_brzozowski_sur_cours6_donne_5_etats():
    assert len(cours6().brzozowski_minimize().states) == 5


def test_brzozowski_avec_transitions_epsilon():
    from automates import eps_slide13

    b = eps_slide13().brzozowski_minimize()
    assert b.language_equals(eps_slide13()) and len(b.states) == 3


def test_brzozowski_langage_vide():
    b = vide().brzozowski_minimize()
    assert len(b.states) == 1 and b.is_empty()


def test_minimiser_langage_vide():
    m = vide().minimize()
    assert len(m.states) == 1 and m.is_empty()

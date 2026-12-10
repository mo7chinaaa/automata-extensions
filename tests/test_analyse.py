from automata_extensions.fa import ExtendedGNFA, ExtendedNFA as NFA
from automates import cours6, graphe, td3_b, vide


def test_bfs_ordre_par_niveaux():
    assert graphe().bfs() == ["0", "1", "2", "3", "6", "4"]


def test_dfs_iteratif_et_recursif_donnent_le_meme_ordre():
    g = graphe()
    assert g.dfs() == ["0", "1", "3", "4", "2", "6"]
    assert g.dfs(recursive=True) == g.dfs()


def test_parcours_depuis_un_autre_etat():
    assert set(graphe().bfs("5")) == {"5", "0", "1", "2", "3", "4", "6"}
    assert graphe().bfs("4") == ["4"]


def test_etats_accessibles():
    assert graphe().accessible_states() == frozenset("012346")
    assert isinstance(graphe().accessible_states(), frozenset)


def test_etats_coaccessibles():
    assert graphe().coaccessible_states() == frozenset("012345")


def test_etats_utiles():
    assert graphe().useful_states() == frozenset("01234")


def test_predicats_sur_un_etat():
    g = graphe()
    assert g.is_accessible("3") and not g.is_accessible("5")
    assert g.is_coaccessible("5") and not g.is_coaccessible("6")
    assert g.is_useful("4") and not g.is_useful("6")


def test_is_trim():
    assert not graphe().is_trim()
    assert graphe().trim().is_trim()


def test_reachable_from_et_predecesseurs():
    g = graphe()
    assert g.reachable_from("3") == frozenset({"3", "4"})
    assert g.predecessor_states("3") == frozenset({"1", "2"})
    assert g.predecessor_states("3", transitive=True) == frozenset({"0", "1", "2", "3", "5"})


def test_composantes_fortement_connexes():
    nfa = NFA(
        states={"a", "b", "c", "d"},
        input_symbols={"x"},
        transitions={"a": {"x": {"b"}}, "b": {"x": {"c"}}, "c": {"x": {"a", "d"}}, "d": {}},
        initial_state="a",
        final_states={"d"},
    )
    comps = nfa.strongly_connected_components()
    assert sorted(map(sorted, comps)) == [["a", "b", "c"], ["d"]]


def test_scc_partitionne_les_etats():
    g = cours6()
    comps = g.strongly_connected_components()
    assert sorted(q for c in comps for q in c) == sorted(g.states)


def test_has_cycle_graphe_avec_boucle_accessible():
    assert graphe().has_cycle()  # boucle sur l'état mort 6


def test_has_cycle_apres_emondage():
    assert not graphe().trim().has_cycle()


def test_has_cycle_depuis_un_etat():
    g = graphe()
    assert not g.has_cycle_from("3")
    assert g.has_cycle_from("2")  # 2 -> 6 -> 6


def test_has_cycle_boucle_simple():
    assert td3_b().has_cycle()


def test_is_empty():
    assert vide().is_empty()
    assert not graphe().is_empty()


def test_langage_vide_si_final_inaccessible():
    d = graphe().induced_subautomaton({"0", "1", "2"})
    assert d.is_empty()


def test_is_finite_et_is_infinite():
    assert graphe().is_finite() and not graphe().is_infinite()
    assert td3_b().is_infinite()


def test_cycle_non_utile_ne_rend_pas_infini():
    # la boucle sur 6 est inaccessible vers un final : langage fini
    assert graphe().is_finite()


def test_cycle_epsilon_seul_ne_rend_pas_infini():
    nfa = NFA(
        states={"0", "1", "2"},
        input_symbols={"a"},
        transitions={"0": {"": {"1"}}, "1": {"": {"0"}, "a": {"2"}}, "2": {}},
        initial_state="0",
        final_states={"2"},
    )
    assert nfa.has_cycle()
    assert nfa.is_finite()


def test_gnfa_analyse_generique():
    from automata.fa.dfa import DFA as LibDFA

    d = LibDFA(
        states={"0", "1"},
        input_symbols={"a"},
        transitions={"0": {"a": "1"}, "1": {"a": "1"}},
        initial_state="0",
        final_states={"1"},
    )
    g = ExtendedGNFA.from_dfa(d)
    assert not g.is_empty()
    assert g.is_infinite()
    assert g.is_trim()

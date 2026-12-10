from automata_extensions.fa import ExtendedNFA as NFA
from automates import eps_slide13, graphe, td3_a, troisieme_en_partant_de_la_fin


def test_epsilon_closure_d_un_etat():
    assert eps_slide13().epsilon_closure("0") == frozenset({"0", "1", "2"})
    assert eps_slide13().epsilon_closure("2") == frozenset({"2"})


def test_epsilon_closure_d_un_ensemble():
    assert eps_slide13().epsilon_closure({"1"}) == frozenset({"1", "2"})
    assert eps_slide13().epsilon_closure(["1", "2"]) == frozenset({"1", "2"})


def test_epsilon_closure_d_un_etat_qui_est_un_ensemble():
    # états issus d'une déterminisation : ce sont des frozenset
    d = eps_slide13().to_dfa()
    initial = d.initial_state
    assert d.epsilon_closure(initial) == frozenset({initial})


def test_trace_dfa():
    steps = td3_a().trace("aab")
    assert [set(s) for s in steps] == [{"1"}, {"2"}, {"2"}, {"3"}]


def test_trace_nfa_ensembles_d_etats():
    steps = troisieme_en_partant_de_la_fin().trace("101")
    assert [set(s) for s in steps] == [{"0"}, {"0", "1"}, {"0", "2"}, {"0", "1", "3"}]


def test_trace_s_arrete_au_blocage():
    steps = graphe().trace("aaab")  # après « aa » on est en 3, qui n'a pas de transition sur a
    assert [set(s) for s in steps] == [{"0"}, {"1"}, {"3"}, set()]


def test_describe_run():
    assert td3_a().describe_run("aab") == "1 → 2 → 2 → 3 → reject"
    assert td3_a().describe_run("aa") == "1 → 2 → 2 → accept"


def test_describe_run_nfa():
    out = troisieme_en_partant_de_la_fin().describe_run("100")
    assert out.endswith("accept") and "{0, 1}" in out


def test_shortest_words_langage_fini():
    assert graphe().shortest_words() == ["aab", "bab"]


def test_shortest_words_langage_avec_mot_vide():
    assert eps_slide13().shortest_words() == [""]


def test_shortest_words_langage_vide():
    from automates import vide

    assert vide().shortest_words() == []


def test_shortest_words_separateur():
    nfa = NFA(
        states={"0", "1", "2"},
        input_symbols={"go", "stop"},
        transitions={"0": {"go": {"1"}}, "1": {"stop": {"2"}}, "2": {}},
        initial_state="0",
        final_states={"2"},
    )
    assert nfa.shortest_words(sep=" ") == ["go stop"]


def test_shortest_words_plusieurs_chemins_memes_mots_dedoublonnes():
    nfa = NFA.from_regex("ab|ab|a(b)", input_symbols={"a", "b"})
    assert nfa.shortest_words() == ["ab"]


def test_shortest_words_avec_cycle_epsilon():
    nfa = NFA(
        states={"0", "1", "2"},
        input_symbols={"a"},
        transitions={"0": {"": {"1"}}, "1": {"": {"0"}, "a": {"2"}}, "2": {}},
        initial_state="0",
        final_states={"2"},
    )
    assert nfa.shortest_words() == ["a"]

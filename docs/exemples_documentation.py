"""Jeu d'automates et exemples minimaux utilisés par ``generate_documentation.py``.

Chaque exemple est exécuté lors de la génération du PDF : la sortie affichée est la
sortie réelle, ce qui garantit des exemples exacts.
"""

SETUP = '''\
from automata_extensions.fa import ExtendedDFA as DFA, ExtendedNFA as NFA
from automata_extensions.fa import ExtendedGNFA
from automata_extensions.regex.ast import (
    parse, union, concat, star, symbol, simplify_regex)
from automata_extensions.regex.equations import arden_lemma
from automata_extensions.grammar import Grammar

# dfa : mots ayant au moins deux « a » (fig. 3.1 b du cours)
dfa = DFA(
    states={'1', '2', '3'}, input_symbols={'a', 'b'},
    transitions={'1': {'a': '2', 'b': '1'},
                 '2': {'a': '3', 'b': '2'},
                 '3': {'a': '3', 'b': '3'}},
    initial_state='1', final_states={'3'})

# A : le langage a a* (fig. 3.1 a)
A = DFA(
    states={'1', '2', '3'}, input_symbols={'a', 'b'},
    transitions={'1': {'a': '2', 'b': '3'},
                 '2': {'a': '2', 'b': '3'},
                 '3': {'a': '3', 'b': '3'}},
    initial_state='1', final_states={'2'})

# D3 : nombre de « a » congru à 1 modulo 3 (fig. 3.1 d)
D3 = DFA(
    states={'1', '2', '3'}, input_symbols={'a', 'b'},
    transitions={'1': {'a': '2', 'b': '1'},
                 '2': {'a': '3', 'b': '2'},
                 '3': {'a': '1', 'b': '3'}},
    initial_state='1', final_states={'2'})

# g : DFA partiel, état 5 inaccessible, état 6 sans issue ; langage {aab, bab}
g = DFA(
    states={'0', '1', '2', '3', '4', '5', '6'}, input_symbols={'a', 'b'},
    transitions={'0': {'a': '1', 'b': '2'}, '1': {'a': '3'},
                 '2': {'a': '3', 'b': '6'}, '3': {'b': '4'}, '4': {},
                 '5': {'a': '0'}, '6': {'b': '6'}},
    initial_state='0', final_states={'4'}, allow_partial=True)

# cours6 : DFA à 8 états du cours 6 (l'état 4 est inaccessible)
cours6 = DFA(
    states={'1', '2', '3', '4', '5', '6', '7', '8'}, input_symbols={'a', 'b'},
    transitions={'1': {'a': '2', 'b': '6'}, '2': {'a': '7', 'b': '3'},
                 '3': {'a': '1', 'b': '3'}, '4': {'a': '3', 'b': '7'},
                 '5': {'a': '8', 'b': '6'}, '6': {'a': '3', 'b': '7'},
                 '7': {'a': '7', 'b': '5'}, '8': {'a': '7', 'b': '3'}},
    initial_state='1', final_states={'3'})

# nfa : mots sur {a, b} qui se terminent par abb
nfa = NFA.from_regex('(a|b)*abb', input_symbols={'a', 'b'})

# eps : a* b* c* avec transitions epsilon (cours 8, slide 13)
eps = NFA(
    states={'0', '1', '2'}, input_symbols={'a', 'b', 'c'},
    transitions={'0': {'': {'1'}, 'a': {'0'}}, '1': {'': {'2'}, 'b': {'1'}},
                 '2': {'c': {'2'}}},
    initial_state='0', final_states={'2'})

# L : mots sur {a, b} qui se terminent par ab
L = NFA.from_regex('(a|b)*ab', input_symbols={'a', 'b'})

# gr : une grammaire linéaire à droite
gr = Grammar.from_string("S -> aS | bT\\nT -> c | ε")
'''

COURT = {  # mots clés de contexte pour les exemples
}

# Clés : "Classe.méthode" (ou "fonction"). Le dernier résultat d'expression est affiché.
EX = {
    # --- Analyse ------------------------------------------------------
    "ExtendedFA.bfs": "g.bfs()",
    "ExtendedFA.dfs": "print(g.dfs())\nprint(g.dfs(recursive=True))",
    "ExtendedFA.reachable_from": "sorted(g.reachable_from('3'))",
    "ExtendedFA.predecessor_states": "print(sorted(g.predecessor_states('3')))\n"
    "print(sorted(g.predecessor_states('3', transitive=True)))",
    "ExtendedFA.accessible_states": "sorted(g.accessible_states())",
    "ExtendedFA.coaccessible_states": "sorted(g.coaccessible_states())",
    "ExtendedFA.useful_states": "sorted(g.useful_states())",
    "ExtendedFA.is_accessible": "g.is_accessible('5')",
    "ExtendedFA.is_coaccessible": "g.is_coaccessible('6')",
    "ExtendedFA.is_useful": "g.is_useful('3')",
    "ExtendedFA.is_trim": "g.is_trim(), g.trim().is_trim()",
    "ExtendedFA.strongly_connected_components":
    "cyc = NFA(states={'a', 'b', 'c', 'd'}, input_symbols={'x'},\n"
    "          transitions={'a': {'x': {'b'}}, 'b': {'x': {'c'}},\n"
    "                       'c': {'x': {'a', 'd'}}, 'd': {}},\n"
    "          initial_state='a', final_states={'d'})\n"
    "[sorted(c) for c in cyc.strongly_connected_components()]",
    "ExtendedFA.has_cycle": "g.has_cycle(), g.trim().has_cycle()",
    "ExtendedFA.has_cycle_from": "g.has_cycle_from('3'), g.has_cycle_from('2')",
    "ExtendedFA.is_empty": "g.is_empty(), g.induced_subautomaton({'0', '1', '2'}).is_empty()",
    "ExtendedFA.is_infinite": "dfa.is_infinite(), g.is_infinite()",
    "ExtendedFA.is_finite": "dfa.is_finite(), g.is_finite()",
    # --- Structure ----------------------------------------------------
    "ExtendedFA.induced_subautomaton": "sorted(g.induced_subautomaton({'0', '1', '3', '4'}).states)",
    "ExtendedFA.trim": "sorted(g.trim().states)",
    "ExtendedFA.rename_states":
    "print(sorted(dfa.rename_states().states))\n"
    "dfa.rename_states({'1': 'x', '2': 'y', '3': 'z'}).initial_state",
    "ExtendedFA.is_deterministic": "dfa.is_deterministic(), eps.is_deterministic()",
    "ExtendedFA.is_complete": "g.is_complete(), g.complete().is_complete()",
    "ExtendedFA.complete": "sorted(g.complete().states)",
    "ExtendedFA.reverse": "nfa.reverse().accepts_input('bba'), nfa.reverse().accepts_input('abb')",
    "ExtendedFA.is_prefix_closed":
    "nfa.is_prefix_closed(), NFA.from_regex('a*b?', input_symbols={'a', 'b'}).is_prefix_closed()",
    "ExtendedFA.largest_prefix_closed_sublanguage":
    "p = NFA.from_regex('()|a|aab', input_symbols={'a', 'b'}).largest_prefix_closed_sublanguage()\n"
    "p.accepts_input('a'), p.accepts_input('aab')",
    # --- Mots ---------------------------------------------------------
    "ExtendedFA.epsilon_closure": "sorted(eps.epsilon_closure('0'))",
    "ExtendedFA.trace": "[sorted(s) for s in nfa.trace('abb')]",
    "ExtendedFA.describe_run": "print(dfa.describe_run('abab'))\nprint(nfa.describe_run('abb'))",
    "ExtendedFA.shortest_words": "g.shortest_words()",
    # --- Relations ----------------------------------------------------
    "ExtendedFA.product":
    "p = A.product(dfa, 'intersection')\np.accepts_input('aa'), p.accepts_input('a')",
    "ExtendedFA.distinguishing_word": "A.distinguishing_word(dfa)",
    "ExtendedFA.language_equals":
    "dfa.language_equals(NFA.from_regex('b*ab*a(a|b)*', input_symbols={'a', 'b'}))",
    "ExtendedFA.is_equivalent": "dfa.is_equivalent(dfa.minimize())",
    "ExtendedFA.language_subset":
    "dfa.language_subset(NFA.from_regex('(a|b)*a(a|b)*', input_symbols={'a', 'b'}))",
    "ExtendedFA.language_disjoint":
    "A.language_disjoint(NFA.from_regex('b*', input_symbols={'a', 'b'}))",
    "ExtendedFA.is_universal": "A.union(A.complement()).is_universal(), A.is_universal()",
    "ExtendedFA.is_isomorphic": "dfa.is_isomorphic(dfa.rename_states()), dfa.is_isomorphic(A)",
    "ExtendedFA.synchronized_product":
    "machine = NFA(states={'repos', 'paye', 'servi'}, input_symbols={'jeton', 'cafe', 'rendre'},\n"
    "              transitions={'repos': {'jeton': {'paye'}},\n"
    "                           'paye': {'cafe': {'servi'}, 'rendre': {'repos'}},\n"
    "                           'servi': {'jeton': {'paye'}}},\n"
    "              initial_state='repos', final_states={'repos'})\n"
    "client = NFA(states={'veut', 'attend'}, input_symbols={'jeton', 'cafe', 'boire'},\n"
    "             transitions={'veut': {'jeton': {'attend'}},\n"
    "                          'attend': {'cafe': {'veut'}, 'boire': {'attend'}}},\n"
    "             initial_state='veut', final_states={'veut'})\n"
    "p = machine.synchronized_product(client)\n"
    "print(p.initial_state, sorted(p.states))\n"
    "p.transitions['(paye,attend)']['rendre'], p.transitions['(paye,attend)']['boire']",
    # --- Minimisation -------------------------------------------------
    "ExtendedFA.distinguishable_pairs":
    "pairs = cours6.distinguishable_pairs()\n"
    "sorted((sorted(p), r) for p, r in pairs.items())[:4]",
    "ExtendedFA.pair_table_str": "print(cours6.pair_table_str())",
    "ExtendedFA.print_pair_table": "cours6.print_pair_table(show_round=True)",
    "ExtendedFA.equivalence_classes": "sorted(sorted(c) for c in cours6.equivalence_classes())",
    "ExtendedFA.is_minimal": "cours6.is_minimal(), cours6.minimize().is_minimal()",
    "ExtendedFA.minimize": "sorted(sorted(c) for c in cours6.minimize().states)",
    "ExtendedFA.brzozowski_minimize": "len(cours6.brzozowski_minimize().states)",
    # --- Conversions --------------------------------------------------
    "ExtendedFA.regex_ast": "r = dfa.regex_ast()\nprint(r)\nr.matches('baba'), r.matches('bab')",
    "ExtendedFA.to_regex": "print(A.to_regex())\nprint(dfa.to_regex())",
    "ExtendedFA.to_regex_optimum": "print(D3.to_regex())\nprint(D3.to_regex_optimum())",
    "ExtendedFA.equation_system": "print(dfa.equation_system())",
    "ExtendedFA.to_regex_arden": "dfa.to_regex_arden()",
    "ExtendedFA.to_regex_arden_optimum": "D3.to_regex_arden_optimum()",
    "ExtendedFA.to_gnfa": "len(nfa.to_gnfa().states)",
    # --- Grammaire ----------------------------------------------------
    "ExtendedFA.to_grammar": "print(A.to_grammar())",
    # --- Algèbre ------------------------------------------------------
    "ExtendedFA.quotient_by_word":
    "q = A.quotient_by_word('a')   # a⁻¹(aa*) = a*\nq.accepts_input(''), q.accepts_input('aaa'), q.accepts_input('b')",
    "ExtendedFA.right_quotient_by_word":
    "q = nfa.right_quotient_by_word('b')   # mots w tels que wb ∈ L\nq.accepts_input('ab'), q.accepts_input('abb')",
    "ExtendedFA.myhill_nerode_classes": "L.myhill_nerode_classes()",
    "ExtendedFA.residual_automaton": "sorted(L.residual_automaton().states)",
    "ExtendedFA.transition_monoid": "len(dfa.transition_monoid())",
    "ExtendedFA.syntactic_monoid": "m = dfa.syntactic_monoid()\nlen(m), m.is_aperiodic()",
    "ExtendedFA.merge_states": "cours6.merge_states(cours6.equivalence_classes()).language_equals(cours6)",
    "ExtendedFA.project":
    "img = NFA.from_regex('ab*', input_symbols={'a', 'b'}).project({'a': 'x', 'b': 'y'})\n"
    "img.accepts_input('xyy'), sorted(img.input_symbols)",
    "TransitionMonoid.word_to_element": "m = dfa.syntactic_monoid()\nm.word_to_element('a')",
    "TransitionMonoid.product":
    "m = dfa.syntactic_monoid()\nf = m.word_to_element('a')\nm.product(f, f) == m.word_to_element('aa')",
    "TransitionMonoid.identity": "dfa.syntactic_monoid().identity()",
    "TransitionMonoid.idempotents": "dfa.syntactic_monoid().idempotents()",
    "TransitionMonoid.is_commutative": "dfa.syntactic_monoid().is_commutative(), L.syntactic_monoid().is_commutative()",
    "TransitionMonoid.is_aperiodic": "dfa.syntactic_monoid().is_aperiodic()",
    "TransitionMonoid.cayley_table": "print(dfa.syntactic_monoid().cayley_table())",
    # --- Visualisation ------------------------------------------------
    "ExtendedFA.to_dot": "print(A.to_dot())",
    "ExtendedFA.dot": "A.dot() == A.to_dot()",
    "ExtendedFA.to_svg": "svg = A.to_svg()\nsvg.count('<g id=\"node'), svg.startswith('<?xml')",
    "ExtendedFA.to_png":
    "import os, tempfile\nchemin = os.path.join(tempfile.mkdtemp(), 'automate.png')\n"
    "A.to_png(chemin)\nos.path.getsize(chemin) > 0",
    "ExtendedFA.to_pdf":
    "import os, tempfile\nchemin = os.path.join(tempfile.mkdtemp(), 'automate.pdf')\n"
    "A.to_pdf(chemin)\nos.path.getsize(chemin) > 0",
    "ExtendedFA.to_tikz": "print(A.to_tikz())",
    # --- Alias et opérations -----------------------------------------
    "ExtendedFA.concatenation": "A.concatenation(A).accepts_input('aa'), A.concatenation(A).accepts_input('a')",
    "ExtendedFA.star": "A.star().accepts_input(''), A.star().accepts_input('aaa')",
    # --- ExtendedDFA ------------------------------------------------
    "ExtendedDFA.to_dfa": "A.to_dfa().language_equals(A)",
    "ExtendedDFA.determinize": "A.determinize().language_equals(A)",
    "ExtendedDFA.to_nfa": "type(A.to_nfa()).__name__",
    "ExtendedDFA.remove_epsilon_transitions": "A.remove_epsilon_transitions().language_equals(A)",
    "ExtendedDFA.complement":
    "c = g.complement()\nprint(sorted(c.states))\nc.accepts_input('aab'), c.accepts_input('b')",
    "ExtendedDFA.concatenate": "c = A.concatenate(A)\ntype(c).__name__, c.accepts_input('aaa'), c.accepts_input('a')",
    "ExtendedDFA.kleene_star": "A.kleene_star().accepts_input('aaaa')",
    # --- ExtendedNFA ------------------------------------------------
    "ExtendedNFA.from_grammar": "NFA.from_grammar(Grammar.from_string('S -> aS | b')).accepts_input('aab')",
    "ExtendedNFA.from_grammar_string":
    "n = NFA.from_grammar_string('S -> abS | a | b')\nsorted(n.states), n.accepts_input('aba')",
    "ExtendedNFA.to_dfa": "sorted(sorted(s) for s in nfa.to_dfa().states)",
    "ExtendedNFA.determinize": "nfa.determinize().language_equals(nfa)",
    "ExtendedNFA.to_nfa": "nfa.to_nfa().language_equals(nfa)",
    "ExtendedNFA.complement": "nfa.complement().accepts_input('ab'), nfa.complement().accepts_input('abb')",
    "ExtendedNFA.remove_epsilon_transitions": "r = eps.remove_epsilon_transitions()\nsorted(r.final_states), r.transitions['0']['a'] == frozenset({'0', '1', '2'})",
    "ExtendedNFA.difference":
    "u = NFA.from_regex('a*', input_symbols={'a', 'b'})\nv = NFA.from_regex('aa*', input_symbols={'a', 'b'})\n"
    "d = u.difference(v)\nd.accepts_input(''), d.accepts_input('a')",
    "ExtendedNFA.symmetric_difference":
    "u = NFA.from_regex('a*', input_symbols={'a', 'b'})\nv = NFA.from_regex('b*', input_symbols={'a', 'b'})\n"
    "s = u.symmetric_difference(v)\ns.accepts_input('aa'), s.accepts_input('')",
    # --- ExtendedGNFA ------------------------------------------------
    "ExtendedGNFA.to_gnfa": "h = nfa.to_gnfa()\nh.to_gnfa().states == h.states",
    "ExtendedGNFA.eliminate_state":
    "h = nfa.to_gnfa()\nq = next(q for q in sorted(h.states, key=str)\n         if q not in (h.initial_state, h.final_state))\n"
    "len(h.states), len(h.eliminate_state(q).states)",
    "ExtendedGNFA.eliminate_all": "list(nfa.to_gnfa().eliminate_all().iter_transitions())",
    # --- Regex --------------------------------------------------------
    "Regex.nullable": "parse('a*').nullable(), parse('ab').nullable()",
    "Regex.derivative": "print(parse('a*b').derivative('a'))\nprint(parse('a*b').derivative('b'))",
    "Regex.symbols": "sorted(parse('ab|c').symbols())",
    "Regex.size": "parse('ab|c').size()",
    "Regex.simplify": "str(parse('a|a').simplify())",
    "Regex.derivative_word": "str(parse('(a|b)*abb').derivative_word('abb'))",
    "Regex.matches": "r = parse('(a|b)*abb')\nr.matches('aabb'), r.matches('abab')",
    "Regex.to_dfa": "d = parse('(a|b)*abb').to_dfa()\nlen(d.states), d.accepts_input('babb')",
    "Regex.to_nfa": "n = parse('(a|b)*abb').to_nfa()\nlen(n.states), n.accepts_input('aabb')",
    "union": "str(union(parse('b'), parse('a'), parse('a')))",
    "concat": "str(concat(parse('a'), parse('()'), parse('b*')))",
    "star": "str(star(star(parse('a')))), str(star(parse('a|()')))",
    "symbol": "str(symbol('a'))",
    "parse": "r = parse('a(b|c)*')\nprint(r)\nr.matches('abcb')",
    "simplify_regex": "simplify_regex('(a*)*'), simplify_regex('(a|())b*')",
    # --- Équations ----------------------------------------------------
    "EquationSystem.variables": "dfa.equation_system().variables",
    "EquationSystem.eliminate": "print(dfa.equation_system().eliminate('3'))",
    "EquationSystem.solve": "str(dfa.equation_system().solve())",
    "EquationSystem.solve_all": "{q: str(r) for q, r in A.equation_system().solve_all().items()}",
    "arden_lemma": "str(arden_lemma(parse('a'), parse('b')))",
    # --- Grammaires ---------------------------------------------------
    "Grammar.nonterminals": "sorted(gr.nonterminals)",
    "Grammar.terminals": "sorted(gr.terminals)",
    "Grammar.from_string": "print(Grammar.from_string('N: PH GN\\nPH -> GNGN\\nGN -> a | b'))",
    "Grammar.nullable_nonterminals": "sorted(gr.nullable_nonterminals())",
    "Grammar.productive_nonterminals": "sorted(Grammar.from_string('S -> AB | a\\nA -> a\\nB -> BB').productive_nonterminals())",
    "Grammar.reachable_nonterminals": "sorted(Grammar.from_string('S -> aA\\nA -> a\\nB -> b').reachable_nonterminals())",
    "Grammar.is_right_linear": "gr.is_right_linear(), Grammar.from_string('S -> aSb | ab').is_right_linear()",
    "Grammar.simplify":
    "print(A.to_grammar())\nprint()\nprint(A.to_grammar().simplify(eliminate_epsilon=True, merge_equivalent=True))",
    "Grammar.to_nfa": "gr.to_nfa().accepts_input('abc'), gr.to_nfa().accepts_input('ba')",
    "Grammar.derivation": "gr.derivation('aabc')",
    "Grammar.parse_tree": "print(gr.parse_tree('ab'))",
    "ParseTree.to_text": "print(gr.parse_tree('abc').to_text())",
    "ParseTree.to_dot": "print(gr.parse_tree('b').to_dot())",
    # --- Exercices ----------------------------------------------------
    "random_dfa": "d = random_dfa(3, seed=1)\nd.transitions, sorted(d.final_states)",
    "random_nfa": "n = random_nfa(3, seed=1)\nsorted(n.states), n.initial_state",
    "random_regex": "random_regex(seed=5), random_regex(depth=4, seed=2)",
    "generer_exercice":
    "ex = generer_exercice('minimisation', seed=1)\nprint(ex.enonce)\nprint(len(ex.donnee.states), '->', len(ex.solution.states), 'états')",
    # --- Utilitaires ---------------------------------------------------
    "natural_key": "sorted(['q10', 'q2', 'q1'], key=natural_key)",
    "state_key": "sorted([frozenset({'b'}), 'a', 3], key=state_key)",
    "sorted_states": "sorted_states({'q10', 'q2', '⊥'})",
    "state_name": "state_name(frozenset({'1'})), state_name('q0')",
    "fresh_state": "fresh_state({'⊥'}), fresh_state({'q'}, 'p')",
}

IMPORTS_EXTRA = (
    "from automata_extensions.exercices import random_dfa, random_nfa, random_regex, generer_exercice\n"
    "from automata_extensions.utils import natural_key, state_key, sorted_states, state_name, fresh_state\n"
)

# automata-extensions

Extension pédagogique de la bibliothèque Python **[automata-lib](https://github.com/caleb531/automata)**
(version **9.2.0**) : plus de 70 algorithmes sur les automates finis, les expressions rationnelles
et les grammaires régulières, pensés pour accompagner un cours de théorie des langages
(L2 Informatique, INF352 – *Automates et langages*).

> **Auteur** : Mohamed Yacine MOKRANE
> **Bibliothèque d'origine** : [automata-lib](https://github.com/caleb531/automata) de Caleb Evans et
> contributeurs, licence MIT. Ce projet **ne modifie aucun fichier** d'automata-lib : il l'étend par
> héritage et mixins.

## Sommaire

1. [Fonctionnalités](#fonctionnalités)
2. [Installation](#installation)
3. [Exemples d'utilisation](#exemples-dutilisation)
4. [Architecture](#architecture)
5. [Tests et qualité du code](#tests-et-qualité-du-code)
6. [Documentation](#documentation)
7. [Licence et crédits](#licence-et-crédits)

## Fonctionnalités

Les classes `ExtendedDFA`, `ExtendedNFA` et `ExtendedGNFA` héritent de celles d'automata-lib et
ajoutent les méthodes ci-dessous. La plupart sont écrites **une seule fois** au niveau `FA` et
fonctionnent donc pour les DFA, NFA (avec transitions ε) et GNFA.

| Famille | Méthodes principales |
|---|---|
| **Parcours et accessibilité** | `bfs`, `dfs` (itératif/récursif), `accessible_states`, `coaccessible_states`, `useful_states`, `is_accessible`, `is_coaccessible`, `is_trim`, `reachable_from`, `predecessor_states` |
| **Graphe** | `strongly_connected_components` (Tarjan), `has_cycle`, `has_cycle_from` |
| **Décisions sur le langage** | `is_empty`, `is_finite`, `is_infinite`, `is_universal`, `is_prefix_closed` |
| **Structure** | `trim`, `induced_subautomaton`, `rename_states`, `is_complete`, `complete`, `complement`, `reverse`, `is_deterministic` |
| **Mots et simulation** | `epsilon_closure`, `trace`, `describe_run`, `shortest_words` |
| **Relations entre automates** | `product` (union, intersection, différence, différence symétrique), `language_subset`, `language_equals`, `language_disjoint`, `is_isomorphic`, `distinguishing_word` (contre-exemple), `synchronized_product` |
| **Minimisation** | `distinguishable_pairs`, `pair_table_str` / `print_pair_table`, `equivalence_classes`, `is_minimal`, `minimize`, `brzozowski_minimize` |
| **Déterminisation et ε** | `to_dfa` / `determinize` (sous-ensembles), `remove_epsilon_transitions`, `to_nfa` |
| **Automate → expression rationnelle** | `to_regex`, `to_regex_optimum` (élimination d'états), `to_regex_arden`, `to_regex_arden_optimum`, `equation_system`, `to_gnfa`, `eliminate_state` |
| **Expression → automate** | `Regex.to_nfa` (Thompson), `Regex.to_dfa` (dérivées de Brzozowski), `derivative`, `nullable`, `simplify` |
| **Opérations sur les langages** | `concatenate`, `kleene_star`, `difference`, `largest_prefix_closed_sublanguage`, quotients `quotient_by_word` / `right_quotient_by_word` |
| **Grammaires** | `to_grammar`, `Grammar.simplify`, `NFA.from_grammar_string`, `Grammar.derivation`, `Grammar.parse_tree` |
| **Algèbre** | `myhill_nerode_classes`, `residual_automaton`, `syntactic_monoid`, `transition_monoid`, `merge_states`, `project` |
| **Visualisation** | `to_dot`, `to_svg`, `to_png`, `to_pdf`, `to_tikz` (sans Graphviz) |
| **Exercices** | `generer_exercice`, `random_dfa`, `random_nfa`, `random_regex` |

Conventions : aucune méthode ne modifie l'automate (les automates sont immuables) ; une
transformation renvoie un nouvel automate, ce qui permet d'enchaîner
`dfa.trim().minimize().to_regex()`. Les prédicats s'appellent `is_*` et les conversions `to_*`.

## Installation

**Prérequis**

- Python **3.9 ou plus** (testé avec Python 3.12) ;
- [Graphviz](https://graphviz.org/download/) (commande `dot`) pour l'affichage des diagrammes et les
  exports SVG/PNG/PDF (l'export TikZ n'en a pas besoin) ;
- `automata-lib` **9.2.0** (version figée, installée automatiquement).

```bash
# 1. récupérer le dépôt
git clone https://github.com/VOTRE-COMPTE/automata-extensions.git
cd automata-extensions

# 2. (recommandé) créer un environnement virtuel
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate

# 3. installer le paquet en mode éditable (avec les dépendances)
pip install -e .
```

Installation de Graphviz : `winget install Graphviz.Graphviz` (Windows),
`brew install graphviz` (macOS), `sudo apt install graphviz` (Linux).

Vérification :

```bash
python -m pytest
```

## Exemples d'utilisation

```python
from automata_extensions.fa import ExtendedDFA as DFA, ExtendedNFA as NFA

# Automate du cours : mots ayant au moins deux « a »
dfa = DFA(
    states={'1', '2', '3'},
    input_symbols={'a', 'b'},
    transitions={'1': {'a': '2', 'b': '1'},
                 '2': {'a': '3', 'b': '2'},
                 '3': {'a': '3', 'b': '3'}},
    initial_state='1',
    final_states={'3'},
)
```

### Analyse et simulation

```python
dfa.accessible_states()            # frozenset({'1', '2', '3'})
dfa.is_trim()                      # True
dfa.is_infinite()                  # True
dfa.describe_run("abab")           # '1 → 2 → 2 → 3 → 3 → accept'
dfa.shortest_words()               # ['aa']
```

### Complétion, complément, minimisation

```python
partiel = NFA.from_regex("ab*", input_symbols={'a', 'b'}).to_dfa()
partiel.is_complete()              # False
partiel.complete()                 # ajoute un état puits ⊥
partiel.complement().accepts_input("b")   # True

dfa.minimize().is_minimal()        # True
dfa.print_pair_table(show_round=True)
```

### Expressions rationnelles

```python
dfa.to_regex()                     # 'b*ab*a(a|b)*'
dfa.to_regex_optimum()             # la plus courte trouvée parmi plusieurs ordres d'élimination
dfa.to_regex_arden()               # par le lemme d'Arden
print(dfa.equation_system())       # X1 = b X1 + a X2 ... (une équation par état)
```

### Grammaires

```python
g = dfa.to_grammar()
print(g.simplify(eliminate_epsilon=True, merge_equivalent=True))

nfa = NFA.from_grammar_string("S -> abS | a | b")
nfa.accepts_input("aba")           # True
```

### Relations entre automates

```python
a = NFA.from_regex("(a|b)*abb", input_symbols={'a', 'b'})
b = NFA.from_regex("(a|b)*ab", input_symbols={'a', 'b'})
a.language_subset(b)               # False
a.distinguishing_word(b)           # 'ab' : un mot accepté par un seul des deux
a.language_equals(a.to_dfa().minimize())   # True
```

### Dérivées de Brzozowski et monoïde syntaxique

```python
from automata_extensions.regex.ast import parse

r = parse("(a|b)*abb")
str(r.derivative('a'))             # 'bb|(a|b)*abb'
r.to_dfa().is_complete()           # True

dfa.syntactic_monoid().is_aperiodic()   # True
```

### Export

```python
print(dfa.to_dot())                # description Graphviz
dfa.to_svg("automate.svg")
print(dfa.to_tikz(standalone=True))  # document LaTeX compilable
```

Des notebooks de démonstration, inspirés des TD du cours, sont dans [`notebooks/`](notebooks/).

## Architecture

```
automata_extensions/
├── fa/
│   ├── base.py            ExtendedFA : tous les algorithmes communs
│   ├── dfa.py             ExtendedDFA  (spécialisations déterministes)
│   ├── nfa.py             ExtendedNFA  (ε, déterminisation, grammaires)
│   ├── gnfa.py            ExtendedGNFA (élimination d'états)
│   └── mixins/
│       ├── analyse.py         parcours, accessibilité, SCC, cycles
│       ├── structure.py       trim, complete, reverse, préfixes clos
│       ├── mots.py            ε-fermeture, traces, plus courts mots
│       ├── relations.py       produit, équivalence, isomorphisme
│       ├── minimisation.py    table des paires, Moore, Brzozowski
│       ├── conversions.py     automate → regex, Arden, GNFA
│       ├── grammaire.py       automate → grammaire
│       ├── algebre.py         Myhill–Nerode, monoïde syntaxique
│       └── visualisation.py   DOT, SVG, PNG, PDF, TikZ
├── regex/                 arbre syntaxique, dérivées, Thompson, équations
├── grammar/               grammaires régulières, simplification, arbres de dérivation
└── exercices.py           génération d'exercices avec correction
```

`ExtendedFA(AnalyseMixin, ..., FA)` regroupe les mixins ; `ExtendedDFA(ExtendedFA, DFA)`,
`ExtendedNFA(ExtendedFA, NFA)` et `ExtendedGNFA(ExtendedFA, GNFA)` n'ajoutent que ce qui dépend du
type d'automate. Règles suivies pour les mixins : pas de `__init__`, pas d'état interne, nom en
`…Mixin`, placés avant la classe de la bibliothèque dans l'héritage.

## Tests et qualité du code

```bash
python -m pytest                              # 608 tests
python -m pytest --cov=automata_extensions    # couverture (99 %)
flake8 automata_extensions tests              # style PEP 8 (lignes ≤ 99 caractères)
```

Chaque algorithme est testé sur un cas nominal, un cas limite, un automate vide, un automate à un
état et des états inaccessibles. Des tests de non-régression reprennent les sorties exactes des
notebooks du cours (table des paires, grammaires simplifiées, produit synchronisé du TD12…).

## Documentation

Chaque méthode a une docstring (paramètres, valeur de retour, **complexité**, références).

La **documentation PDF exhaustive** est dans [`docs/documentation.pdf`](docs/documentation.pdf) :
49 pages, 138 classes/fonctions/méthodes, chacune avec sa signature, sa description et un
**exemple minimal exécutable dont la sortie est réelle**. Pour la régénérer :

```bash
pip install -e ".[docs]"
python docs/generate_documentation.py
```

La génération échoue si un exemple ne s'exécute pas ou si une fonction publique n'a pas d'exemple.

## Licence et crédits

Distribué sous licence **MIT** (fichier [`LICENSE`](LICENSE)).

Ce projet repose sur **automata-lib**, © 2016-2025 Caleb Evans, licence MIT :
<https://github.com/caleb531/automata>.

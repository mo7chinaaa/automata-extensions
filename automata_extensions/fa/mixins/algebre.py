"""Outils algébriques : quotients, classes de Myhill–Nerode, monoïde syntaxique, morphismes."""

from __future__ import annotations

from collections import deque
from typing import Any, Dict, Iterable, List, Mapping, Tuple

from automata_extensions.utils import EPSILON, fresh_state, sorted_states


class TransitionMonoid:
    """Monoïde de transition d'un DFA complet.

    Chaque élément est une fonction ``Q → Q`` induite par un mot.  Le
    monoïde de transition du DFA *minimal* est le **monoïde syntaxique** du langage.

    Attributes
    ----------
    elements : dict
        Tuple d'images (dans l'ordre de ``states``) → plus court mot représentant.
    states : list
        États du DFA, dans l'ordre utilisé pour les tuples.
    """

    def __init__(self, dfa):
        self.states = sorted_states(dfa.states)
        self.symbols = sorted(dfa.input_symbols)
        index = {q: i for i, q in enumerate(self.states)}
        self._step = {
            a: tuple(index[dfa.transitions[q][a]] for q in self.states) for a in self.symbols
        }
        identity = tuple(range(len(self.states)))
        self.elements: Dict[Tuple[int, ...], str] = {identity: ""}
        queue = deque([identity])
        while queue:
            f = queue.popleft()
            for a in self.symbols:
                g = tuple(self._step[a][i] for i in f)  # lire w puis a
                if g not in self.elements:
                    self.elements[g] = self.elements[f] + a
                    queue.append(g)
        self._by_word = {w: f for f, w in self.elements.items()}

    def __len__(self) -> int:
        return len(self.elements)

    def word_to_element(self, word: Iterable[str]) -> Tuple[int, ...]:
        """Élément du monoïde associé à un mot."""
        f = tuple(range(len(self.states)))
        for a in word:
            f = tuple(self._step[a][i] for i in f)
        return f

    def product(self, f: Tuple[int, ...], g: Tuple[int, ...]) -> Tuple[int, ...]:
        """Produit ``f · g`` (lire d'abord ``f`` puis ``g``)."""
        return tuple(g[i] for i in f)

    def identity(self) -> Tuple[int, ...]:
        return tuple(range(len(self.states)))

    def idempotents(self) -> List[str]:
        """Représentants des éléments idempotents (``e·e = e``)."""
        return [w for f, w in self.elements.items() if self.product(f, f) == f]

    def is_commutative(self) -> bool:
        """Teste ``f·g = g·f`` pour tous les éléments."""
        els = list(self.elements)
        return all(self.product(f, g) == self.product(g, f) for f in els for g in els)

    def is_aperiodic(self) -> bool:
        """Teste si le monoïde est apériodique (``f^n = f^(n+1)`` pour un n).

        Par le théorème de Schützenberger, le langage est alors sans étoile
        quand le monoïde est le monoïde syntaxique.
        """
        for f in self.elements:
            seen = [f]
            cur = f
            while True:
                nxt = self.product(cur, f)
                if nxt == cur:
                    break
                if nxt in seen:
                    return False
                seen.append(nxt)
                cur = nxt
        return True

    def cayley_table(self) -> str:
        """Table de multiplication (éléments = plus court mot, ``ε`` pour l'identité)."""
        names = {f: (w if w else "ε") for f, w in self.elements.items()}
        order = list(self.elements)
        width = max(len(n) for n in names.values())
        head = " " * width + " | " + " ".join(names[f].ljust(width) for f in order)
        rows = [head, "-" * len(head)]
        for f in order:
            cells = " ".join(names[self.product(f, g)].ljust(width) for g in order)
            rows.append(names[f].ljust(width) + " | " + cells)
        return "\n".join(rows)


class AlgebreMixin:
    """Quotients, classes de Myhill–Nerode, monoïde syntaxique, morphismes."""

    # ------------------------------------------------------------------
    # Quotients
    # ------------------------------------------------------------------
    def quotient_by_word(self, word: Iterable[str]):
        """Quotient à gauche ``u⁻¹L = { w | uw ∈ L }`` par un mot ``u``.

        On lit ``u`` depuis l'état initial puis on prend les états atteints
        comme nouveaux états initiaux (un DFA reste un DFA).

        Parameters
        ----------
        word : iterable of str
            Le mot ``u`` (suite de symboles).

        Complexity
        ----------
        O(|u| · (|Q| + |E|)).
        """
        self._require_symbolic()
        reached = self.trace(tuple(word))[-1]
        edges = list(self._edges())
        states = set(self.states)
        if len(reached) == 1:
            (initial,) = reached
        else:
            initial = fresh_state(states, "init")
            states.add(initial)
            edges += [(initial, EPSILON, q) for q in sorted_states(reached)]
        return self._build(
            states=states,
            input_symbols=self.input_symbols,
            edges=edges,
            initial_state=initial,
            final_states=self._finals(),
        )

    def right_quotient_by_word(self, word: Iterable[str]):
        """Quotient à droite ``L·u⁻¹ = { w | wu ∈ L }`` (construction duale).

        ``L u⁻¹ = mirror( mirror(u)⁻¹ · mirror(L) )`` : on renverse l'automate,
        on fait le quotient à gauche par le miroir de ``u``, puis on renverse
        de nouveau.  Le résultat est un NFA.
        """
        mirror = tuple(reversed(tuple(word)))
        return self.reverse().quotient_by_word(mirror).reverse()

    # ------------------------------------------------------------------
    # Myhill–Nerode et automate résiduel
    # ------------------------------------------------------------------
    def myhill_nerode_classes(self) -> Dict[str, str]:
        """Classes de Myhill–Nerode du langage, avec leur langage résiduel.

        Deux mots ``u, v`` sont équivalents si ``u⁻¹L = v⁻¹L``.  Les classes
        correspondent aux états du DFA minimal complet.

        Returns
        -------
        dict
            ``plus court mot de la classe -> expression rationnelle de u⁻¹L``
            (le mot vide est la clé ``''``).  Le nombre de classes est la taille
            du DFA minimal complet.

        Complexity
        ----------
        O(|Q|² · |Σ|) pour la minimisation, plus les conversions en regex.
        """
        minimal = self.minimize()
        reps = self._shortest_representatives(minimal)
        result = {}
        for q, word in sorted(reps.items(), key=lambda kv: (len(kv[1]), kv[1])):
            sub = minimal._build(
                states=minimal.states,
                input_symbols=minimal.input_symbols,
                edges=list(minimal._edges()),
                initial_state=q,
                final_states=minimal.final_states,
            )
            result[word] = sub.to_regex()
        return result

    @staticmethod
    def _shortest_representatives(dfa) -> Dict[Any, str]:
        reps = {dfa.initial_state: ""}
        queue = deque([dfa.initial_state])
        while queue:
            q = queue.popleft()
            for a in sorted(dfa.input_symbols):
                t = dfa.transitions[q][a]
                if t not in reps:
                    reps[t] = reps[q] + a
                    queue.append(t)
        return reps

    def residual_automaton(self):
        """Automate résiduel : DFA minimal dont les états sont les quotients ``u⁻¹L``.

        Chaque état est nommé par le plus court mot ``u`` qui y mène (``ε`` pour
        l'état initial).

        Returns
        -------
        ExtendedDFA
            Complet et minimal.
        """
        minimal = self.minimize()
        reps = self._shortest_representatives(minimal)
        name = {q: (w if w else "ε") for q, w in reps.items()}
        return minimal._build(
            states=set(name.values()),
            input_symbols=minimal.input_symbols,
            edges=[(name[s], a, name[d]) for s, a, d in minimal._edges()],
            initial_state=name[minimal.initial_state],
            final_states={name[q] for q in minimal.final_states},
        )

    # ------------------------------------------------------------------
    # Monoïdes
    # ------------------------------------------------------------------
    def transition_monoid(self) -> TransitionMonoid:
        """Monoïde de transition du DFA complet équivalent (sans minimisation)."""
        return TransitionMonoid(self._complete_dfa())

    def syntactic_monoid(self) -> TransitionMonoid:
        """Monoïde syntaxique du langage = monoïde de transition du DFA minimal.

        Complexity
        ----------
        O(|M| · |Q| · |Σ|) où |M| est la taille du monoïde (peut être exponentielle).
        """
        return TransitionMonoid(self.minimize())

    # ------------------------------------------------------------------
    # Morphismes
    # ------------------------------------------------------------------
    def merge_states(self, partition: Iterable[Iterable[Any]]):
        """Morphisme de fusion : identifie les états d'une même classe.

        Les classes (``frozenset``) deviennent les états du quotient ; une
        classe est finale si elle contient un état final.  Pour un DFA, la
        partition doit être compatible avec les transitions.

        Raises
        ------
        ValueError
            Si ``partition`` n'est pas une partition des états, ou si le
            quotient d'un DFA n'est pas déterministe.
        """
        self._require_symbolic()
        blocks = [frozenset(b) for b in partition]
        flat = [q for b in blocks for q in b]
        if len(flat) != len(set(flat)) or set(flat) != set(self.states):
            raise ValueError("ce n'est pas une partition de l'ensemble des états")
        block_of = {q: b for b in blocks for q in b}
        return self._build(
            states=set(blocks),
            input_symbols=self.input_symbols,
            edges={(block_of[s], a, block_of[d]) for s, a, d in self._edges()},
            initial_state=block_of[self.initial_state],
            final_states={block_of[q] for q in self._finals()},
        )

    def project(self, mapping: Mapping[str, str]):
        """Morphisme lettre à lettre : remplace chaque lettre par son image.

        Parameters
        ----------
        mapping : dict
            ``lettre -> lettre`` (ou ``''`` pour effacer la lettre : elle
            devient une transition ε).  Les lettres absentes restent inchangées.

        Returns
        -------
        ExtendedNFA
            Automate du langage image ``h(L)``.
        """
        from automata_extensions.fa.nfa import ExtendedNFA

        self._require_symbolic()
        for img in mapping.values():
            if len(img) > 1:
                raise ValueError("image d'une lettre : au plus une lettre")

        def image(a: str) -> str:
            return a if a == EPSILON else mapping.get(a, a)

        return ExtendedNFA._build(
            states=self.states,
            input_symbols={image(a) for a in self.input_symbols} - {EPSILON},
            edges=[(s, image(a), d) for s, a, d in self._edges()],
            initial_state=self.initial_state,
            final_states=self._finals(),
        )

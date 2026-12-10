"""Visualisation : export DOT, SVG, PNG, PDF (Graphviz) et TikZ (natif)."""

from __future__ import annotations

from collections import deque
from typing import Any, Dict, List, Optional, Tuple

from automata_extensions.utils import EPSILON, sorted_states, state_key, state_name

_LATEX_SPECIAL = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\^{}",
}


def _latex(text: str) -> str:
    return "".join(_LATEX_SPECIAL.get(c, c) for c in text)


def _dot_quote(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


class VisualisationMixin:
    """Exports : ``to_dot()`` est la base, les autres formats s'appuient dessus."""

    def _grouped_edges(self) -> Dict[Tuple[Any, Any], List[str]]:
        groups: Dict[Tuple[Any, Any], List[str]] = {}
        for s, a, d in self._edges():
            groups.setdefault((s, d), []).append(a)
        return groups

    def _edge_label(self, symbols: List[str]) -> str:
        return ",".join(sorted("ε" if a == EPSILON else a for a in symbols))

    # ------------------------------------------------------------------
    # Graphviz
    # ------------------------------------------------------------------
    def to_dot(self) -> str:
        """Description de l'automate au format DOT (Graphviz).

        Les états finaux sont dessinés en double cercle, l'état initial est
        désigné par une flèche entrante.

        Returns
        -------
        str
            Source DOT, utilisable avec la commande ``dot``.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        names = {q: state_name(q) for q in self.states}
        lines = ["digraph automaton {", "  rankdir=LR;", '  __start [shape=point, label=""];']
        finals = self._finals()
        for q in sorted_states(self.states):
            shape = "doublecircle" if q in finals else "circle"
            lines.append(f"  {_dot_quote(names[q])} [shape={shape}];")
        lines.append(f"  __start -> {_dot_quote(names[self.initial_state])};")
        groups = self._grouped_edges()
        for s, d in sorted(groups, key=lambda e: (state_key(e[0]), state_key(e[1]))):
            label = self._edge_label(groups[(s, d)])
            lines.append(
                f"  {_dot_quote(names[s])} -> {_dot_quote(names[d])} [label={_dot_quote(label)}];"
            )
        lines.append("}")
        return "\n".join(lines)

    def dot(self) -> str:
        """Alias de :meth:`to_dot`."""
        return self.to_dot()

    def _render(self, fmt: str, path: Optional[str]):
        import pygraphviz as pgv

        graph = pgv.AGraph(string=self.to_dot())
        if path is None:
            return graph.draw(format=fmt, prog="dot")
        graph.draw(path, format=fmt, prog="dot")
        return path

    def to_svg(self, path: Optional[str] = None):
        """Dessin SVG.  Sans ``path``, renvoie le texte SVG ; sinon écrit le fichier.

        Requires
        --------
        Graphviz (commande ``dot``) et ``pygraphviz``.
        """
        out = self._render("svg", path)
        return out.decode("utf-8") if isinstance(out, bytes) else out

    def to_png(self, path: str) -> str:
        """Écrit un fichier PNG et renvoie son chemin."""
        return self._render("png", path)

    def to_pdf(self, path: str) -> str:
        """Écrit un fichier PDF et renvoie son chemin."""
        return self._render("pdf", path)

    # ------------------------------------------------------------------
    # TikZ (sans Graphviz)
    # ------------------------------------------------------------------
    def to_tikz(self, standalone: bool = False, x_step: float = 3.0, y_step: float = 2.2) -> str:
        """Code TikZ (bibliothèque ``automata``) de l'automate, sans Graphviz.

        Les états sont placés en colonnes selon leur distance (en arêtes) à
        l'état initial ; les états inaccessibles forment la dernière colonne.
        Les arêtes entre deux mêmes états sont regroupées, les boucles sont
        dessinées au-dessus, et les couples d'arêtes opposées sont courbés.

        Parameters
        ----------
        standalone : bool, default False
            Produire un document LaTeX complet compilable (``pdflatex``).
        x_step, y_step : float
            Espacement des colonnes et des lignes (en cm).

        Returns
        -------
        str
            Un environnement ``tikzpicture`` (ou un document complet).

        Complexity
        ----------
        O(|Q| + |E|).
        """
        level = {self.initial_state: 0}
        queue = deque([self.initial_state])
        adj = self._adjacency()
        while queue:
            q = queue.popleft()
            for _, t in adj[q]:
                if t not in level:
                    level[t] = level[q] + 1
                    queue.append(t)
        extra = max(level.values()) + 1
        for q in self.states:
            level.setdefault(q, extra)
        columns: Dict[int, List[Any]] = {}
        for q in sorted_states(self.states):
            columns.setdefault(level[q], []).append(q)
        ident = {q: f"q{i}" for i, q in enumerate(sorted_states(self.states))}
        finals = self._finals()
        out = ["\\begin{tikzpicture}[->,>=stealth,shorten >=1pt,auto,semithick,initial text=]"]
        for col, members in sorted(columns.items()):
            for row, q in enumerate(members):
                opts = ["state"]
                if q == self.initial_state:
                    opts.append("initial")
                if q in finals:
                    opts.append("accepting")
                x, y = col * x_step, -row * y_step
                out.append(
                    f"  \\node[{','.join(opts)}] ({ident[q]}) at ({x:g},{y:g}) "
                    f"{{{_latex(state_name(q))}}};"
                )
        groups = self._grouped_edges()
        out.append("  \\path")
        for s, d in sorted(groups, key=lambda e: (state_key(e[0]), state_key(e[1]))):
            label = _latex(self._edge_label(groups[(s, d)])).replace("ε", r"$\varepsilon$")
            if s == d:
                style = "[loop above]"
            elif (d, s) in groups:
                style = "[bend left]"
            else:
                style = ""
            out.append(f"    ({ident[s]}) edge{style} node {{{label}}} ({ident[d]})")
        out.append("  ;")
        out.append("\\end{tikzpicture}")
        body = "\n".join(out)
        if not standalone:
            return body
        return (
            "\\documentclass[tikz,border=5pt]{standalone}\n"
            "\\usepackage[utf8]{inputenc}\n"
            "\\usetikzlibrary{automata,positioning,arrows.meta}\n"
            "\\begin{document}\n" + body + "\n\\end{document}\n"
        )

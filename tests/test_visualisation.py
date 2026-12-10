import shutil

import pytest

from automates import eps_slide13, td3_a

dot_installe = shutil.which("dot") is not None


def test_to_dot():
    dot = td3_a().to_dot()
    assert dot.startswith("digraph automaton {") and dot.rstrip().endswith("}")
    assert '"2" [shape=doublecircle];' in dot
    assert '"1" [shape=circle];' in dot
    assert '__start -> "1";' in dot
    assert '"1" -> "2" [label="a"];' in dot
    assert '"2" -> "3" [label="b"];' in dot


def test_dot_regroupe_les_etiquettes_et_ecrit_epsilon():
    assert 'label="a,b"' in td3_a().to_dot()  # boucle sur 3
    assert "ε" in eps_slide13().to_dot()


def test_dot_est_un_alias():
    assert td3_a().dot() == td3_a().to_dot()


def test_dot_echappe_les_guillemets():
    from automata_extensions.fa import ExtendedDFA

    d = ExtendedDFA(
        states={'q"1'},
        input_symbols={"a"},
        transitions={'q"1': {"a": 'q"1'}},
        initial_state='q"1',
        final_states={'q"1'},
    )
    assert 'q\\"1' in d.to_dot()


@pytest.mark.skipif(not dot_installe, reason="Graphviz non installé")
def test_to_svg_texte():
    svg = td3_a().to_svg()
    assert "<svg" in svg and "</svg>" in svg


@pytest.mark.skipif(not dot_installe, reason="Graphviz non installé")
def test_exports_fichiers(tmp_path):
    for nom, methode in [("a.png", "to_png"), ("a.pdf", "to_pdf"), ("a.svg", "to_svg")]:
        chemin = tmp_path / nom
        getattr(td3_a(), methode)(str(chemin))
        assert chemin.exists() and chemin.stat().st_size > 100
    assert (tmp_path / "a.png").read_bytes()[:4] == b"\x89PNG"
    assert (tmp_path / "a.pdf").read_bytes()[:4] == b"%PDF"


def test_to_tikz_noeuds_et_aretes():
    tikz = td3_a().to_tikz()
    assert tikz.startswith("\\begin{tikzpicture}") and tikz.rstrip().endswith("\\end{tikzpicture}")
    assert tikz.count("\\node") == 3
    assert "initial" in tikz and "accepting" in tikz
    assert "loop above" in tikz
    assert "edge node {a}" in tikz


def test_to_tikz_courbe_les_aretes_opposees():
    from automata_extensions.fa import ExtendedDFA

    deux_cycle = ExtendedDFA(
        states={"p", "q"},
        input_symbols={"a"},
        transitions={"p": {"a": "q"}, "q": {"a": "p"}},
        initial_state="p",
        final_states={"q"},
    )
    assert deux_cycle.to_tikz().count("bend left") == 2
    assert "bend left" not in td3_a().to_tikz()


def test_to_tikz_epsilon():
    assert "\\varepsilon" in eps_slide13().to_tikz()


def test_to_tikz_document_complet():
    doc = td3_a().to_tikz(standalone=True)
    assert "\\documentclass" in doc and "\\usetikzlibrary{automata" in doc
    assert doc.rstrip().endswith("\\end{document}")


def test_to_tikz_etats_inaccessibles_dans_la_derniere_colonne():
    from automates import graphe

    tikz = graphe().to_tikz()
    assert tikz.count("\\node") == 7


@pytest.mark.skipif(shutil.which("pdflatex") is None, reason="LaTeX non installé")
def test_tikz_compile(tmp_path):
    import subprocess

    (tmp_path / "a.tex").write_text(td3_a().to_tikz(standalone=True), encoding="utf-8")
    res = subprocess.run(
        ["pdflatex", "-interaction=nonstopmode", "a.tex"],
        cwd=tmp_path,
        capture_output=True,
        timeout=120,
    )
    assert res.returncode == 0

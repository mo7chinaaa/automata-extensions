"""Crée l'historique Git du projet sous forme de commits thématiques.

À lancer UNE fois, à la racine du dépôt, après avoir configuré votre identité Git :

    git config --global user.name  "Prénom NOM"
    git config --global user.email "votre-adresse@exemple.fr"
    python scripts/make_commits.py

Chaque étape ajoute un groupe de fichiers et crée un commit avec un message clair.
Les commits portent la date à laquelle vous lancez le script : pour la suite du
projet (PDF, vidéo, corrections), faites vos propres commits au fur et à mesure.
"""

import subprocess
import sys

ETAPES = [
    (
        "Initialisation du projet : configuration, licence MIT et utilitaires",
        [
            "pyproject.toml",
            "requirements.txt",
            "LICENSE",
            ".gitignore",
            ".flake8",
            "automata_extensions/__init__.py",
            "automata_extensions/utils.py",
        ],
    ),
    (
        "Ajout de l'arbre syntaxique des expressions rationnelles (dérivées de Brzozowski, "
        "Thompson) et du lemme d'Arden",
        ["automata_extensions/regex"],
    ),
    (
        "Algorithmes d'analyse : parcours BFS/DFS, accessibilité, SCC, cycles, "
        "émondage, complétion, traces",
        [
            "automata_extensions/fa/mixins/analyse.py",
            "automata_extensions/fa/mixins/structure.py",
            "automata_extensions/fa/mixins/mots.py",
        ],
    ),
    (
        "Relations entre automates (produit, équivalence, isomorphisme) et minimisation "
        "(table des paires, Moore, Brzozowski)",
        [
            "automata_extensions/fa/mixins/relations.py",
            "automata_extensions/fa/mixins/minimisation.py",
        ],
    ),
    (
        "Conversions vers les expressions rationnelles, grammaires régulières, algèbre "
        "(Myhill-Nerode, monoïde syntaxique) et visualisation (DOT, SVG, TikZ)",
        [
            "automata_extensions/fa/mixins/conversions.py",
            "automata_extensions/grammar",
            "automata_extensions/fa/mixins/grammaire.py",
            "automata_extensions/fa/mixins/algebre.py",
            "automata_extensions/fa/mixins/visualisation.py",
        ],
    ),
    (
        "Classes ExtendedFA, ExtendedDFA, ExtendedNFA, ExtendedGNFA et générateur d'exercices",
        [
            "automata_extensions/fa/__init__.py",
            "automata_extensions/fa/base.py",
            "automata_extensions/fa/dfa.py",
            "automata_extensions/fa/nfa.py",
            "automata_extensions/fa/gnfa.py",
            "automata_extensions/fa/mixins/__init__.py",
            "automata_extensions/exercices.py",
        ],
    ),
    (
        "Tests unitaires et tests aléatoires (pytest)",
        ["tests"],
    ),
    (
        "README, notebook de démonstration et dossier de documentation",
        ["README.md", "notebooks", "docs", "scripts"],
    ),
]


def git(*args, check=True):
    return subprocess.run(["git", *args], check=check, capture_output=True, text=True)


def main():
    if git("rev-parse", "--is-inside-work-tree", check=False).returncode != 0:
        git("init", "-b", "main")
    ident = git("config", "user.name", check=False).stdout.strip()
    if not ident:
        sys.exit('Configurez d\'abord votre identité : git config --global user.name "Prénom NOM"')
    for message, chemins in ETAPES:
        git("add", *chemins)
        if git("diff", "--cached", "--quiet", check=False).returncode == 0:
            print("rien à valider :", message[:50])
            continue
        git("commit", "-m", message)
        print("commit :", message)
    print("\nTerminé. Vérifiez avec : git log --oneline")


if __name__ == "__main__":
    main()

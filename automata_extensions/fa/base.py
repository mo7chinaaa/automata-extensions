"""Classe de base ``ExtendedFA`` : tous les algorithmes communs aux automates finis."""

from automata.fa.fa import FA

from .mixins.algebre import AlgebreMixin
from .mixins.analyse import AnalyseMixin
from .mixins.conversions import ConversionMixin
from .mixins.grammaire import GrammaireMixin
from .mixins.minimisation import MinimisationMixin
from .mixins.mots import MotsMixin
from .mixins.relations import RelationsMixin
from .mixins.structure import StructureMixin
from .mixins.visualisation import VisualisationMixin


class ExtendedFA(
    AnalyseMixin,
    StructureMixin,
    MotsMixin,
    RelationsMixin,
    MinimisationMixin,
    ConversionMixin,
    GrammaireMixin,
    AlgebreMixin,
    VisualisationMixin,
    FA,
):
    """Automate fini enrichi.

    Les algorithmes sont écrits une seule fois ici, au niveau ``FA``, et sont
    donc disponibles pour :class:`ExtendedDFA`, :class:`ExtendedNFA` et
    :class:`ExtendedGNFA`.  Seuls les points d'accroche propres à chaque type
    (``_build``, ``to_dfa``...) sont spécialisés dans les sous-classes.

    Conventions
    -----------
    * aucune méthode ne modifie ``self`` ; une transformation renvoie un
      nouvel automate (``dfa.trim().minimize().to_regex()``) ;
    * prédicats ``is_*``, conversions ``to_*``, calculs de noms explicites.
    """

    def concatenation(self, other):
        """Alias de ``concatenate`` (concaténation des langages)."""
        return self.concatenate(other)

    def star(self):
        """Alias de ``kleene_star`` (étoile de Kleene)."""
        return self.kleene_star()

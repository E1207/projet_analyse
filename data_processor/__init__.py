"""Package data_processor — Couche de traitement des données.

Expose les classes de nettoyage, d'agrégation et de calcul statistique.
"""

from data_processor.cleaner import DataCleaner
from data_processor.aggregator import DataAggregator
from data_processor.statistics import StatisticsCalculator

__all__ = ["DataCleaner", "DataAggregator", "StatisticsCalculator"]

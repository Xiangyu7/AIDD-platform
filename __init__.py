"""
AIDD Platform - AI-Driven Drug Discovery
A modular prototype system for drug discovery with molecular generation and evaluation.
"""

__version__ = "1.0.0"

from .ligand_preprocessor import LigandPreprocessor, load_and_prepare_sdf, prepare_smiles
from .protein_pocket_preparer import ProteinPocketPreparer, prepare_protein_and_pocket
from .admet_predictor import ADMETPredictorWrapper, predict as admet_predict
from .affinity_predictor import AffinityPredictor, predict as affinity_predict
from .smiles_generator import SMILESGeneratorWrapper, generate as generate_smiles
from .main_pipeline import AIDDPipeline, load_config
from .rl_optimizer import RLOptimizer, create_optimizer
from .rescoring import Rescorer, dock_and_rescore
from .3d_generator import Pocket2MolGenerator, generate_3d_molecules

__all__ = [
    'LigandPreprocessor',
    'load_and_prepare_sdf',
    'prepare_smiles',
    'ProteinPocketPreparer',
    'prepare_protein_and_pocket',
    'ADMETPredictorWrapper',
    'admet_predict',
    'AffinityPredictor',
    'affinity_predict',
    'SMILESGeneratorWrapper',
    'generate_smiles',
    'AIDDPipeline',
    'load_config',
    'RLOptimizer',
    'create_optimizer',
    'Rescorer',
    'dock_and_rescore',
    'Pocket2MolGenerator',
    'generate_3d_molecules',
]

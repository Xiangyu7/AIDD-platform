"""
AIDD Main Pipeline
功能: 串联所有模块，执行"预处理->生成->评估->迭代优化"的完整流程
"""

import os
import sys
import json
import yaml
import time
import argparse
from typing import List, Dict, Tuple, Optional
from pathlib import Path

import numpy as np
import pandas as pd

try:
    from rdkit import Chem
    from rdkit.Chem import AllChem, Descriptors, SDWriter
    from rdkit import RDLogger
    RDLogger.DisableLog('rdApp.*')
except ImportError:
    raise ImportError("RDKit is required")

try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False

try:
    from ligand_preprocessor import LigandPreprocessor, load_and_prepare_sdf, prepare_smiles
    from protein_pocket_preparer import ProteinPocketPreparer, prepare_protein_and_pocket, get_pocket_center
    from admet_predictor import ADMETPredictorWrapper, predict as admet_predict
    from affinity_predictor import AffinityPredictor
    from smiles_generator import SMILESGeneratorWrapper, generate as generate_smiles
    from diffusion_generator import DiffusionMoleculeGenerator, create_diffusion_generator
    from iterative_optimizer import MolecularEvaluator, IterativeOptimizer, EvaluationCriteria
except ImportError as e:
    print(f"Warning: Could not import all modules: {e}")
    print("Please ensure all module files are in the same directory or in PYTHONPATH")


class AIDDPipeline:
    """AIDD主流程类"""
    
    def __init__(self, config: Dict):
        """初始化流程"""
        self.config = config
        self.output_dir = config['paths']['output_dir']
        os.makedirs(self.output_dir, exist_ok=True)
        
        self.ligand_preprocessor = LigandPreprocessor()
        self.protein_preparer = ProteinPocketPreparer()
        self.admet_predictor = ADMETPredictorWrapper()
        self.affinity_predictor = AffinityPredictor()
        self.smiles_generator = SMILESGeneratorWrapper()
        
        self.diffusion_generator = None
        try:
            self.diffusion_generator = create_diffusion_generator()
        except:
            pass
    
    def load_reference_ligand(self) -> List[str]:
        """加载参考配体"""
        ligand_path = self.config['paths']['ligand_sdf']
        
        if not os.path.exists(ligand_path):
            print(f"Warning: Ligand file not found: {ligand_path}")
            return ['Cc1ccccc1']
        
        try:
            mols = self.ligand_preprocessor.load_sdf(ligand_path)
            smiles_list = [Chem.MolToSmiles(m) for m in mols]
            print(f"Loaded {len(smiles_list)} reference molecules")
            return smiles_list
        except Exception as e:
            print(f"Error loading ligand: {e}")
            return ['Cc1ccccc1']
    
    def prepare_protein(self) -> Tuple[str, Dict]:
        """准备蛋白和口袋"""
        protein_path = self.config['paths']['protein_pdb']
        
        if not os.path.exists(protein_path):
            raise FileNotFoundError(f"Protein file not found: {protein_path}")
        
        pdb_file, pocket_info = prepare_protein_and_pocket(
            protein_path,
            output_pdb=os.path.join(self.output_dir, "4_prepared.pdb"),
            output_json=os.path.join(self.output_dir, "pocket_4.json")
        )
        
        print(f"Protein saved to: {pdb_file}")
        print(f"Pocket info saved to: {pocket_info}")
        
        return pdb_file, pocket_info
    
    def generate_candidates(self, num_samples: int = None) -> List[str]:
        """生成候选分子SMILES列表"""
        if num_samples is None:
            num_samples = self.config['generation']['num_samples']
        
        print(f"\n{'='*60}")
        print(f"Generating {num_samples} candidate molecules...")
        
        all_smiles = []
        
        if self.diffusion_generator:
            print("Using diffusion-based generator...")
            try:
                diff_smiles = self.diffusion_generator.generate(
                    num_samples=num_samples,
                    target_mw=(300, 500),
                    target_logp=(1, 3)
                )
                all_smiles.extend([s for s in diff_smiles if s])
            except Exception as e:
                print(f"Diffusion generator error: {e}")
        
        if len(all_smiles) < num_samples:
            remaining = num_samples - len(all_smiles)
            print(f"Using rule-based generator for {remaining} molecules...")
            try:
                rule_smiles = self.smiles_generator.generate_diverse(remaining)
                all_smiles.extend(rule_smiles)
            except Exception as e:
                print(f"Rule-based generator error: {e}")
        
        valid_smiles = []
        for smi in all_smiles:
            try:
                mol = Chem.MolFromSmiles(smi)
                if mol:
                    valid_smiles.append(Chem.MolToSmiles(mol))
            except:
                pass
        
        print(f"Generated {len(valid_smiles)} valid SMILES strings")
        
        return valid_smiles[:num_samples]
    
    def evaluate_admet(self, smiles_list: List[str]) -> pd.DataFrame:
        """评估ADMET性质"""
        print(f"\n{'='*60}")
        print("Evaluating ADMET properties...")
        
        mols = []
        for smi in smiles_list:
            try:
                mol = prepare_smiles(smi, generate_conformers=False, minimize=False)
                if mol:
                    mols.append(mol)
            except:
                pass
        
        if not mols:
            return pd.DataFrame({'SMILES': smiles_list})
        
        results = self.admet_predictor.predict(mols)
        
        df = pd.DataFrame()
        df['SMILES'] = [Chem.MolToSmiles(m) for m in mols]
        
        for key, values in results.items():
            df[key] = values
        
        for i, mol in enumerate(mols):
            try:
                df.loc[i, 'MW'] = Descriptors.MolWt(mol)
                df.loc[i, 'LogP'] = Descriptors.MolLogP(mol)
                df.loc[i, 'TPSA'] = Descriptors.TPSA(mol)
            except:
                pass
        
        print(f"ADMET evaluation completed for {len(df)} molecules")
        
        return df
    
    def evaluate_affinity(self, smiles_list: List[str],
                         protein_file: str,
                         pocket_info: Dict) -> np.ndarray:
        """评估结合亲和力"""
        print(f"\n{'='*60}")
        print("Evaluating binding affinity...")
        
        pocket_center = get_pocket_center(pocket_info)
        
        affinity_scores = []
        
        for i, smi in enumerate(smiles_list):
            if (i + 1) % 20 == 0:
                print(f"  Processed {i+1}/{len(smiles_list)} molecules...")
            
            try:
                mol = Chem.MolFromSmiles(smi)
                if mol:
                    mol = prepare_smiles(smi, generate_conformers=True, minimize=True)
                    if mol:
                        score = self.affinity_predictor.predict(protein_file, mol, pocket_center)
                        affinity_scores.append(score)
                    else:
                        affinity_scores.append(-5.0)
                else:
                    affinity_scores.append(-5.0)
            except Exception as e:
                affinity_scores.append(-5.0)
        
        print(f"Affinity evaluation completed")
        
        return np.array(affinity_scores)
    
    def filter_and_rank(self, admet_df: pd.DataFrame,
                        affinity_scores: np.ndarray) -> pd.DataFrame:
        """筛选和排名"""
        print(f"\n{'='*60}")
        print("Filtering and ranking candidates...")
        
        if len(admet_df) == 0:
            return pd.DataFrame()
        
        df = admet_df.copy()
        
        n_rows = len(df)
        n_scores = len(affinity_scores)
        
        if n_scores < n_rows:
            affinity_scores = np.pad(affinity_scores, (0, n_rows - n_scores), 
                                     constant_values=-5.0)
        elif n_scores > n_rows:
            affinity_scores = affinity_scores[:n_rows]
        
        df = df.iloc[:n_rows].reset_index(drop=True)
        df['affinity'] = affinity_scores[:n_rows]
        
        weights = self.config['evaluation']['weights']
        
        df['composite_score'] = (
            df['affinity'] * weights.get('affinity', 0.7) +
            df['toxicity'] * weights.get('toxicity', -0.3) +
            df['solubility'] * weights.get('solubility', 0.1) +
            df['absorption'] * weights.get('absorption', 0.1)
        )
        
        df = df.sort_values('composite_score', ascending=False)
        
        print(f"Ranked {len(df)} candidates by composite score")
        
        return df
    
    def save_results(self, df: pd.DataFrame, smiles_list: List[str]):
        """保存结果"""
        output_dir = self.config['paths']['output_dir']
        
        if len(df) == 0:
            print("No results to save")
            return
        
        top_n = self.config['evaluation'].get('top_n', 10)
        top_df = df.head(top_n)
        
        csv_path = os.path.join(output_dir, 'candidates_ranked.csv')
        top_df.to_csv(csv_path, index=False)
        print(f"\nSaved ranked candidates to: {csv_path}")
        
        top_mols = []
        for smiles in top_df['SMILES']:
            try:
                mol = prepare_smiles(smiles, generate_conformers=True, minimize=True)
                if mol:
                    top_mols.append(mol)
            except:
                pass
        
        if top_mols:
            sdf_path = os.path.join(output_dir, 'top_candidates.sdf')
            writer = SDWriter(sdf_path)
            for mol in top_mols:
                writer.write(mol)
            writer.close()
            print(f"Saved top candidates to: {sdf_path}")
        
        if MATPLOTLIB_AVAILABLE:
            try:
                self._create_visualization(df, output_dir)
            except Exception as e:
                print(f"Visualization error: {e}")
        
        summary = {
            'num_candidates': len(df),
            'top_score': float(df['composite_score'].max()) if 'composite_score' in df else 0,
            'avg_score': float(df['composite_score'].mean()) if 'composite_score' in df else 0,
            'config': self.config
        }
        
        summary_path = os.path.join(output_dir, 'summary.json')
        with open(summary_path, 'w') as f:
            json.dump(summary, f, indent=2)
        print(f"Saved summary to: {summary_path}")
    
    def _create_visualization(self, df: pd.DataFrame, output_dir: str):
        """创建可视化"""
        try:
            fig, axes = plt.subplots(2, 2, figsize=(12, 10))
            
            if 'affinity' in df.columns:
                axes[0, 0].hist(df['affinity'], bins=20, alpha=0.7, color='blue')
                axes[0, 0].set_xlabel('Affinity Score')
                axes[0, 0].set_ylabel('Count')
                axes[0, 0].set_title('Affinity Distribution')
            
            if 'toxicity' in df.columns:
                axes[0, 1].hist(df['toxicity'], bins=20, alpha=0.7, color='red')
                axes[0, 1].set_xlabel('Toxicity Score')
                axes[0, 1].set_ylabel('Count')
                axes[0, 1].set_title('Toxicity Distribution')
            
            if 'affinity' in df.columns and 'composite_score' in df.columns:
                axes[1, 0].scatter(df['affinity'], df['composite_score'], alpha=0.5)
                axes[1, 0].set_xlabel('Affinity')
                axes[1, 0].set_ylabel('Composite Score')
                axes[1, 0].set_title('Affinity vs Composite Score')
            
            if 'composite_score' in df.columns:
                axes[1, 1].barh(range(min(10, len(df))),
                              df.head(10)['composite_score'].values)
                axes[1, 1].set_xlabel('Composite Score')
                axes[1, 1].set_ylabel('Candidate Rank')
                axes[1, 1].set_title('Top 10 Candidates')
            
            plt.tight_layout()
            
            fig_path = os.path.join(output_dir, 'analysis_plots.png')
            plt.savefig(fig_path, dpi=150)
            plt.close()
            
            print(f"Saved visualization to: {fig_path}")
            
        except Exception as e:
            print(f"Error creating visualization: {e}")
    
    def run(self) -> pd.DataFrame:
        """运行完整流程（含迭代优化）"""
        print("\n" + "="*60)
        print("AIDD Pipeline - Starting (with Iterative Optimization)")
        print("="*60)
        
        start_time = time.time()
        
        reference_ligands = self.load_reference_ligand()
        reference_smiles = reference_ligands[0] if reference_ligands else None
        
        protein_file, pocket_info = self.prepare_protein()
        
        candidates = self.generate_candidates()
        
        if not candidates:
            print("Error: No valid candidate molecules generated!")
            return pd.DataFrame()
        
        print("\n" + "="*60)
        print("Starting Iterative Optimization")
        print("="*60)
        
        criteria = EvaluationCriteria(
            mw_range=(300, 600),
            logp_range=(0, 5),
            tpsa_range=(40, 140),
            hbd_range=(0, 5),
            hba_range=(0, 10),
            num_rotatable_bonds=10,
            toxicity_threshold=0.5,
            solubility_score=0.3,
            affinity_threshold=-7.0,
            min_pass_score=0.5
        )
        
        evaluator = MolecularEvaluator(criteria)
        
        affinity_scores = self.evaluate_affinity(candidates, protein_file, pocket_info)
        
        initial_results = evaluator.evaluate_batch(candidates, reference_smiles, affinity_scores.tolist())
        
        print(f"\nInitial evaluation: {sum(1 for r in initial_results if r.passed)}/{len(initial_results)} passed")
        
        optimizer = IterativeOptimizer(
            evaluator=evaluator,
            max_iterations=3,
            population_size=30,
            mutation_rate=0.4,
            crossover_rate=0.3
        )
        
        optimized_results, opt_summary = optimizer.optimize(
            initial_smiles=candidates[:30],
            reference_smiles=reference_smiles,
            target_affinity=-8.0,
            verbose=True
        )
        
        print(f"\nOptimization Summary:")
        print(f"  Total iterations: {opt_summary['total_iterations']}")
        print(f"  Total generated: {opt_summary['total_generated']}")
        print(f"  Total passed: {opt_summary['total_passed']}")
        print(f"  Best pass rate: {opt_summary['best_pass_rate']:.2%}")
        
        optimized_smiles = [r.smiles for r in optimized_results]
        
        all_smiles = list(set(candidates + optimized_smiles))
        
        all_admet = self.evaluate_admet(all_smiles)
        all_affinity = self.evaluate_affinity(all_smiles, protein_file, pocket_info)
        
        ranked_df = self.filter_and_rank(all_admet, all_affinity)
        
        final_results = evaluator.evaluate_batch(
            ranked_df['SMILES'].tolist()[:20] if 'SMILES' in ranked_df.columns else [],
            reference_smiles,
            ranked_df['affinity'].tolist()[:20] if 'affinity' in ranked_df.columns else None
        )
        
        passed_count = sum(1 for r in final_results if r.passed)
        print(f"\n{'='*60}")
        print(f"Final Results: {passed_count}/{len(final_results)} molecules passed criteria")
        print("="*60)
        
        self.save_results(ranked_df, all_smiles)
        
        summary_path = os.path.join(self.output_dir, 'optimization_summary.json')
        with open(summary_path, 'w') as f:
            json.dump({
                'optimization': opt_summary,
                'final_passed': passed_count,
                'final_total': len(final_results)
            }, f, indent=2)
        
        elapsed_time = time.time() - start_time
        print(f"\n{'='*60}")
        print(f"Pipeline completed in {elapsed_time:.2f} seconds")
        print("="*60)
        
        if len(ranked_df) > 0:
            print("\nTop 5 candidates:")
            cols = ['SMILES', 'affinity', 'composite_score']
            available_cols = [c for c in cols if c in ranked_df.columns]
            print(ranked_df.head()[available_cols])
        
        return ranked_df


def load_config(config_path: str) -> Dict:
    """加载配置文件"""
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    return config


def create_default_config() -> Dict:
    """创建默认配置"""
    return {
        'paths': {
            'ligand_sdf': r"C:\Users\Administrator\Desktop\AIDD\Drug\Colchicine.sdf",
            'protein_pdb': r"C:\Users\Administrator\Desktop\AIDD\PDB\4.pdb",
            'output_dir': r"C:\Users\Administrator\Desktop\AIDD\output"
        },
        'generation': {
            'num_samples': 50
        },
        'evaluation': {
            'weights': {
                'affinity': 0.7,
                'toxicity': -0.3,
                'solubility': 0.1,
                'absorption': 0.1
            },
            'top_n': 10
        }
    }


def main():
    parser = argparse.ArgumentParser(description='AIDD Pipeline')
    parser.add_argument('--config', type=str, default='config.yaml',
                       help='Path to config file')
    parser.add_argument('--num_samples', type=int, default=None,
                       help='Number of samples to generate')
    args = parser.parse_args()
    
    if os.path.exists(args.config):
        config = load_config(args.config)
    else:
        print(f"Config file not found: {args.config}")
        print("Creating default config...")
        config = create_default_config()
        with open(args.config, 'w') as f:
            yaml.dump(config, f)
    
    if args.num_samples is not None:
        config['generation']['num_samples'] = args.num_samples
    
    print("\n" + "="*60)
    print("AIDD Pipeline Configuration")
    print("="*60)
    print(f"Output directory: {config['paths']['output_dir']}")
    print(f"Number of samples: {config['generation']['num_samples']}")
    print("="*60)
    
    pipeline = AIDDPipeline(config)
    results = pipeline.run()
    
    print("\nPipeline finished successfully!")


if __name__ == '__main__':
    main()

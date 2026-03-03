"""
Molecular Optimizer with Iterative Evaluation
功能: 分子优化器，包含迭代评估和重设计机制
"""

import os
import json
import numpy as np
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import random

try:
    from rdkit import Chem
    from rdkit.Chem import AllChem, Descriptors, Crippen, Lipinski, QED
    from rdkit import RDLogger
    RDLogger.DisableLog('rdApp.*')
except ImportError:
    raise ImportError("RDKit is required")


@dataclass
class EvaluationCriteria:
    mw_range: Tuple[float, float] = (300, 600)
    logp_range: Tuple[float, float] = (0, 5)
    tpsa_range: Tuple[float, float] = (40, 140)
    hbd_range: Tuple[int, int] = (0, 5)
    hba_range: Tuple[int, int] = (0, 10)
    num_rotatable_bonds: int = 10
    num_aromatic_rings: int = 0
    toxicity_threshold: float = 0.5
    solubility_score: float = 0.3
    clearance_score: float = 0.3
    affinity_threshold: float = -8.0
    similarity_threshold: float = 0.3
    
    min_pass_score: float = 0.5


@dataclass
class EvaluationResult:
    smiles: str
    passed: bool
    pass_rate: float
    scores: Dict[str, float]
    violations: List[str]
    mw: float
    logp: float
    tpsa: float
    hbd: int
    hba: int
    num_rotatable: int
    qed: float
    affinity: float
    similarity: float
    
    def to_dict(self) -> Dict:
        return {
            'smiles': self.smiles,
            'passed': self.passed,
            'pass_rate': self.pass_rate,
            'scores': self.scores,
            'violations': self.violations,
            'mw': self.mw,
            'logp': self.logp,
            'tpsa': self.tpsa,
            'hbd': self.hbd,
            'hba': self.hba,
            'num_rotatable': self.num_rotatable,
            'qed': self.qed,
            'affinity': self.affinity,
            'similarity': self.similarity
        }


class MolecularEvaluator:
    def __init__(self, criteria: Optional[EvaluationCriteria] = None):
        self.criteria = criteria or EvaluationCriteria()
        
    def evaluate(self, smiles: str, reference_smiles: Optional[str] = None,
                 affinity: Optional[float] = None) -> EvaluationResult:
        try:
            mol = Chem.MolFromSmiles(smiles)
            if mol is None:
                return self._failed_result(smiles, ["Invalid SMILES"])
            
            mw = Descriptors.MolWt(mol)
            logp = Crippen.MolLogP(mol)
            tpsa = Descriptors.TPSA(mol)
            hbd = Lipinski.NumHDonors(mol)
            hba = Lipinski.NumHAcceptors(mol)
            num_rotatable = Lipinski.NumRotatableBonds(mol)
            
            try:
                qed = QED.qed(mol)
            except:
                qed = 0.5
            
            aromatic_rings = 0
            for ring in mol.GetRingInfo().AtomRings():
                if all(mol.GetAtomWithIdx(i).GetIsAromatic() for i in ring):
                    aromatic_rings += 1
            
            violations = []
            scores = {}
            
            if not (self.criteria.mw_range[0] <= mw <= self.criteria.mw_range[1]):
                violations.append(f"MW {mw:.1f} outside range {self.criteria.mw_range}")
                scores['mw'] = 0.0
            else:
                mw_score = 1.0 - abs(mw - 450) / 300
                scores['mw'] = max(0, mw_score)
            
            if not (self.criteria.logp_range[0] <= logp <= self.criteria.logp_range[1]):
                violations.append(f"LogP {logp:.2f} outside range {self.criteria.logp_range}")
                scores['logp'] = 0.0
            else:
                logp_score = 1.0 - abs(logp - 2.5) / 2.5
                scores['logp'] = max(0, logp_score)
            
            if not (self.criteria.tpsa_range[0] <= tpsa <= self.criteria.tpsa_range[1]):
                violations.append(f"TPSA {tpsa:.1f} outside range {self.criteria.tpsa_range}")
                scores['tpsa'] = 0.0
            else:
                tpsa_score = 1.0 - abs(tpsa - 90) / 50
                scores['tpsa'] = max(0, tpsa_score)
            
            if not (self.criteria.hbd_range[0] <= hbd <= self.criteria.hbd_range[1]):
                violations.append(f"HBD {hbd} outside range {self.criteria.hbd_range}")
                scores['hbd'] = 0.0
            else:
                scores['hbd'] = 1.0
            
            if not (self.criteria.hba_range[0] <= hba <= self.criteria.hba_range[1]):
                violations.append(f"HBA {hba} outside range {self.criteria.hba_range}")
                scores['hba'] = 0.0
            else:
                scores['hba'] = 1.0
            
            if num_rotatable > self.criteria.num_rotatable_bonds:
                violations.append(f"Too many rotatable bonds: {num_rotatable}")
                scores['flexibility'] = max(0, 1 - (num_rotatable - 5) / 10)
            else:
                scores['flexibility'] = 1.0
            
            scores['druglikeness'] = qed
            
            if qed < self.criteria.min_pass_score:
                violations.append(f"Low drug-likeness: QED={qed:.3f}")
            
            if affinity is not None:
                if affinity < self.criteria.affinity_threshold:
                    scores['affinity'] = min(1.0, abs(affinity) / 10.0)
                else:
                    scores['affinity'] = 0.0
                    violations.append(f"Weak binding: affinity={affinity:.2f}")
            else:
                scores['affinity'] = 0.5
            
            similarity = 0.0
            if reference_smiles:
                try:
                    ref_mol = Chem.MolFromSmiles(reference_smiles)
                    gen_mol = mol
                    fp1 = AllChem.GetMorganFingerprintAsBitVect(ref_mol, 2, nBits=2048)
                    fp2 = AllChem.GetMorganFingerprintAsBitVect(gen_mol, 2, nBits=2048)
                    similarity = fp1.TanimotoSimilarity(fp2)
                    scores['similarity'] = similarity
                    
                    if similarity < self.criteria.similarity_threshold:
                        violations.append(f"Low similarity to reference: {similarity:.3f}")
                except:
                    scores['similarity'] = 0.0
            else:
                scores['similarity'] = 0.5
            
            pass_count = sum(1 for v in violations if not v)
            pass_rate = len(scores) / (len(scores) + len(violations))
            
            weights = {
                'mw': 0.15,
                'logp': 0.15,
                'tpsa': 0.10,
                'hbd': 0.05,
                'hba': 0.05,
                'flexibility': 0.10,
                'druglikeness': 0.20,
                'affinity': 0.10,
                'similarity': 0.10
            }
            
            composite_score = sum(scores.get(k, 0) * weights.get(k, 0) for k in weights)
            passed = composite_score >= self.criteria.min_pass_score and len(violations) == 0
            
            return EvaluationResult(
                smiles=smiles,
                passed=passed,
                pass_rate=pass_rate,
                scores=scores,
                violations=violations,
                mw=mw,
                logp=logp,
                tpsa=tpsa,
                hbd=hbd,
                hba=hba,
                num_rotatable=num_rotatable,
                qed=qed,
                affinity=affinity if affinity else -5.0,
                similarity=similarity
            )
            
        except Exception as e:
            return self._failed_result(smiles, [f"Evaluation error: {str(e)}"])
    
    def _failed_result(self, smiles: str, violations: List[str]) -> EvaluationResult:
        return EvaluationResult(
            smiles=smiles,
            passed=False,
            pass_rate=0.0,
            scores={},
            violations=violations,
            mw=0.0,
            logp=0.0,
            tpsa=0.0,
            hbd=0,
            hba=0,
            num_rotatable=0,
            qed=0.0,
            affinity=-5.0,
            similarity=0.0
        )
    
    def evaluate_batch(self, smiles_list: List[str], 
                       reference_smiles: Optional[str] = None,
                       affinities: Optional[List[float]] = None) -> List[EvaluationResult]:
        results = []
        for i, smiles in enumerate(smiles_list):
            affinity = affinities[i] if affinities and i < len(affinities) else None
            result = self.evaluate(smiles, reference_smiles, affinity)
            results.append(result)
        return results


class IterativeOptimizer:
    def __init__(self, 
                 evaluator: Optional[MolecularEvaluator] = None,
                 max_iterations: int = 5,
                 population_size: int = 50,
                 mutation_rate: float = 0.3,
                 crossover_rate: float = 0.2):
        self.evaluator = evaluator or MolecularEvaluator()
        self.max_iterations = max_iterations
        self.population_size = population_size
        self.mutation_rate = mutation_rate
        self.crossover_rate = crossover_rate
        
        self.mutation_operators = [
            self._mutate_add_group,
            self._mutate_remove_group,
            self._mutate_replace_halogen,
            self._mutate_change_ring,
            self._mutate_modify_chain,
        ]
    
    def optimize(self, 
                 initial_smiles: List[str],
                 reference_smiles: Optional[str] = None,
                 target_affinity: Optional[float] = None,
                 verbose: bool = True) -> Tuple[List[EvaluationResult], Dict]:
        
        population = initial_smiles.copy()
        best_results = []
        generation_stats = []
        
        for iteration in range(self.max_iterations):
            if verbose:
                print(f"\n{'='*60}")
                print(f"Iteration {iteration + 1}/{self.max_iterations}")
                print(f"{'='*60}")
            
            results = self.evaluator.evaluate_batch(
                population, 
                reference_smiles,
                [target_affinity] * len(population) if target_affinity else None
            )
            
            passed_results = [r for r in results if r.passed]
            
            if verbose:
                passed_count = len(passed_results)
                print(f"Population: {len(population)}, Passed: {passed_count}")
                
                if passed_results:
                    best = max(passed_results, key=lambda x: x.pass_rate)
                    print(f"Best pass rate: {best.pass_rate:.2%}")
                    print(f"Best violations: {best.violations[:3] if best.violations else 'None'}")
            
            generation_stats.append({
                'iteration': iteration + 1,
                'population_size': len(population),
                'passed_count': len(passed_results),
                'best_pass_rate': max([r.pass_rate for r in results]) if results else 0,
                'avg_qed': np.mean([r.qed for r in results]) if results else 0
            })
            
            if passed_results:
                best_results.extend(passed_results)
                
                if len(passed_results) >= self.population_size * 0.5:
                    if verbose:
                        print(f"Convergence: {len(passed_results)} molecules passed!")
                    break
            
            selected = self._select(results, population)
            
            offspring = []
            while len(offspring) < self.population_size:
                if random.random() < self.crossover_rate and len(selected) >= 2:
                    child = self._crossover(random.choice(selected), random.choice(selected))
                    offspring.append(child)
                
                parent = random.choice(selected)
                if random.random() < self.mutation_rate:
                    if isinstance(parent, str):
                        mutated = self._mutate(parent)
                    elif hasattr(parent, 'smiles'):
                        mutated = self._mutate(parent.smiles)
                    else:
                        mutated = str(parent)
                    offspring.append(mutated)
                else:
                    if isinstance(parent, str):
                        offspring.append(parent)
                    elif hasattr(parent, 'smiles'):
                        offspring.append(parent.smiles)
                    else:
                        offspring.append(str(parent))
            
            population = offspring[:self.population_size]
        
        final_results = self.evaluator.evaluate_batch(
            population,
            reference_smiles,
            [target_affinity] * len(population) if target_affinity else None
        )
        
        all_results = best_results + final_results
        unique_smiles = {}
        for r in all_results:
            if r.smiles not in unique_smiles or r.pass_rate > unique_smiles[r.smiles].pass_rate:
                unique_smiles[r.smiles] = r
        
        final_molecules = list(unique_smiles.values())
        final_molecules.sort(key=lambda x: x.pass_rate, reverse=True)
        
        summary = {
            'total_iterations': self.max_iterations,
            'total_generated': sum(len(population) for _ in range(self.max_iterations)),
            'total_passed': len([r for r in final_molecules if r.passed]),
            'best_pass_rate': max([r.pass_rate for r in final_molecules]) if final_molecules else 0,
            'generation_stats': generation_stats,
            'final_population_size': len(population)
        }
        
        return final_molecules[:self.population_size], summary
    
    def _select(self, results: List[EvaluationResult], 
                population: List[str]) -> List[str]:
        if not results or len(results) == 0:
            return random.sample(population, min(len(population), self.population_size // 2))
        
        fitness = [r.pass_rate + 0.1 for r in results]
        total_fitness = sum(fitness)
        probs = [f / total_fitness for f in fitness]
        
        selected = []
        for _ in range(self.population_size // 2):
            idx = np.random.choice(len(population), p=probs)
            selected.append(population[idx])
        
        return selected
    
    def _crossover(self, smiles1: str, smiles2: str) -> str:
        try:
            if not isinstance(smiles1, str):
                smiles1 = str(smiles1)
            if not isinstance(smiles2, str):
                smiles2 = str(smiles2)
            
            mol1 = Chem.MolFromSmiles(smiles1)
            mol2 = Chem.MolFromSmiles(smiles2)
            
            if mol1 is None or mol2 is None:
                return random.choice([smiles1, smiles2])
            
            n1, n2 = mol1.GetNumAtoms(), mol2.GetNumAtoms()
            
            if n1 > 2 and n2 > 2:
                return smiles1[:n1//2] + smiles2[n2//2:]
            
            return random.choice([smiles1, smiles2])
            
        except:
            return random.choice([smiles1, smiles2])
    
    def _mutate(self, smiles: str) -> str:
        if not isinstance(smiles, str):
            smiles = str(smiles)
        operator = random.choice(self.mutation_operators)
        return operator(smiles)
    
    def _mutate_add_group(self, smiles: str) -> str:
        if not isinstance(smiles, str):
            smiles = str(smiles)
        groups = ['C', 'CC', 'F', 'Cl', 'O', 'N', 'C(=O)O', 'C(=O)N']
        group = random.choice(groups)
        return smiles + group
    
    def _mutate_remove_group(self, smiles: str) -> str:
        if not isinstance(smiles, str):
            smiles = str(smiles)
        if len(smiles) > 3:
            return smiles[:-1]
        return smiles
    
    def _mutate_halogen(self, smiles: str) -> str:
        if not isinstance(smiles, str):
            smiles = str(smiles)
        halogens = {'F': 'Cl', 'Cl': 'F', 'Br': 'I', 'I': 'Br'}
        for old, new in halogens.items():
            if old in smiles:
                return smiles.replace(old, new, 1)
        return smiles
    
    def _mutate_replace_halogen(self, smiles: str) -> str:
        return self._mutate_halogen(smiles)
    
    def _mutate_change_ring(self, smiles: str) -> str:
        if not isinstance(smiles, str):
            smiles = str(smiles)
        rings = ['c1ccccc1', 'C1CCCCC1', 'c1ccncc1']
        for ring in rings:
            if ring in smiles:
                new_ring = random.choice([r for r in rings if r != ring])
                return smiles.replace(ring, new_ring, 1)
        return smiles + random.choice(rings)
    
    def _mutate_modify_chain(self, smiles: str) -> str:
        if not isinstance(smiles, str):
            smiles = str(smiles)
        if 'C' in smiles:
            idx = smiles.index('C')
            return smiles[:idx] + 'CC' + smiles[idx+1:]
        return smiles


def run_iterative_optimization(
    initial_smiles: List[str],
    reference_smiles: Optional[str] = None,
    criteria: Optional[EvaluationCriteria] = None,
    max_iterations: int = 5,
    verbose: bool = True
) -> Tuple[List[EvaluationResult], Dict]:
    
    evaluator = MolecularEvaluator(criteria)
    optimizer = IterativeOptimizer(
        evaluator=evaluator,
        max_iterations=max_iterations
    )
    
    return optimizer.optimize(
        initial_smiles=initial_smiles,
        reference_smiles=reference_smiles,
        verbose=verbose
    )


if __name__ == '__main__':
    criteria = EvaluationCriteria()
    evaluator = MolecularEvaluator(criteria)
    
    test_smiles = [
        'Cc1ccccc1',
        'Cc1ccc(O)cc1',
        'CC(C)Cc1ccc(O)cc1',
        'Cc1ccc(S(=O)(=O)O)cc1',
        'Cc1ccc(N)cc1',
    ]
    
    results = evaluator.evaluate_batch(test_smiles)
    
    for r in results:
        print(f"\nSMILES: {r.smiles}")
        print(f"Passed: {r.passed}, Pass Rate: {r.pass_rate:.2%}")
        print(f"MW: {r.mw:.1f}, LogP: {r.logp:.2f}, TPSA: {r.tpsa:.1f}")
        print(f"QED: {r.qed:.3f}")
        if r.violations:
            print(f"Violations: {r.violations}")

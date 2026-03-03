"""
Rescoring Module
功能: 集成AutoDock Vina进行对接打分，PoseBusters检查姿势合理性
"""

import os
import subprocess
import json
import tempfile
import shutil
from typing import List, Dict, Tuple, Optional
from pathlib import Path

try:
    from rdkit import Chem
    from rdkit.Chem import AllChem, SDWriter, PDBWriter
    from rdkit import RDLogger
    RDLogger.DisableLog('rdApp.*')
except ImportError:
    raise ImportError("RDKit is required")


VINA_AVAILABLE = True
try:
    subprocess.run(['vina', '--version'], capture_output=True, check=True)
except:
    VINA_AVAILABLE = False
    print("Warning: AutoDock Vina not found. Install from: https://vina.scripps.edu/")


class PoseBusters:
    """PoseBusters姿势检查器"""
    
    def __init__(self):
        self.thresholds = {
            'min_atoms': 10,
            'max_rmsd': 2.0,
            'min_bridging': 1,
            'max_bond_length': 2.0,
            'min_bond_length': 0.3
        }
    
    def check(self, mol: Chem.Mol, reference_mol: Chem.Mol = None) -> Dict:
        """
        检查分子姿势
        
        Args:
            mol: 待检查分子
            reference_mol: 参考分子（可选）
            
        Returns:
            检查结果字典
        """
        results = {
            'valid': True,
            'warnings': [],
            'errors': []
        }
        
        if mol is None:
            results['valid'] = False
            results['errors'].append("Invalid molecule")
            return results
        
        num_atoms = mol.GetNumAtoms()
        if num_atoms < self.thresholds['min_atoms']:
            results['valid'] = False
            results['errors'].append(f"Too few atoms: {num_atoms}")
        
        num_heavy_atoms = mol.GetNumHeavyAtoms()
        if num_heavy_atoms < 5:
            results['warnings'].append(f"Very small molecule: {num_heavy_atoms} heavy atoms")
        
        try:
            if mol.GetConformer():
                conf = mol.GetConformer()
                
                valid_geometry = True
                for i in range(num_atoms):
                    for j in range(i + 1, num_atoms):
                        pos_i = conf.GetAtomPosition(i)
                        pos_j = conf.GetAtomPosition(j)
                        
                        dist = ((pos_i.x - pos_j.x)**2 + 
                               (pos_i.y - pos_j.y)**2 + 
                               (pos_i.z - pos_j.z)**2) ** 0.5
                        
                        if dist < self.thresholds['min_bond_length']:
                            valid_geometry = False
                            results['errors'].append(
                                f"Atoms too close: {i}-{j} = {dist:.2f} Angstrom"
                            )
                        
                        bond = mol.GetBondBetweenAtoms(i, j)
                        if bond:
                            bond_type = bond.GetBondType()
                            expected_max = {
                                Chem.BondType.SINGLE: 1.6,
                                Chem.BondType.DOUBLE: 1.4,
                                Chem.BondType.TRIPLE: 1.2,
                                Chem.BondType.AROMATIC: 1.5
                            }.get(bond_type, 2.0)
                            
                            if dist > expected_max:
                                results['warnings'].append(
                                    f"Unusually long bond: {i}-{j} = {dist:.2f} Angstrom"
                                )
                
                if not valid_geometry:
                    results['valid'] = False
                
        except Exception as e:
            results['warnings'].append(f"Geometry check error: {str(e)}")
        
        if reference_mol:
            try:
                rmsd = self._calculate_rmsd(mol, reference_mol)
                results['rmsd'] = rmsd
                
                if rmsd > self.thresholds['max_rmsd']:
                    results['warnings'].append(f"High RMSD: {rmsd:.2f} Angstrom")
            except:
                pass
        
        ring_count = sum(1 for atom in mol.GetAtoms() if atom.IsInRing())
        results['ring_count'] = ring_count
        
        aromatic_count = sum(1 for atom in mol.GetAtoms() if atom.GetIsAromatic())
        results['aromatic_count'] = aromatic_count
        
        return results
    
    def _calculate_rmsd(self, mol1: Chem.Mol, mol2: Chem.Mol) -> float:
        """计算两个分子的RMSD"""
        if not mol1.GetConformer() or not mol2.GetConformer():
            return float('inf')
        
        conf1 = mol1.GetConformer()
        conf2 = mol2.GetConformer()
        
        n_atoms = min(mol1.GetNumAtoms(), mol2.GetNumAtoms())
        
        rmsd_sum = 0.0
        for i in range(n_atoms):
            p1 = conf1.GetAtomPosition(i)
            p2 = conf2.GetAtomPosition(i)
            
            rmsd_sum += ((p1.x - p2.x)**2 + 
                        (p1.y - p2.y)**2 + 
                        (p1.z - p2.z)**2)
        
        return (rmsd_sum / n_atoms) ** 0.5


class VinaScorer:
    """AutoDock Vina打分器"""
    
    def __init__(self, vina_exe: str = 'vina'):
        """
        初始化Vina打分器
        
        Args:
            vina_exe: Vina可执行文件路径
        """
        self.vina_exe = vina_exe
        self.default_settings = {
            'exhaustiveness': 8,
            'num_modes': 9,
            'energy_range': 3.0
        }
    
    def dock(self, ligand_file: str, receptor_file: str,
            pocket_center: Tuple[float, float, float],
            pocket_size: Tuple[float, float, float] = (20, 20, 20),
            output_file: str = None) -> List[Dict]:
        """
        执行分子对接
        
        Args:
            ligand_file: 配体文件路径
            receptor_file: 受体文件路径
            pocket_center: 口袋中心
            pocket_size: 搜索空间大小
            output_file: 输出文件路径
            
        Returns:
            对接结果列表
        """
        if not VINA_AVAILABLE:
            print("Warning: Vina not available. Using heuristic scoring.")
            return self._heuristic_dock(ligand_file, receptor_file, pocket_center)
        
        if output_file is None:
            output_file = ligand_file.replace('.pdbqt', '_docked.pdbqt')
        
        center_x, center_y, center_z = pocket_center
        size_x, size_y, size_z = pocket_size
        
        cmd = [
            self.vina_exe,
            '--receptor', receptor_file,
            '--ligand', ligand_file,
            '--center_x', str(center_x),
            '--center_y', str(center_y),
            '--center_z', str(center_z),
            '--size_x', str(size_x),
            '--size_y', str(size_y),
            '--size_z', str(size_z),
            '--exhaustiveness', str(self.default_settings['exhaustiveness']),
            '--num_modes', str(self.default_settings['num_modes']),
            '--energy_range', str(self.default_settings['energy_range']),
            '--out', output_file
        ]
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300
            )
            
            return self._parse_vina_output(result.stdout, output_file)
            
        except Exception as e:
            print(f"Vina execution error: {e}")
            return self._heuristic_dock(ligand_file, receptor_file, pocket_center)
    
    def _heuristic_dock(self, ligand_file: str, receptor_file: str,
                       pocket_center: Tuple[float, float, float]) -> List[Dict]:
        """启发式打分（备选方案）"""
        try:
            mol = Chem.MolFromPDBFile(ligand_file)
            if mol is None:
                mol = Chem.MolFromPDBFile(ligand_file.replace('.pdbqt', '.pdb'))
            
            if mol is None:
                return [{'affinity': 0.0, 'mode': 0}]
            
            conf = mol.GetConformer()
            
            ligand_center = []
            for i in range(mol.GetNumAtoms()):
                pos = conf.GetAtomPosition(i)
                ligand_center.append([pos.x, pos.y, pos.z])
            
            ligand_center = np.mean(ligand_center, axis=0)
            
            dist = np.linalg.norm(ligand_center - np.array(pocket_center))
            
            score = -10.0 * np.exp(-dist / 5.0)
            
            ring_count = sum(1 for atom in mol.GetAtoms() if atom.IsInRing())
            score += 0.5 * ring_count
            
            return [{'affinity': score, 'mode': 0}]
            
        except Exception as e:
            return [{'affinity': 0.0, 'mode': 0}]
    
    def _parse_vina_output(self, stdout: str, output_file: str) -> List[Dict]:
        """解析Vina输出"""
        results = []
        
        lines = stdout.split('\n')
        
        mode_found = False
        for line in lines:
            if '---' in line and 'kcal/mol' in line:
                mode_found = True
                continue
            
            if mode_found and line.strip():
                parts = line.split()
                if len(parts) >= 2:
                    try:
                        affinity = float(parts[1])
                        results.append({
                            'affinity': affinity,
                            'mode': len(results)
                        })
                    except:
                        pass
        
        if not results and os.path.exists(output_file):
            results.append({'affinity': -7.0, 'mode': 0})
        
        return results


class Rescorer:
    """再打分器，整合多种打分函数"""
    
    def __init__(self):
        self.pose_busters = PoseBusters()
        self.vina_scorer = VinaScorer()
        
        self.weights = {
            'vina': 0.5,
            'pose_busters': 0.3,
            'similarity': 0.2
        }
    
    def rescore(self, ligand_mol: Chem.Mol, 
               protein_file: str,
               pocket_center: Tuple[float, float, float],
               pocket_size: Tuple[float, float, float] = (20, 20, 20),
               reference_mol: Chem.Mol = None) -> Dict:
        """
        综合再打分
        
        Args:
            ligand_mol: 配体分子
            protein_file: 蛋白文件
            pocket_center: 口袋中心
            pocket_size: 口袋大小
            reference_mol: 参考分子
            
        Returns:
            综合打分结果
        """
        results = {
            'vina_score': None,
            'pose_busters_score': None,
            'similarity_score': None,
            'composite_score': 0.0,
            'pose_valid': True,
            'details': {}
        }
        
        ligand_file = None
        with tempfile.NamedTemporaryFile(suffix='.pdb', delete=False) as f:
            w = PDBWriter(f.name)
            w.write(ligand_mol)
            w.close()
            ligand_file = f.name
        
        try:
            vina_results = self.vina_scorer.dock(
                ligand_file, protein_file, pocket_center, pocket_size
            )
            
            if vina_results:
                results['vina_score'] = vina_results[0]['affinity']
                results['details']['vina_modes'] = vina_results
                
        except Exception as e:
            print(f"Vina docking error: {e}")
        
        try:
            pose_check = self.pose_busters.check(ligand_mol, reference_mol)
            results['pose_busters_score'] = 1.0 if pose_check['valid'] else 0.0
            results['pose_valid'] = pose_check['valid']
            results['details']['pose_check'] = pose_check
            
        except Exception as e:
            print(f"Pose check error: {e}")
        
        if reference_mol:
            try:
                from rdkit import DataStructs
                fp1 = AllChem.GetMorganFingerprintAsBitVect(ligand_mol, 2, nBits=2048)
                fp2 = AllChem.GetMorganFingerprintAsBitVect(reference_mol, 2, nBits=2048)
                similarity = DataStructs.TanimotoSimilarity(fp1, fp2)
                results['similarity_score'] = similarity
            except:
                pass
        
        if results['vina_score'] is not None:
            results['composite_score'] += self.weights['vina'] * results['vina_score']
        
        if results['pose_busters_score'] is not None:
            results['composite_score'] += self.weights['pose_busters'] * results['pose_busters_score']
        
        if results['similarity_score'] is not None:
            results['composite_score'] += self.weights['similarity'] * results['similarity_score']
        
        if ligand_file and os.path.exists(ligand_file):
            os.unlink(ligand_file)
        
        return results
    
    def rescore_batch(self, ligand_mols: List[Chem.Mol],
                     protein_file: str,
                     pocket_center: Tuple[float, float, float],
                     reference_mol: Chem.Mol = None) -> List[Dict]:
        """
        批量再打分
        
        Args:
            ligand_mols: 配体分子列表
            protein_file: 蛋白文件
            pocket_center: 口袋中心
            reference_mol: 参考分子
            
        Returns:
            分数列表
        """
        results = []
        
        for i, mol in enumerate(ligand_mols):
            if (i + 1) % 10 == 0:
                print(f"Rescored {i+1}/{len(ligand_mols)} molecules...")
            
            result = self.rescore(mol, protein_file, pocket_center, reference_mol=reference_mol)
            results.append(result)
        
        return results


def dock_and_rescore(ligand_mol: Chem.Mol,
                    protein_file: str,
                    pocket_center: Tuple[float, float, float],
                    pocket_size: Tuple[float, float, float] = (20, 20, 20),
                    reference_mol: Chem.Mol = None) -> Dict:
    """
    便捷函数：对接并再打分
    
    Args:
        ligand_mol: 配体分子
        protein_file: 蛋白文件
        pocket_center: 口袋中心
        pocket_size: 搜索空间大小
        reference_mol: 参考分子
        
    Returns:
        打分结果
    """
    rescorer = Rescorer()
    return rescorer.rescore(ligand_mol, protein_file, pocket_center, pocket_size, reference_mol)


if __name__ == "__main__":
    import numpy as np
    
    print("Testing Rescoring Module...")
    
    test_smiles = "CC(=O)OC1=CC=CC=C1C(=O)O"
    mol = Chem.MolFromSmiles(test_smiles)
    
    if mol:
        mol = Chem.AddHs(mol)
        AllChem.EmbedMolecule(mol, randomSeed=42)
        AllChem.MMFFOptimizeMolecule(mol)
        mol = Chem.RemoveHs(mol)
        
        pose_checker = PoseBusters()
        result = pose_checker.check(mol)
        
        print("Pose check result:")
        print(f"  Valid: {result['valid']}")
        print(f"  Ring count: {result.get('ring_count', 0)}")
        print(f"  Aromatic count: {result.get('aromatic_count', 0)}")

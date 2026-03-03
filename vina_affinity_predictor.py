"""
AutoDock Vina 真实对接服务
实现分子对接和结合亲和力预测
支持: AutoDock Vina, RDKit打分, 基于结构的亲和力预测
"""

import os
import subprocess
import tempfile
import numpy as np
from typing import List, Dict, Optional, Tuple
from rdkit import Chem
from rdkit.Chem import AllChem, Descriptors, Lipinski

class VinaAffinityPredictor:
    """
    真实的分子对接预测器
    
    优先级:
    1. AutoDock Vina (如果可用)
    2. RDKit基于结构的打分
    3. 基于配体效率的预测
    """
    
    def __init__(self, vina_path: str = None, receptor_pdbqt: Optional[str] = None):
        self.vina_path = vina_path or self._find_vina()
        self.receptor_pdbqt = receptor_pdbqt
        self.available = False
        self.obabel_available = False
        
        if self.vina_path:
            try:
                result = subprocess.run(
                    [self.vina_path, "--version"],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if result.returncode == 0:
                    self.available = True
                    print(f"Vina available: {result.stdout.strip()}")
            except Exception as e:
                print(f"Vina check error: {e}")
        
        try:
            result = subprocess.run(
                ["obabel", "-V"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                self.obabel_available = True
                print("OpenBabel available for format conversion")
        except:
            print("OpenBabel not available, using RDKit for conversion")
    
    def _find_vina(self) -> Optional[str]:
        """查找Vina可执行文件"""
        possible_paths = [
            "vina",
            r"C:\Program Files\AutoDock Vina\vina.exe",
            r"C:\Users\Administrator\autodock-vina\vina.exe",
            r"C:\autodock-vina\vina.exe",
            "/usr/bin/vina",
            "/usr/local/bin/vina",
        ]
        
        for path in possible_paths:
            try:
                result = subprocess.run(
                    [path, "--version"],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if result.returncode == 0:
                    return path
            except:
                continue
        
        return None
    
    def set_receptor(self, receptor_pdbqt: str):
        """设置受体文件"""
        if os.path.exists(receptor_pdbqt):
            self.receptor_pdbqt = receptor_pdbqt
        else:
            raise FileNotFoundError(f"Receptor file not found: {receptor_pdbqt}")
    
    def smiles_to_3d(self, smiles: str) -> Optional[Chem.Mol]:
        """将SMILES转换为3D结构"""
        try:
            mol = Chem.MolFromSmiles(smiles)
            if mol is None:
                return None
            
            mol = Chem.AddHs(mol)
            
            result = AllChem.EmbedMolecule(mol, randomSeed=42, maxAttempts=100)
            if result == -1:
                result = AllChem.EmbedMolecule(mol, randomSeed=42, useRandomCoords=True)
            
            if result == -1:
                return None
            
            AllChem.MMFFOptimizeMolecule(mol, maxIters=200)
            
            return mol
        except Exception as e:
            print(f"Error converting SMILES to 3D: {e}")
            return None
    
    def mol_to_pdbqt(self, mol: Chem.Mol, output_path: str) -> bool:
        """将RDKit分子转换为PDBQT格式"""
        try:
            pdb_path = output_path.replace('.pdbqt', '.pdb')
            Chem.MolToPDBFile(mol, pdb_path)
            
            if self.obabel_available:
                result = subprocess.run(
                    ["obabel", pdb_path, "-opdbqt", "-O", output_path],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                if result.returncode == 0 and os.path.exists(output_path):
                    return True
            
            with open(pdb_path, 'r') as f:
                pdb_content = f.read()
            
            pdbqt_content = self._convert_pdb_to_pdbqt(pdb_content)
            
            with open(output_path, 'w') as f:
                f.write(pdbqt_content)
            
            return True
            
        except Exception as e:
            print(f"Error converting to PDBQT: {e}")
            return False
    
    def _convert_pdb_to_pdbqt(self, pdb_content: str) -> str:
        """手动将PDB转换为PDBQT"""
        lines = pdb_content.split('\n')
        pdbqt_lines = []
        
        pdbqt_lines.append("ROOT")
        
        atom_idx = 0
        for line in lines:
            if line.startswith('ATOM') or line.startswith('HETATM'):
                atom_idx += 1
                
                atom_name = line[12:16].strip()
                res_name = line[17:20].strip()
                chain = line[21] if len(line) > 21 else 'A'
                res_num = line[22:26].strip()
                x = line[30:38].strip()
                y = line[38:46].strip()
                z = line[46:54].strip()
                
                element = line[76:78].strip() if len(line) > 76 else atom_name[0]
                
                charge = 0.0
                
                new_line = f"ATOM      {atom_idx:3d}  {atom_name:<3s} {res_name:>3s} {chain}{res_num:>4s}    {x:>8s}{y:>8s}{z:>8s}  0.00  0.00    {element:>2s}  +{charge:.2f}"
                pdbqt_lines.append(new_line)
        
        pdbqt_lines.append("ENDROOT")
        pdbqt_lines.append("TORSDOF 0")
        pdbqt_lines.append("END")
        
        return '\n'.join(pdbqt_lines)
    
    def run_vina_docking(
        self,
        ligand_pdbqt: str,
        receptor_pdbqt: str,
        pocket_center: Tuple[float, float, float],
        pocket_size: Tuple[float, float, float] = (20, 20, 20),
        exhaustiveness: int = 8,
        num_modes: int = 9
    ) -> Dict:
        """运行Vina对接"""
        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                output_pdbqt = os.path.join(temp_dir, "docked.pdbqt")
                log_file = os.path.join(temp_dir, "vina.log")
                
                cmd = [
                    self.vina_path,
                    "--receptor", receptor_pdbqt,
                    "--ligand", ligand_pdbqt,
                    "--center_x", str(pocket_center[0]),
                    "--center_y", str(pocket_center[1]),
                    "--center_z", str(pocket_center[2]),
                    "--size_x", str(pocket_size[0]),
                    "--size_y", str(pocket_size[1]),
                    "--size_z", str(pocket_size[2]),
                    "--out", output_pdbqt,
                    "--log", log_file,
                    "--exhaustiveness", str(exhaustiveness),
                    "--num_modes", str(num_modes),
                    "--cpu", "1"
                ]
                
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=300
                )
                
                if result.returncode == 0:
                    output = result.stdout
                    
                    affinities = []
                    for line in output.split('\n'):
                        if 'mode' in line.lower() and 'affinity' in line.lower():
                            continue
                        parts = line.split()
                        if len(parts) >= 2:
                            try:
                                affinity = float(parts[1])
                                if affinity < 0:
                                    affinities.append(affinity)
                            except:
                                pass
                    
                    if affinities:
                        return {
                            "status": "success",
                            "best_affinity": min(affinities),
                            "all_affinities": affinities,
                            "output": output
                        }
                
                return {
                    "status": "error",
                    "message": result.stderr[:500] if result.stderr else "Unknown error"
                }
                
        except subprocess.TimeoutExpired:
            return {"status": "error", "message": "Vina timeout"}
        except Exception as e:
            return {"status": "error", "message": str(e)}
    
    def rdkit_affinity_score(self, mol: Chem.Mol, protein_pdb: str = None) -> float:
        """
        使用RDKit计算基于配体效率的结合亲和力估计
        
        基于以下因素:
        - 分子量 (MW)
        - LogP
        - 氢键供体/受体
        - 可旋转键
        - 芳香环数量
        - TPSA
        """
        try:
            mw = Descriptors.MolWt(mol)
            logp = Descriptors.MolLogP(mol)
            hbd = Lipinski.NumHDonors(mol)
            hba = Lipinski.NumHAcceptors(mol)
            rotatable = Lipinski.NumRotatableBonds(mol)
            aromatic_rings = Lipinski.NumAromaticRings(mol)
            tpsa = Descriptors.TPSA(mol)
            
            base_score = -7.0
            
            if 200 <= mw <= 500:
                base_score -= 0.5
            elif mw < 200:
                base_score += 0.3
            elif mw > 500:
                base_score += 0.5 * (mw - 500) / 100
            
            if 1 <= logp <= 4:
                base_score -= 0.3
            elif logp < 0:
                base_score += 0.2
            elif logp > 5:
                base_score += 0.3
            
            if 1 <= hbd <= 5:
                base_score -= 0.2 * hbd
            
            if 2 <= hba <= 8:
                base_score -= 0.15 * hba
            
            if rotatable <= 5:
                base_score -= 0.1
            elif rotatable > 10:
                base_score += 0.2 * (rotatable - 10)
            
            if 1 <= aromatic_rings <= 3:
                base_score -= 0.2 * aromatic_rings
            
            if tpsa <= 140:
                base_score -= 0.1
            else:
                base_score += 0.1 * (tpsa - 140) / 50
            
            qed = self._calculate_qed(mol)
            base_score -= qed * 0.5
            
            return round(base_score, 2)
            
        except Exception as e:
            print(f"RDKit scoring error: {e}")
            return -7.0
    
    def _calculate_qed(self, mol: Chem.Mol) -> float:
        """计算QED (Quantitative Estimate of Drug-likeness)"""
        try:
            from rdkit.Chem.QED import qed
            return qed(mol)
        except:
            mw = Descriptors.MolWt(mol)
            logp = Descriptors.MolLogP(mol)
            tpsa = Descriptors.TPSA(mol)
            hbd = Lipinski.NumHDonors(mol)
            hba = Lipinski.NumHAcceptors(mol)
            rotatable = Lipinski.NumRotatableBonds(mol)
            aromatic_rings = Lipinski.NumAromaticRings(mol)
            
            score = 0.0
            
            if 200 <= mw <= 500:
                score += 0.15
            if 0 <= logp <= 5:
                score += 0.15
            if tpsa <= 140:
                score += 0.15
            if hbd <= 5:
                score += 0.1
            if hba <= 10:
                score += 0.1
            if rotatable <= 10:
                score += 0.1
            if 1 <= aromatic_rings <= 5:
                score += 0.1
            if Descriptors.NumHeavyAtoms(mol) <= 50:
                score += 0.15
            
            return min(1.0, score)
    
    def predict_affinity(
        self,
        smiles_list: List[str],
        pocket_center: Tuple[float, float, float] = (0, 0, 0),
        pocket_size: Tuple[float, float, float] = (20, 20, 20),
        receptor_pdbqt: Optional[str] = None
    ) -> List[Dict]:
        """
        预测分子与受体的结合亲和力
        
        优先使用Vina，否则使用RDKit打分
        """
        receptor = receptor_pdbqt or self.receptor_pdbqt
        use_vina = self.available and receptor and os.path.exists(receptor)
        
        print(f"Predicting affinity for {len(smiles_list)} molecules")
        print(f"Vina available: {self.available}")
        print(f"Receptor set: {receptor is not None}")
        print(f"Using Vina: {use_vina}")
        
        results = []
        
        if use_vina:
            with tempfile.TemporaryDirectory() as temp_dir:
                for i, smiles in enumerate(smiles_list):
                    try:
                        mol = self.smiles_to_3d(smiles)
                        if mol is None:
                            results.append(self._rdkit_fallback(smiles, i))
                            continue
                        
                        ligand_pdbqt = os.path.join(temp_dir, f"ligand_{i}.pdbqt")
                        if not self.mol_to_pdbqt(mol, ligand_pdbqt):
                            results.append(self._rdkit_fallback(smiles, i))
                            continue
                        
                        vina_result = self.run_vina_docking(
                            ligand_pdbqt,
                            receptor,
                            pocket_center,
                            pocket_size
                        )
                        
                        if vina_result.get("status") == "success":
                            results.append({
                                "smiles": smiles,
                                "affinity": vina_result["best_affinity"],
                                "all_affinities": vina_result.get("all_affinities", []),
                                "method": "vina",
                                "unit": "kcal/mol"
                            })
                        else:
                            affinity = self.rdkit_affinity_score(mol)
                            results.append({
                                "smiles": smiles,
                                "affinity": affinity,
                                "method": "rdkit_fallback",
                                "unit": "kcal/mol",
                                "vina_error": vina_result.get("message", "")
                            })
                            
                    except Exception as e:
                        print(f"Error processing {smiles}: {e}")
                        results.append(self._rdkit_fallback(smiles, i))
        else:
            print("Using RDKit-based scoring (Vina not available)")
            for i, smiles in enumerate(smiles_list):
                try:
                    mol = self.smiles_to_3d(smiles)
                    if mol:
                        affinity = self.rdkit_affinity_score(mol)
                        qed = self._calculate_qed(mol)
                        results.append({
                            "smiles": smiles,
                            "affinity": affinity,
                            "qed": round(qed, 3),
                            "method": "rdkit",
                            "unit": "kcal/mol"
                        })
                    else:
                        results.append(self._simple_fallback(smiles, i))
                except Exception as e:
                    print(f"Error processing {smiles}: {e}")
                    results.append(self._simple_fallback(smiles, i))
        
        return results
    
    def _rdkit_fallback(self, smiles: str, index: int) -> Dict:
        """RDKit后备方案"""
        try:
            mol = self.smiles_to_3d(smiles)
            if mol:
                affinity = self.rdkit_affinity_score(mol)
                return {
                    "smiles": smiles,
                    "affinity": affinity,
                    "method": "rdkit",
                    "unit": "kcal/mol"
                }
        except:
            pass
        return self._simple_fallback(smiles, index)
    
    def _simple_fallback(self, smiles: str, index: int) -> Dict:
        """简单后备方案 - 基于SMILES长度估计"""
        base = -7.0
        length_factor = (len(smiles) - 20) * 0.02
        return {
            "smiles": smiles,
            "affinity": round(base - length_factor, 2),
            "method": "simple_estimate",
            "unit": "kcal/mol"
        }


def predict_vina_affinity(
    smiles_list: List[str],
    receptor_pdb: str,
    pocket_center: Tuple[float, float, float],
    pocket_size: Tuple[float, float, float] = (20, 20, 20)
) -> List[Dict]:
    """
    便捷函数：预测结合亲和力
    """
    predictor = VinaAffinityPredictor()
    
    receptor_pdbqt = receptor_pdb.replace(".pdb", ".pdbqt")
    
    if not os.path.exists(receptor_pdbqt) and os.path.exists(receptor_pdb):
        try:
            subprocess.run(
                ["obabel", receptor_pdb, "-opdbqt", "-O", receptor_pdbqt],
                capture_output=True,
                timeout=60
            )
        except:
            pass
    
    if os.path.exists(receptor_pdbqt):
        predictor.set_receptor(receptor_pdbqt)
    
    return predictor.predict_affinity(
        smiles_list,
        pocket_center=pocket_center,
        pocket_size=pocket_size
    )


if __name__ == "__main__":
    predictor = VinaAffinityPredictor()
    print(f"Vina available: {predictor.available}")
    print(f"OpenBabel available: {predictor.obabel_available}")
    
    test_smiles = [
        "CC(=O)Oc1ccccc1C(=O)O",
        "CN1C=NC2=C1C(=O)N(C(=O)N2C)C",
        "CC(C)Cc1ccc(cc1)C(C)C(=O)O"
    ]
    
    results = predictor.predict_affinity(test_smiles)
    for r in results:
        print(f"{r['smiles']}: {r['affinity']} kcal/mol ({r['method']})")

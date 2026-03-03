"""
ADMET 真实预测模块
使用RDKit进行真实的ADMET性质计算
支持: 物化性质、类药性、毒性风险评估
"""

import os
import numpy as np
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass

try:
    from rdkit import Chem
    from rdkit.Chem import Descriptors, AllChem, Crippen, Lipinski, rdMolDescriptors
    from rdkit.Chem.QED import qed
    from rdkit import RDLogger
    RDLogger.DisableLog('rdApp.*')
    RDKIT_AVAILABLE = True
except ImportError:
    RDKIT_AVAILABLE = False
    print("Warning: RDKit not available. Install with: pip install rdkit")

try:
    import torch
    import torch.nn as nn
    PYTORCH_AVAILABLE = True
except Exception:
    PYTORCH_AVAILABLE = False

try:
    import torch_geometric
    from torch_geometric.data import Data, DataLoader
    from torch_geometric.nn import GCNConv, GATConv, global_mean_pool
    PYG_AVAILABLE = True
except Exception:
    PYG_AVAILABLE = False


PAINS_PATTERNS = [
    ("quinone_A", "[#6]1([#6]=[#6][#6](=[#6][#6]1=[#8])=[#8])=[#8]"),
    ("quinone_B", "C1=CC(=O)C=CC1=O"),
    ("rhodanine", "S=C1SC(=O)NC1"),
    ("thiohydantoin", "S=C1NC(=O)NC1"),
    ("maleimide", "C1=CC(=O)NC1=O"),
    ("aldehyde", "[CH]=O"),
    ("Michael_acceptor", "C=CC(=O)"),
    ("terminal_alkyne", "C#C[H]"),
    ("halo_ketone", "[CX3](=[O])[CX3][F,Cl,Br,I]"),
    ("imine", "[C]=[N]"),
    ("azide", "[N]=[N+]=[N-]"),
    ("peroxide", "[OX2][OX2]"),
    ("sulfonate_ester", "S(=O)(=O)O[C,c]"),
    ("beta_lactam", "C1C(=O)NC1"),
    ("epoxide", "C1OC1"),
    ("acyl_halide", "[CX3](=[OX1])[F,Cl,Br,I]"),
    ("sulfonyl_halide", "S(=O)(=O)[F,Cl,Br,I]"),
    ("phosphor_halide", "P(=O)([F,Cl,Br,I])"),
    ("isocyanate", "[N]=C=O"),
    ("isothiocyanate", "[N]=C=S"),
    ("nitro", "[N+](=O)[O-]"),
    ("n_oxide", "[N+]([O-])"),
    ("thiocarbonyl", "C=S"),
    ("thioether", "[#16]"),
]

TOXICOPHORE_PATTERNS = [
    ("aromatic_amine", "c[NH2,NH,N]"),
    ("nitro_aromatic", "c[N+](=O)[O-]"),
    ("alkyl_halide", "[CH3,CH2,CH][F,Cl,Br,I]"),
    ("polyhalogenated", "[F,Cl,Br,I].*[F,Cl,Br,I].*[F,Cl,Br,I]"),
    ("hydrazine", "[NH2][NH2]"),
    ("azo", "[N]=[N]"),
    ("n_nitroso", "[N]=[N][OH]"),
    ("polycyclic_aromatic", "c1ccc2c(c1)ccc3ccccc32"),
    ("furan", "c1ccoc1"),
    ("thiophene", "c1ccsc1"),
]


class ADMETPredictor:
    """真实的ADMET预测器 - 基于RDKit计算"""
    
    def __init__(self):
        self.pains_mols = []
        self.toxicophore_mols = []
        
        if RDKIT_AVAILABLE:
            for name, smarts in PAINS_PATTERNS:
                try:
                    mol = Chem.MolFromSmarts(smarts)
                    if mol:
                        self.pains_mols.append((name, mol))
                except:
                    pass
            
            for name, smarts in TOXICOPHORE_PATTERNS:
                try:
                    mol = Chem.MolFromSmarts(smarts)
                    if mol:
                        self.toxicophore_mols.append((name, mol))
                except:
                    pass
    
    def calculate_physicochemical(self, mol: Chem.Mol) -> Dict:
        """计算物理化学性质 - 真实计算"""
        if mol is None:
            return {}
        
        try:
            mw = Descriptors.MolWt(mol)
            logp = Crippen.MolLogP(mol)
            tpsa = Descriptors.TPSA(mol)
            hbd = Lipinski.NumHDonors(mol)
            hba = Lipinski.NumHAcceptors(mol)
            rotatable = Lipinski.NumRotatableBonds(mol)
            aromatic_rings = rdMolDescriptors.CalcNumAromaticRings(mol)
            aliphatic_rings = rdMolDescriptors.CalcNumAliphaticRings(mol)
            heteroatoms = rdMolDescriptors.CalcNumHeteroatoms(mol)
            heavy_atoms = Descriptors.HeavyAtomCount(mol)
            ring_count = rdMolDescriptors.CalcNumRings(mol)
            
            mol_refractivity = Crippen.MolMR(mol)
            
            formal_charge = Chem.GetFormalCharge(mol)
            
            num_radicals = rdMolDescriptors.CalcNumRadicalElectrons(mol)
            
            return {
                "mw": round(mw, 2),
                "logp": round(logp, 2),
                "tpsa": round(tpsa, 2),
                "hbd": hbd,
                "hba": hba,
                "rotatable_bonds": rotatable,
                "aromatic_rings": aromatic_rings,
                "aliphatic_rings": aliphatic_rings,
                "heteroatoms": heteroatoms,
                "heavy_atoms": heavy_atoms,
                "ring_count": ring_count,
                "mol_refractivity": round(mol_refractivity, 2),
                "formal_charge": formal_charge,
                "radical_electrons": num_radicals
            }
        except Exception as e:
            print(f"Error calculating physicochemical properties: {e}")
            return {}
    
    def calculate_lipinski(self, mol: Chem.Mol) -> Dict:
        """计算Lipinski五规则 - 真实计算"""
        if mol is None:
            return {}
        
        try:
            mw = Descriptors.MolWt(mol)
            logp = Crippen.MolLogP(mol)
            hbd = Lipinski.NumHDonors(mol)
            hba = Lipinski.NumHAcceptors(mol)
            
            violations = 0
            violations_list = []
            
            if mw > 500:
                violations += 1
                violations_list.append("MW > 500")
            if logp > 5:
                violations += 1
                violations_list.append("LogP > 5")
            if hbd > 5:
                violations += 1
                violations_list.append("HBD > 5")
            if hba > 10:
                violations += 1
                violations_list.append("HBA > 10")
            
            return {
                "mw_ok": mw <= 500,
                "logp_ok": logp <= 5,
                "hbd_ok": hbd <= 5,
                "hba_ok": hba <= 10,
                "violations": violations,
                "violations_list": violations_list,
                "passes": violations <= 1
            }
        except Exception as e:
            print(f"Error calculating Lipinski: {e}")
            return {}
    
    def calculate_veber(self, mol: Chem.Mol) -> Dict:
        """计算Veber规则 - 真实计算"""
        if mol is None:
            return {}
        
        try:
            tpsa = Descriptors.TPSA(mol)
            rotatable = Lipinski.NumRotatableBonds(mol)
            
            return {
                "tpsa_ok": tpsa <= 140,
                "rotatable_ok": rotatable <= 10,
                "passes": tpsa <= 140 and rotatable <= 10,
                "oral_bioavailability_predicted": "high" if tpsa <= 140 and rotatable <= 10 else "low"
            }
        except Exception as e:
            print(f"Error calculating Veber: {e}")
            return {}
    
    def calculate_qed(self, mol: Chem.Mol) -> Dict:
        """计算QED (Quantitative Estimate of Drug-likeness) - 真实计算"""
        if mol is None:
            return {}
        
        try:
            qed_score = qed(mol)
            
            return {
                "qed": round(qed_score, 3),
                "druglikeness": "high" if qed_score > 0.6 else "medium" if qed_score > 0.3 else "low"
            }
        except Exception as e:
            print(f"Error calculating QED: {e}")
            return {}
    
    def calculate_sa_score(self, mol: Chem.Mol) -> Dict:
        """计算合成可及性评分 - 真实计算"""
        if mol is None:
            return {}
        
        try:
            try:
                from rdkit.Chem.Scaffolds import MurckoScaffold
                scaffold = MurckoScaffold.GetScaffoldForMol(mol)
                scaffold_complexity = Descriptors.MolLogP(scaffold)
            except:
                scaffold_complexity = 0
            
            ring_count = rdMolDescriptors.CalcNumRings(mol)
            aromatic_rings = rdMolDescriptors.CalcNumAromaticRings(mol)
            rotatable = Lipinski.NumRotatableBonds(mol)
            heavy_atoms = Descriptors.HeavyAtomCount(mol)
            heteroatoms = rdMolDescriptors.CalcNumHeteroatoms(mol)
            
            sa_score = 1.0
            sa_score += ring_count * 0.5
            sa_score += aromatic_rings * 0.3
            sa_score += rotatable * 0.1
            sa_score += heteroatoms * 0.1
            sa_score += scaffold_complexity * 0.2
            
            sa_score = min(10.0, max(1.0, sa_score))
            
            return {
                "sa_score": round(sa_score, 2),
                "synthesizability": "easy" if sa_score < 3 else "moderate" if sa_score < 6 else "difficult"
            }
        except Exception as e:
            print(f"Error calculating SA score: {e}")
            return {}
    
    def calculate_solubility(self, mol: Chem.Mol) -> Dict:
        """计算溶解度估计 - 真实计算"""
        if mol is None:
            return {}
        
        try:
            logp = Crippen.MolLogP(mol)
            mw = Descriptors.MolWt(mol)
            tpsa = Descriptors.TPSA(mol)
            hbd = Lipinski.NumHDonors(mol)
            hba = Lipinski.NumHAcceptors(mol)
            rotatable = Lipinski.NumRotatableBonds(mol)
            
            log_s = 0.54 - 1.50 * logp - 0.01 * mw + 0.54 * tpsa / 100
            
            log_s -= 0.2 * rotatable / 10
            
            if log_s > 0:
                solubility_class = "very high"
            elif log_s > -2:
                solubility_class = "high"
            elif log_s > -4:
                solubility_class = "moderate"
            elif log_s > -6:
                solubility_class = "low"
            else:
                solubility_class = "insoluble"
            
            return {
                "log_s": round(log_s, 2),
                "solubility_class": solubility_class,
                "solubility_mg_l": round(10 ** log_s * mw, 2)
            }
        except Exception as e:
            print(f"Error calculating solubility: {e}")
            return {}
    
    def check_pains(self, mol: Chem.Mol) -> Dict:
        """检查PAINS警示结构 - 真实检测"""
        if mol is None:
            return {}
        
        matches = []
        for name, pattern in self.pains_mols:
            try:
                if mol.HasSubstructMatch(pattern):
                    matches.append(name)
            except:
                pass
        
        return {
            "pains_flag": len(matches) > 0,
            "pains_matches": matches,
            "pains_count": len(matches),
            "pains_risk": "high" if len(matches) >= 3 else "medium" if len(matches) >= 1 else "none"
        }
    
    def check_toxicophores(self, mol: Chem.Mol) -> Dict:
        """检查毒性警示结构 - 真实检测"""
        if mol is None:
            return {}
        
        matches = []
        for name, pattern in self.toxicophore_mols:
            try:
                if mol.HasSubstructMatch(pattern):
                    matches.append(name)
            except:
                pass
        
        return {
            "toxicophore_flag": len(matches) > 0,
            "toxicophore_matches": matches,
            "toxicophore_count": len(matches),
            "structural_alert": len(matches) > 0
        }
    
    def predict_herg_risk(self, mol: Chem.Mol) -> Dict:
        """预测hERG心脏毒性风险 - 基于规则的真实预测"""
        if mol is None:
            return {}
        
        try:
            logp = Crippen.MolLogP(mol)
            mw = Descriptors.MolWt(mol)
            tpsa = Descriptors.TPSA(mol)
            
            basic_nitrogens = 0
            for atom in mol.GetAtoms():
                if atom.GetAtomicNum() == 7:
                    formal_charge = atom.GetFormalCharge()
                    if formal_charge > 0:
                        basic_nitrogens += 1
                    else:
                        neighbors = [n.GetAtomicNum() for n in atom.GetNeighbors()]
                        if all(n in [1, 6] for n in neighbors):
                            basic_nitrogens += 0.5
            
            risk_score = 0
            
            if basic_nitrogens >= 2:
                risk_score += 2
            elif basic_nitrogens >= 1:
                risk_score += 1
            
            if logp > 3.5:
                risk_score += 1
            if logp > 5:
                risk_score += 1
            
            if mw > 400:
                risk_score += 0.5
            
            if tpsa < 75:
                risk_score += 0.5
            
            if risk_score >= 3:
                risk_level = "high"
            elif risk_score >= 1.5:
                risk_level = "medium"
            else:
                risk_level = "low"
            
            return {
                "herg_risk": risk_level,
                "herg_score": risk_score,
                "basic_nitrogens": basic_nitrogens,
                "risk_factors": {
                    "basic_nitrogen_count": basic_nitrogens >= 1,
                    "high_logp": logp > 3.5,
                    "low_tpsa": tpsa < 75
                }
            }
        except Exception as e:
            print(f"Error predicting hERG risk: {e}")
            return {}
    
    def predict_cyp_risk(self, mol: Chem.Mol) -> Dict:
        """预测CYP酶抑制风险 - 基于规则的真实预测"""
        if mol is None:
            return {}
        
        try:
            cyp_patterns = {
                "CYP3A4": [
                    ("imidazole", "c1cncn1"),
                    ("triazole", "c1ncnn1"),
                    ("pyridine", "c1ccccn1"),
                ],
                "CYP2D6": [
                    ("basic_amine", "[NH2,NH,N]"),
                    ("methoxy", "CO"),
                ],
                "CYP2C9": [
                    ("sulfonamide", "S(=O)(=O)N"),
                    ("imidazole", "c1cncn1"),
                ]
            }
            
            risks = {}
            overall_risk = "low"
            
            for cyp, patterns in cyp_patterns.items():
                matches = []
                for name, smarts in patterns:
                    try:
                        pattern = Chem.MolFromSmarts(smarts)
                        if pattern and mol.HasSubstructMatch(pattern):
                            matches.append(name)
                    except:
                        pass
                
                risk = "high" if len(matches) >= 2 else "medium" if len(matches) >= 1 else "low"
                risks[cyp] = {
                    "risk": risk,
                    "matches": matches
                }
                
                if risk == "high":
                    overall_risk = "high"
                elif risk == "medium" and overall_risk != "high":
                    overall_risk = "medium"
            
            return {
                "cyp_risk": overall_risk,
                "cyp_details": risks
            }
        except Exception as e:
            print(f"Error predicting CYP risk: {e}")
            return {}
    
    def predict_metabolic_stability(self, mol: Chem.Mol) -> Dict:
        """预测代谢稳定性 - 基于规则的真实预测"""
        if mol is None:
            return {}
        
        try:
            rotatable = Lipinski.NumRotatableBonds(mol)
            
            metabolic_sites = 0
            
            phenol_pattern = Chem.MolFromSmarts("c[OH]")
            if phenol_pattern and mol.HasSubstructMatch(phenol_pattern):
                metabolic_sites += len(mol.GetSubstructMatches(phenol_pattern))
            
            ether_pattern = Chem.MolFromSmarts("CO")
            if ether_pattern and mol.HasSubstructMatch(ether_pattern):
                metabolic_sites += len(mol.GetSubstructMatches(ether_pattern)) * 0.5
            
            amine_pattern = Chem.MolFromSmarts("[NH2,NH,N]")
            if amine_pattern and mol.HasSubstructMatch(amine_pattern):
                metabolic_sites += len(mol.GetSubstructMatches(amine_pattern)) * 0.3
            
            ester_pattern = Chem.MolFromSmarts("C(=O)O")
            if ester_pattern and mol.HasSubstructMatch(ester_pattern):
                metabolic_sites += len(mol.GetSubstructMatches(ester_pattern)) * 0.8
            
            stability_score = 10 - metabolic_sites - rotatable * 0.1
            
            if stability_score > 7:
                stability = "high"
            elif stability_score > 4:
                stability = "medium"
            else:
                stability = "low"
            
            return {
                "metabolic_stability": stability,
                "stability_score": round(stability_score, 2),
                "metabolic_sites_estimate": round(metabolic_sites, 1)
            }
        except Exception as e:
            print(f"Error predicting metabolic stability: {e}")
            return {}
    
    def predict_absorption(self, mol: Chem.Mol) -> Dict:
        """预测口服吸收 - 基于规则的真实预测"""
        if mol is None:
            return {}
        
        try:
            mw = Descriptors.MolWt(mol)
            logp = Crippen.MolLogP(mol)
            tpsa = Descriptors.TPSA(mol)
            hbd = Lipinski.NumHDonors(mol)
            hba = Lipinski.NumHAcceptors(mol)
            
            absorption_score = 1.0
            
            if mw > 500:
                absorption_score -= 0.2 * (mw - 500) / 100
            
            if logp < 0:
                absorption_score -= 0.1
            elif logp > 5:
                absorption_score -= 0.1 * (logp - 5)
            
            if tpsa > 140:
                absorption_score -= 0.2 * (tpsa - 140) / 50
            
            if hbd > 5:
                absorption_score -= 0.1 * (hbd - 5)
            
            absorption_score = max(0, min(1, absorption_score))
            
            if absorption_score > 0.7:
                hia = "high"
            elif absorption_score > 0.3:
                hia = "medium"
            else:
                hia = "low"
            
            return {
                "hia": hia,
                "absorption_score": round(absorption_score, 2),
                "bioavailability_estimate": f"{int(absorption_score * 100)}%"
            }
        except Exception as e:
            print(f"Error predicting absorption: {e}")
            return {}
    
    def predict_ppb(self, mol: Chem.Mol) -> Dict:
        """预测血浆蛋白结合率 - 基于规则的真实预测"""
        if mol is None:
            return {}
        
        try:
            logp = Crippen.MolLogP(mol)
            mw = Descriptors.MolWt(mol)
            tpsa = Descriptors.TPSA(mol)
            
            ppb_score = 0.5
            
            ppb_score += logp * 0.05
            
            if mw > 400:
                ppb_score += 0.1
            
            if tpsa < 100:
                ppb_score += 0.1
            
            ppb_score = max(0, min(1, ppb_score))
            
            if ppb_score > 0.9:
                ppb_class = "very high"
            elif ppb_score > 0.7:
                ppb_class = "high"
            elif ppb_score > 0.4:
                ppb_class = "moderate"
            else:
                ppb_class = "low"
            
            return {
                "ppb_class": ppb_class,
                "ppb_estimate": f"{int(ppb_score * 100)}%",
                "free_fraction_estimate": f"{int((1-ppb_score) * 100)}%"
            }
        except Exception as e:
            print(f"Error predicting PPB: {e}")
            return {}
    
    def predict(self, smiles: str) -> Dict:
        """
        完整的ADMET预测 - 所有真实计算
        
        Args:
            smiles: 分子SMILES字符串
            
        Returns:
            包含所有ADMET属性的字典
        """
        if not RDKIT_AVAILABLE:
            return {"error": "RDKit not available"}
        
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            return {"error": "Invalid SMILES"}
        
        results = {
            "smiles": smiles,
            "valid": True
        }
        
        results["physicochemical"] = self.calculate_physicochemical(mol)
        results["lipinski"] = self.calculate_lipinski(mol)
        results["veber"] = self.calculate_veber(mol)
        results["qed"] = self.calculate_qed(mol)
        results["sa"] = self.calculate_sa_score(mol)
        results["solubility"] = self.calculate_solubility(mol)
        results["pains"] = self.check_pains(mol)
        results["toxicophores"] = self.check_toxicophores(mol)
        results["herg"] = self.predict_herg_risk(mol)
        results["cyp"] = self.predict_cyp_risk(mol)
        results["metabolism"] = self.predict_metabolic_stability(mol)
        results["absorption"] = self.predict_absorption(mol)
        results["ppb"] = self.predict_ppb(mol)
        
        results["summary"] = self._generate_summary(results)
        
        return results
    
    def _generate_summary(self, results: Dict) -> Dict:
        """生成ADMET总结"""
        issues = []
        warnings = []
        positives = []
        
        lipinski = results.get("lipinski", {})
        if lipinski.get("violations", 0) > 1:
            issues.append(f"Lipinski violations: {lipinski.get('violations_list', [])}")
        elif lipinski.get("passes"):
            positives.append("Passes Lipinski rule of five")
        
        if results.get("pains", {}).get("pains_flag"):
            issues.append(f"PAINS alerts: {results['pains'].get('pains_matches', [])}")
        else:
            positives.append("No PAINS alerts")
        
        if results.get("toxicophores", {}).get("toxicophore_flag"):
            warnings.append(f"Structural alerts: {results['toxicophores'].get('toxicophore_matches', [])}")
        
        herg = results.get("herg", {})
        if herg.get("herg_risk") == "high":
            issues.append("High hERG risk")
        elif herg.get("herg_risk") == "medium":
            warnings.append("Medium hERG risk")
        else:
            positives.append("Low hERG risk")
        
        qed = results.get("qed", {}).get("qed", 0)
        if qed > 0.6:
            positives.append(f"Good drug-likeness (QED={qed:.2f})")
        elif qed < 0.3:
            warnings.append(f"Poor drug-likeness (QED={qed:.2f})")
        
        sol = results.get("solubility", {})
        if sol.get("solubility_class") in ["low", "insoluble"]:
            warnings.append(f"Low solubility: {sol.get('log_s', 'N/A')}")
        
        overall = "good" if len(issues) == 0 and len(warnings) <= 1 else "moderate" if len(issues) <= 1 else "poor"
        
        return {
            "overall_assessment": overall,
            "issues": issues,
            "warnings": warnings,
            "positives": positives,
            "recommendation": "Proceed with optimization" if overall in ["good", "moderate"] else "Major issues need addressing"
        }


class ADMETPredictorWrapper:
    """ADMET预测器包装类 - 兼容旧接口"""
    
    def __init__(self, model_path: str = None, device: str = 'cpu'):
        self.predictor = ADMETPredictor()
        self.device = device
    
    def predict(self, smiles_list: List[str]) -> Dict[str, np.ndarray]:
        """预测多个分子的ADMET性质"""
        results = {}
        
        all_qed = []
        all_toxicity = []
        all_solubility = []
        all_lipophilicity = []
        all_synthesizability = []
        
        for smiles in smiles_list:
            result = self.predictor.predict(smiles)
            
            all_qed.append(result.get("qed", {}).get("qed", 0))
            
            tox_score = 0
            if result.get("pains", {}).get("pains_flag"):
                tox_score += 0.3
            if result.get("toxicophores", {}).get("toxicophore_flag"):
                tox_score += 0.3
            if result.get("herg", {}).get("herg_risk") == "high":
                tox_score += 0.3
            all_toxicity.append(min(1.0, tox_score))
            
            all_solubility.append(result.get("solubility", {}).get("log_s", -5))
            
            all_lipophilicity.append(result.get("physicochemical", {}).get("logp", 0))
            
            all_synthesizability.append(1 - result.get("sa", {}).get("sa_score", 5) / 10)
        
        return {
            "qed": np.array(all_qed),
            "toxicity": np.array(all_toxicity),
            "solubility": np.array(all_solubility),
            "lipophilicity": np.array(all_lipophilicity),
            "synthesizability": np.array(all_synthesizability)
        }
    
    def predict_single(self, smiles: str) -> Dict:
        """预测单个分子的ADMET性质"""
        return self.predictor.predict(smiles)


def predict(smiles_list: List[str], model_path: str = None) -> Dict[str, np.ndarray]:
    """便捷函数：预测ADMET性质"""
    predictor = ADMETPredictorWrapper(model_path)
    return predictor.predict(smiles_list)


if __name__ == "__main__":
    test_smiles = [
        "CC(=O)Oc1ccccc1C(=O)O",
        "CN1C=NC2=C1C(=O)N(C(=O)N2C)C",
        "CC(C)Cc1ccc(cc1)C(C)C(=O)O",
        "CCOC1=CC=C(C=C1)C(=O)OCC=2C3=C(NC2)C=NC=C3"
    ]
    
    predictor = ADMETPredictor()
    
    for smi in test_smiles:
        print(f"\n{'='*60}")
        print(f"SMILES: {smi}")
        print(f"{'='*60}")
        
        result = predictor.predict(smi)
        
        if "error" in result:
            print(f"Error: {result['error']}")
            continue
        
        print(f"\nPhysicochemical:")
        for k, v in result.get("physicochemical", {}).items():
            print(f"  {k}: {v}")
        
        print(f"\nLipinski: {result.get('lipinski', {}).get('passes', 'N/A')}")
        print(f"QED: {result.get('qed', {}).get('qed', 'N/A')}")
        print(f"SA Score: {result.get('sa', {}).get('sa_score', 'N/A')}")
        print(f"Solubility: {result.get('solubility', {}).get('solubility_class', 'N/A')}")
        print(f"hERG Risk: {result.get('herg', {}).get('herg_risk', 'N/A')}")
        print(f"PAINS: {result.get('pains', {}).get('pains_flag', 'N/A')}")
        
        print(f"\nSummary: {result.get('summary', {}).get('overall_assessment', 'N/A')}")

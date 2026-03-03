"""
Ligand Preprocessor Module
功能: 读取、标准化、质子化枚举、构象生成并最小化SDF文件中的分子
"""

import os
import json
from typing import List, Tuple, Optional, Dict
from pathlib import Path

try:
    from rdkit import Chem
    from rdkit.Chem import AllChem, MolStandardize, Descriptors
    from rdkit.Chem.MolStandardize import rdMolStandardize
    from rdkit import RDLogger
    RDLogger.DisableLog('rdApp.*')
except ImportError:
    raise ImportError("RDKit is required. Install with: pip install rdkit")

try:
    from dimorphite_dl import DimorphiteDL
    DIMORPHITE_AVAILABLE = True
except ImportError:
    DIMORPHITE_AVAILABLE = False
    print("Warning: dimorphite_dl not available. Protonation enumeration will be skipped.")


class LigandPreprocessor:
    """小分子预处理类"""
    
    def __init__(self, pH: float = 7.4, ph_range: float = 1.0, 
                 num_confs: int = 10, random_seed: int = 42):
        """
        初始化预处理器
        
        Args:
            pH: 目标pH值
            ph_range: pH变化范围
            num_confs: 要生成的构象数量
            random_seed: 随机种子
        """
        self.pH = pH
        self.ph_range = ph_range
        self.num_confs = num_confs
        self.random_seed = random_seed
        
    def load_sdf(self, sdf_path: str) -> List[Chem.Mol]:
        """
        读取SDF文件
        
        Args:
            sdf_path: SDF文件路径
            
        Returns:
            分子对象列表
        """
        if not os.path.exists(sdf_path):
            raise FileNotFoundError(f"SDF file not found: {sdf_path}")
        
        supplier = Chem.SDMolSupplier(sdf_path, removeHs=False)
        mols = []
        for mol in supplier:
            if mol is not None:
                mols.append(mol)
        
        print(f"Loaded {len(mols)} molecules from {sdf_path}")
        return mols
    
    def standardize_mol(self, mol: Chem.Mol) -> Chem.Mol:
        """
        标准化分子（去盐、互变异构体规范化、金属离子去除等）
        
        Args:
            mol: 输入分子
            
        Returns:
            标准化后的分子
        """
        try:
            mol = Chem.Mol(mol)
            
            remover = rdMolStandardize.MetalRemover()
            mol = remover.remove(mol)
            
            remover = rdMolStandardize.LargestFragmentChooser()
            mol = remover.choose(mol)
            
            normalizer = rdMolStandardize.TautomerEnumerator()
            mol = normalizer.normalize(mol)
            
            normalizer = rdMolStandardize.ChargeNormalizer()
            mol = normalizer.normalize(mol)
            
            mol = Chem.Mol(mol)
            
            return mol
            
        except Exception as e:
            print(f"Error standardizing molecule: {e}")
            return mol
    
    def enumerate_protonation(self, mol: Chem.Mol) -> List[Chem.Mol]:
        """
        枚举质子化状态
        
        Args:
            mol: 输入分子
            
        Returns:
            质子化变体列表
        """
        if not DIMORPHITE_AVAILABLE:
            return [mol]
        
        try:
            smiles = Chem.MolToSmiles(mol)
            min_ph = self.pH - self.ph_range
            max_ph = self.pH + self.ph_range
            
            dimorphite = DimorphiteDL(
                min_ph=min_ph, 
                max_ph=max_ph,
                pka_precision=1.0
            )
            
            protonated_smiles_list = dimorphite.protonate(smiles)
            
            mols = []
            for smi in protonated_smiles_list:
                m = Chem.MolFromSmiles(smi)
                if m is not None:
                    mols.append(m)
            
            return mols if mols else [mol]
            
        except Exception as e:
            print(f"Error in protonation enumeration: {e}")
            return [mol]
    
    def generate_conformers(self, mol: Chem.Mol, num_confs: int = None) -> Chem.Mol:
        """
        生成3D构象
        
        Args:
            mol: 输入分子
            num_confs: 构象数量
            
        Returns:
            带3D坐标的分子
        """
        if num_confs is None:
            num_confs = self.num_confs
            
        try:
            mol_with_h = Chem.AddHs(mol)
            
            params = AllChem.ETKDGv3()
            params.random_seed = self.random_seed
            params.num_threads = 0
            
            result = AllChem.EmbedMultipleConfs(mol_with_h, numConfs=num_confs, params=params)
            
            if len(result) == 0:
                print("Warning: Could not generate conformers with ETKDGv3, trying basic embedding")
                params = AllChem.ETKDGv3()
                params.random_seed = self.random_seed
                AllChem.EmbedMolecule(mol_with_h, params)
            
            return mol_with_h
            
        except Exception as e:
            print(f"Error generating conformers: {e}")
            mol_with_h = Chem.AddHs(mol)
            try:
                AllChem.EmbedMolecule(mol_with_h, randomSeed=self.random_seed)
            except:
                pass
            return mol_with_h
    
    def minimize_conformer(self, mol: Chem.Mol, conf_id: int = 0) -> Chem.Mol:
        """
        能量最小化构象
        
        Args:
            mol: 带3D坐标的分子
            conf_id: 要最小化的构象ID
            
        Returns:
            最小化后的分子
        """
        try:
            AllChem.MMFFOptimizeMolecule(mol, confId=conf_id)
            return mol
        except Exception as e:
            print(f"MMFF optimization failed: {e}, trying UFF")
            try:
                AllChem.UFFOptimizeMolecule(mol, confId=conf_id)
            except:
                pass
            return mol
    
    def prepare_molecule(self, mol: Chem.Mol, 
                        enumerate_protonation: bool = True,
                        generate_conformers: bool = True,
                        minimize: bool = True) -> List[Chem.Mol]:
        """
        完整的分子预处理流程
        
        Args:
            mol: 输入分子
            enumerate_protonation: 是否枚举质子化
            generate_conformers: 是否生成构象
            minimize: 是否进行能量最小化
            
        Returns:
            处理后的分子列表
        """
        mol = self.standardize_mol(mol)
        
        if enumerate_protonation:
            protonation_mols = self.enumerate_protonation(mol)
        else:
            protonation_mols = [mol]
        
        result_mols = []
        for pmol in protonation_mols:
            if generate_conformers:
                pmol = self.generate_conformers(pmol)
            
            if minimize:
                pmol = self.minimize_conformer(pmol)
            
            result_mols.append(pmol)
        
        return result_mols
    
    def compute_descriptors(self, mol: Chem.Mol) -> Dict[str, float]:
        """
        计算分子描述符
        
        Args:
            mol: 分子对象
            
        Returns:
            描述符字典
        """
        try:
            descriptors = {
                'MW': Descriptors.MolWt(mol),
                'LogP': Descriptors.MolLogP(mol),
                'TPSA': Descriptors.TPSA(mol),
                'NumHDonors': Descriptors.NumHDonors(mol),
                'NumHAcceptors': Descriptors.NumHAcceptors(mol),
                'NumRotatableBonds': Descriptors.NumRotatableBonds(mol),
                'NumAromaticRings': Descriptors.NumAromaticRings(mol),
                'NumHeavyAtoms': Descriptors.HeavyAtomCount(mol),
            }
            return descriptors
        except Exception as e:
            print(f"Error computing descriptors: {e}")
            return {}
    
    def save_sdf(self, mols: List[Chem.Mol], output_path: str) -> bool:
        """
        保存分子到SDF文件
        
        Args:
            mols: 分子列表
            output_path: 输出文件路径
            
        Returns:
            是否成功
        """
        try:
            writer = Chem.SDWriter(output_path)
            for i, mol in enumerate(mols):
                mol.SetProp("_Name", f"mol_{i}")
                writer.write(mol)
            writer.close()
            print(f"Saved {len(mols)} molecules to {output_path}")
            return True
        except Exception as e:
            print(f"Error saving SDF: {e}")
            return False


def load_and_prepare_sdf(sdf_path: str, 
                         output_path: Optional[str] = None,
                         enumerate_protonation: bool = True,
                         generate_conformers: bool = True,
                         minimize: bool = True) -> List[Chem.Mol]:
    """
    便捷函数：加载并预处理SDF文件
    
    Args:
        sdf_path: 输入SDF文件路径
        output_path: 输出SDF文件路径（可选）
        enumerate_protonation: 是否枚举质子化
        generate_conformers: 是否生成构象
        minimize: 是否最小化
        
    Returns:
        处理后的分子列表
    """
    preprocessor = LigandPreprocessor()
    
    mols = preprocessor.load_sdf(sdf_path)
    
    prepared_mols = []
    for mol in mols:
        prepared = preprocessor.prepare_molecule(
            mol,
            enumerate_protonation=enumerate_protonation,
            generate_conformers=generate_conformers,
            minimize=minimize
        )
        prepared_mols.extend(prepared)
    
    if output_path:
        preprocessor.save_sdf(prepared_mols, output_path)
    
    return prepared_mols


def prepare_smiles(smiles: str,
                   generate_conformers: bool = True,
                   minimize: bool = True) -> Optional[Chem.Mol]:
    """
    便捷函数：处理单个SMILES
    
    Args:
        smiles: SMILES字符串
        generate_conformers: 是否生成构象
        minimize: 是否最小化
        
    Returns:
        处理后的分子或None
    """
    preprocessor = LigandPreprocessor()
    
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        print(f"Invalid SMILES: {smiles}")
        return None
    
    prepared = preprocessor.prepare_molecule(
        mol,
        enumerate_protonation=False,
        generate_conformers=generate_conformers,
        minimize=minimize
    )
    
    return prepared[0] if prepared else None


def smiles_to_3d(smiles: str, output_path: str = None) -> Optional[Chem.Mol]:
    """
    将SMILES转换为3D分子
    
    Args:
        smiles: SMILES字符串
        output_path: 输出文件路径（可选）
        
    Returns:
        3D分子对象
    """
    mol = prepare_smiles(smiles, generate_conformers=True, minimize=True)
    
    if output_path and mol:
        preprocessor = LigandPreprocessor()
        preprocessor.save_sdf([mol], output_path)
    
    return mol


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        input_sdf = sys.argv[1]
        output_sdf = sys.argv[2] if len(sys.argv) > 2 else None
        
        print(f"Processing: {input_sdf}")
        mols = load_and_prepare_sdf(input_sdf, output_sdf)
        print(f"Processed {len(mols)} molecules")
    else:
        print("Usage: python ligand_preprocessor.py <input.sdf> [output.sdf]")
        print("\nExample test:")
        test_smiles = "CC(=O)OC1=CC=CC=C1C(=O)O"
        mol = prepare_smiles(test_smiles)
        if mol:
            print(f"Successfully prepared molecule: {Chem.MolToSmiles(mol)}")

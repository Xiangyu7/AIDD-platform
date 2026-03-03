"""
Protein Pocket Preparer Module
功能: 修复PDB文件、加氢、分配电荷，并识别结合口袋
"""

import os
import json
import subprocess
import tempfile
from typing import Dict, List, Optional, Tuple
from pathlib import Path

try:
    import pdbfixer
    from simtk.openmm import app
    from simtk import unit
    PDBFIXER_AVAILABLE = True
except ImportError:
    PDBFIXER_AVAILABLE = False
    print("Warning: pdbfixer or OpenMM not available. Some functions may be limited.")

try:
    import fpocket
    FPOCKET_AVAILABLE = True
except ImportError:
    FPOCKET_AVAILABLE = False
    print("Warning: fpocket not available. Pocket detection will use alternative method.")

try:
    from rdkit import Chem
    from rdkit import Geometry
    RDKIT_AVAILABLE = True
except ImportError:
    RDKIT_AVAILABLE = False


class ProteinPocketPreparer:
    """蛋白预处理与口袋识别类"""
    
    def __init__(self, pH: float = 7.4, temperature: float = 300.0):
        """
        初始化预处理器
        
        Args:
            pH: 目标pH值
            temperature: 温度（开尔文）
        """
        self.pH = pH
        self.temperature = temperature
        
    def load_pdb(self, pdb_path: str):
        """
        加载PDB文件
        
        Args:
            pdb_path: PDB文件路径
            
        Returns:
            PDBFixer对象或RDKit Mol对象
        """
        if not os.path.exists(pdb_path):
            raise FileNotFoundError(f"PDB file not found: {pdb_path}")
        
        if PDBFIXER_AVAILABLE:
            fixer = pdbfixer.PDBFixer(filename=pdb_path)
            return fixer
        else:
            if not RDKIT_AVAILABLE:
                raise ImportError("Either pdbfixer or RDKit is required")
            mol = Chem.MolFromPDBFile(pdb_path)
            if mol is None:
                raise ValueError(f"Could not load PDB file: {pdb_path}")
            return mol
    
    def fix_protein(self, fixer, 
                    remove_water: bool = True,
                    add_hydrogens: bool = True,
                    add_solvent: bool = False):
        """
        修复蛋白结构
        
        Args:
            fixer: PDBFixer对象或RDKit Mol对象
            remove_water: 是否去除水分子
            add_hydrogens: 是否加氢
            add_solvent: 是否添加溶剂
            
        Returns:
            修复后的对象
        """
        if PDBFIXER_AVAILABLE:
            fixer.findMissingResidues()
            fixer.findMissingAtoms()
            fixer.addMissingAtoms()
            
            if remove_water:
                fixer.removeWaters()
            
            if add_hydrogens:
                fixer.addMissingHydrogens(pH=self.pH)
            
            return fixer
        else:
            mol = fixer
            if remove_water:
                atoms_to_remove = []
                for atom in mol.GetAtoms():
                    if atom.GetSymbol() == 'O' and atom.GetTotalNumHs() == 1:
                        atoms_to_remove.append(atom.GetIdx())
                for idx in sorted(atoms_to_remove, reverse=True):
                    try:
                        mol.RemoveAtom(idx)
                    except:
                        pass
            
            if add_hydrogens:
                mol = Chem.AddHs(mol)
            
            return mol
    
    def save_pdb(self, fixer, output_path: str) -> bool:
        """
        保存修复后的PDB文件
        
        Args:
            fixer: PDBFixer对象或RDKit Mol对象
            output_path: 输出文件路径
            
        Returns:
            是否成功
        """
        try:
            if PDBFIXER_AVAILABLE:
                with open(output_path, 'w') as f:
                    app.PDBFile.writeFile(fixer.topology, fixer.positions, f)
            else:
                Chem.MolToPDBFile(fixer, output_path)
            
            print(f"Saved prepared protein to {output_path}")
            return True
        except Exception as e:
            print(f"Error saving PDB: {e}")
            return False
    
    def find_pockets_fpocket(self, pdb_path: str, output_dir: str = None) -> List[Dict]:
        """
        使用fpocket识别口袋
        
        Args:
            pdb_path: PDB文件路径
            output_dir: 输出目录
            
        Returns:
            口袋信息列表
        """
        if not FPOCKET_AVAILABLE:
            print("fpocket not available, using fallback method")
            return self._find_pockets_fallback(pdb_path)
        
        if output_dir is None:
            output_dir = os.path.dirname(pdb_path)
        
        pocket_dir = os.path.join(output_dir, "pockets")
        os.makedirs(pocket_dir, exist_ok=True)
        
        try:
            from fpocket import fpocket
            
            args = [
                "-f", pdb_path,
                "-o", pocket_dir
            ]
            
            result = subprocess.run(
                ["fpocket"] + args,
                capture_output=True,
                text=True
            )
            
            pockets = []
            pocket_files = sorted(Path(pocket_dir).glob("*pocket*.pdb"))
            
            for i, pocket_file in enumerate(pocket_files):
                pocket_info = self._parse_fpocket_output(pocket_file, i)
                if pocket_info:
                    pockets.append(pocket_info)
            
            if not pockets:
                print("No pockets found by fpocket, using fallback method")
                return self._find_pockets_fallback(pdb_path)
            
            return pockets
            
        except Exception as e:
            print(f"Error running fpocket: {e}")
            return self._find_pockets_fallback(pdb_path)
    
    def _parse_fpocket_output(self, pocket_file: Path, index: int) -> Optional[Dict]:
        """
        解析fpocket输出
        
        Args:
            pocket_file: 口袋PDB文件
            index: 口袋索引
            
        Returns:
            口袋信息字典
        """
        try:
            with open(pocket_file, 'r') as f:
                lines = f.readlines()
            
            coords = []
            for line in lines:
                if line.startswith("ATOM") or line.startswith("HETATM"):
                    x = float(line[30:38])
                    y = float(line[38:46])
                    z = float(line[46:54])
                    coords.append((x, y, z))
            
            if not coords:
                return None
            
            coords = list(zip(*coords))
            center = (
                (max(coords[0]) + min(coords[0])) / 2,
                (max(coords[1]) + min(coords[1])) / 2,
                (max(coords[2]) + min(coords[2])) / 2
            )
            size = (
                max(coords[0]) - min(coords[0]),
                max(coords[1]) - min(coords[1]),
                max(coords[2]) - min(coords[2])
            )
            
            return {
                'pocket_id': index + 1,
                'center': {'x': center[0], 'y': center[1], 'z': center[2]},
                'size': {'x': size[0], 'y': size[1], 'z': size[2]},
                'num_atoms': len(coords[0])
            }
            
        except Exception as e:
            print(f"Error parsing pocket file: {e}")
            return None
    
    def _find_pockets_fallback(self, pdb_path: str) -> List[Dict]:
        """
        备选方法：使用简单几何方法找口袋
        
        Args:
            pdb_path: PDB文件路径
            
        Returns:
            口袋信息列表
        """
        try:
            if PDBFIXER_AVAILABLE:
                fixer = pdbfixer.PDBFixer(filename=pdb_path)
                positions = list(fixer.positions)
                
                if len(positions) < 10:
                    return []
                
                coords = [(p[0].value_in_unit(unit.angstrom),
                          p[1].value_in_unit(unit.angstrom),
                          p[2].value_in_unit(unit.angstrom)) for p in positions]
            else:
                mol = Chem.MolFromPDBFile(pdb_path)
                if mol is None:
                    return []
                
                conf = mol.GetConformer()
                coords = []
                for i in range(mol.GetNumAtoms()):
                    pos = conf.GetAtomPosition(i)
                    coords.append((pos.x, pos.y, pos.z))
                
                if len(coords) < 10:
                    return []
            
            min_coords = [min(c[i] for c in coords) for i in range(3)]
            max_coords = [max(c[i] for c in coords) for i in range(3)]
            
            center = [(min_coords[i] + max_coords[i]) / 2 for i in range(3)]
            size = [max_coords[i] - min_coords[i] for i in range(3)]
            
            return [{
                'pocket_id': 1,
                'center': {'x': center[0], 'y': center[1], 'z': center[2]},
                'size': {'x': size[0], 'y': size[1], 'z': size[2]},
                'num_atoms': len(coords),
                'method': 'geometric_center'
            }]
            
        except Exception as e:
            print(f"Error in fallback pocket detection: {e}")
            return []
    
    def select_best_pocket(self, pockets: List[Dict]) -> Dict:
        """
        选择最佳口袋（通常选择最大的或得分最高的）
        
        Args:
            pockets: 口袋列表
            
        Returns:
            最佳口袋信息
        """
        if not pockets:
            raise ValueError("No pockets provided")
        
        if 'score' in pockets[0]:
            best = max(pockets, key=lambda x: x.get('score', 0))
        else:
            best = max(pockets, key=lambda x: x.get('num_atoms', 0))
        
        return best
    
    def save_pocket_info(self, pocket_info: Dict, output_path: str) -> bool:
        """
        保存口袋信息到JSON
        
        Args:
            pocket_info: 口袋信息
            output_path: 输出文件路径
            
        Returns:
            是否成功
        """
        try:
            with open(output_path, 'w') as f:
                json.dump(pocket_info, f, indent=2)
            print(f"Saved pocket info to {output_path}")
            return True
        except Exception as e:
            print(f"Error saving pocket info: {e}")
            return False
    
    def prepare_and_find_pockets(self, pdb_path: str, 
                                   output_pdb: str = None,
                                   output_json: str = None,
                                   use_fpocket: bool = True) -> Tuple[str, Dict]:
        """
        完整的蛋白预处理和口袋识别流程
        
        Args:
            pdb_path: 输入PDB文件路径
            output_pdb: 输出PDB文件路径
            output_json: 输出JSON文件路径
            use_fpocket: 是否使用fpocket
            
        Returns:
            (处理后的PDB路径, 口袋信息字典)
        """
        print(f"Loading protein from {pdb_path}")
        fixer = self.load_pdb(pdb_path)
        
        print("Fixing protein structure...")
        fixer = self.fix_protein(fixer)
        
        if output_pdb is None:
            base, ext = os.path.splitext(pdb_path)
            output_pdb = f"{base}_prepared{ext}"
        
        self.save_pdb(fixer, output_pdb)
        
        print("Finding binding pockets...")
        if use_fpocket and FPOCKET_AVAILABLE:
            pockets = self.find_pockets_fpocket(output_pdb)
        else:
            pockets = self._find_pockets_fallback(output_pdb)
        
        if not pockets:
            print("Warning: No pockets found!")
            pocket_info = {'pockets': [], 'selected_pocket': None}
        else:
            best_pocket = self.select_best_pocket(pockets)
            pocket_info = {
                'pockets': pockets,
                'selected_pocket': best_pocket,
                'protein_file': output_pdb
            }
            
            if output_json:
                self.save_pocket_info(pocket_info, output_json)
        
        return output_pdb, pocket_info


def prepare_protein_and_pocket(pdb_path: str,
                                 output_pdb: str = None,
                                 output_json: str = None,
                                 use_fpocket: bool = True) -> Tuple[str, Dict]:
    """
    便捷函数：预处理蛋白并识别口袋
    
    Args:
        pdb_path: 输入PDB文件路径
        output_pdb: 输出PDB文件路径
        output_json: 输出JSON文件路径
        use_fpocket: 是否使用fpocket
        
    Returns:
        (处理后的PDB路径, 口袋信息字典)
    """
    preparer = ProteinPocketPreparer()
    return preparer.prepare_and_find_pockets(
        pdb_path, output_pdb, output_json, use_fpocket
    )


def get_pocket_center(pocket_info: Dict) -> Tuple[float, float, float]:
    """
    获取口袋中心坐标
    
    Args:
        pocket_info: 口袋信息字典
        
    Returns:
        (x, y, z) 中心坐标
    """
    if 'selected_pocket' in pocket_info:
        pocket = pocket_info['selected_pocket']
    else:
        pocket = pocket_info
    
    center = pocket['center']
    return (center['x'], center['y'], center['z'])


def get_pocket_size(pocket_info: Dict) -> Tuple[float, float, float]:
    """
    获取口袋尺寸
    
    Args:
        pocket_info: 口袋信息字典
        
    Returns:
        (size_x, size_y, size_z)
    """
    if 'selected_pocket' in pocket_info:
        pocket = pocket_info['selected_pocket']
    else:
        pocket = pocket_info
    
    size = pocket['size']
    return (size['x'], size['y'], size['z'])


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        input_pdb = sys.argv[1]
        output_pdb = sys.argv[2] if len(sys.argv) > 2 else None
        output_json = sys.argv[3] if len(sys.argv) > 3 else None
        
        print(f"Processing: {input_pdb}")
        pdb_file, pocket_info = prepare_protein_and_pocket(
            input_pdb, output_pdb, output_json
        )
        print(f"Prepared protein saved to: {pdb_file}")
        print(f"Selected pocket center: {get_pocket_center(pocket_info)}")
    else:
        print("Usage: python protein_pocket_preparer.py <input.pdb> [output.pdb] [output.json]")
        print("\nExample:")
        print("  python protein_pocket_preparer.py 4.pdb 4_prepared.pdb pocket_4.json")

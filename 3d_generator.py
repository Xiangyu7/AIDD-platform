"""
3D Conditional Generator Module
功能: 基于蛋白口袋的3D分子生成（集成等变扩散模型或Pocket2Mol风格）
"""

import os
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import List, Dict, Tuple, Optional

try:
    from rdkit import Chem
    from rdkit.Chem import AllChem, rdForceFieldHelpers
    from rdkit import RDLogger
    RDLogger.DisableLog('rdApp.*')
except ImportError:
    raise ImportError("RDKit is required")


class PocketEncoder(nn.Module):
    """
    蛋白口袋编码器
    将蛋白口袋信息编码为条件向量
    """
    
    def __init__(self, hidden_dim: int = 256, num_layers: int = 4):
        """
        初始化编码器
        
        Args:
            hidden_dim: 隐藏层维度
            num_layers: 层数
        """
        super().__init__()
        
        self.node_embedding = nn.Linear(27, hidden_dim)
        
        self.layers = nn.ModuleList([
            nn.TransformerEncoderLayer(
                d_model=hidden_dim,
                nhead=4,
                dim_feedforward=hidden_dim * 2,
                dropout=0.1,
                batch_first=True
            )
            for _ in range(num_layers)
        ])
        
        self.pool = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim)
        )
        
    def forward(self, atom_features, positions, mask=None):
        """
        前向传播
        
        Args:
            atom_features: 原子特征 [N, 27]
            positions: 原子位置 [N, 3]
            mask: 注意力掩码
            
        Returns:
            口袋表示 [hidden_dim]
        """
        x = self.node_embedding(atom_features)
        
        for layer in self.layers:
            x = layer(x, src_key_padding_mask=mask)
        
        if mask is not None:
            x = x * (~mask).unsqueeze(-1)
            x = x.sum(dim=1) / (~mask).sum(dim=1, keepdim=True)
        else:
            x = x.mean(dim=1)
        
        pocket_repr = self.pool(x)
        
        return pocket_repr


class AtomDecoder(nn.Module):
    """
    原子解码器
    逐步生成分子原子
    """
    
    def __init__(self, hidden_dim: int = 256, vocab_size: int = 50):
        """
        初始化解码器
        
        Args:
            hidden_dim: 隐藏层维度
            vocab_size: 原子类型数量
        """
        super().__init__()
        
        self.atom_type_mlp = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, vocab_size)
        )
        
        self.position_mlp = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 3)
        )
        
    def forward(self, current_features, pocket_condition):
        """
        解码新原子
        
        Args:
            current_features: 当前分子特征
            pocket_condition: 口袋条件
            
        Returns:
            (原子类型logits, 位置)
        """
        combined = torch.cat([current_features, pocket_condition], dim=-1)
        
        atom_logits = self.atom_type_mlp(combined)
        
        positions = self.position_mlp(combined)
        
        return atom_logits, positions


class EquivariantDiffusion(nn.Module):
    """
    等变扩散模型
    用于3D分子生成
    """
    
    def __init__(self, hidden_dim: int = 256, num_layers: int = 4):
        """
        初始化扩散模型
        
        Args:
            hidden_dim: 隐藏层维度
            num_layers: 层数
        """
        super().__init__()
        
        self.pocket_encoder = PocketEncoder(hidden_dim, num_layers)
        
        self.atom_decoder = AtomDecoder(hidden_dim)
        
        self.time_mlp = nn.Sequential(
            nn.Linear(1, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim)
        )
        
        self.update_mlp = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim)
        )
        
    def encode_pocket(self, atom_features, positions, mask=None):
        """编码蛋白口袋"""
        return self.pocket_encoder(atom_features, positions, mask)
    
    def generate_step(self, current_features, current_positions, 
                     pocket_condition, num_new_atoms: int = 1):
        """
        单步生成
        
        Args:
            current_features: 当前原子特征
            current_positions: 当前原子位置
            pocket_condition: 口袋条件
            num_new_atoms: 新原子数量
            
        Returns:
            (新原子特征, 新原子位置)
        """
        batch_size = current_features.size(0)
        
        current_repr = current_features.mean(dim=1)
        
        combined = torch.cat([current_repr, pocket_condition], dim=-1)
        
        time_emb = torch.randn(batch_size, 1, device=current_features.device) * 0.1
        time_emb = self.time_mlp(time_emb)
        
        new_features_list = []
        new_positions_list = []
        
        for _ in range(num_new_atoms):
            atom_logits, positions = self.atom_decoder(combined, pocket_condition)
            
            new_features_list.append(atom_logits.unsqueeze(1))
            new_positions_list.append(positions.unsqueeze(1))
        
        new_features = torch.cat(new_features_list, dim=1)
        new_positions = torch.cat(new_positions_list, dim=1)
        
        return new_features, new_positions
    
    def forward(self, pocket_features, pocket_positions,
               target_atoms, target_positions, mask=None):
        """
        前向传播（训练）
        
        Args:
            pocket_features: 口袋原子特征
            pocket_positions: 口袋原子位置
            target_atoms: 目标分子原子
            target_positions: 目标分子位置
            mask: 掩码
            
        Returns:
            损失
        """
        pocket_condition = self.encode_pocket(pocket_features, pocket_positions, mask)
        
        pred_positions = []
        
        for t in range(target_atoms.size(1)):
            if t == 0:
                current_features = torch.zeros(
                    target_atoms.size(0), 1, target_atoms.size(2),
                    device=target_atoms.device
                )
                current_positions = torch.zeros(
                    target_atoms.size(0), 1, 3,
                    device=target_atoms.device
                )
            else:
                current_features = target_atoms[:, :t]
                current_positions = target_positions[:, :t]
            
            new_features, new_pos = self.generate_step(
                current_features, current_positions, pocket_condition, 1
            )
            
            pred_positions.append(new_pos)
        
        pred_positions = torch.cat(pred_positions, dim=1)
        
        loss = F.mse_loss(pred_positions, target_positions)
        
        return loss


class Pocket2MolGenerator:
    """
    Pocket2Mol风格的3D分子生成器
    """
    
    def __init__(self, hidden_dim: int = 256, device: str = 'cpu'):
        """
        初始化生成器
        
        Args:
            hidden_dim: 隐藏层维度
            device: 设备
        """
        self.device = device
        self.model = EquivariantDiffusion(hidden_dim).to(device)
        self.model.eval()
        
        self.atom_vocab = {
            6: 'C', 7: 'N', 8: 'O', 9: 'F', 
            15: 'P', 16: 'S', 17: 'Cl', 35: 'Br', 53: 'I'
        }
        
    def extract_pocket_info(self, pdb_path: str, 
                          pocket_center: Tuple[float, float, float],
                          radius: float = 10.0) -> Tuple[np.ndarray, np.ndarray]:
        """
        提取口袋信息
        
        Args:
            pdb_path: PDB文件路径
            pocket_center: 口袋中心
            radius: 半径
            
        Returns:
            (原子特征, 原子位置)
        """
        mol = Chem.MolFromPDBFile(pdb_path)
        
        if mol is None:
            raise ValueError(f"Could not load PDB: {pdb_path}")
        
        conf = mol.GetConformer()
        center = np.array(pocket_center)
        
        atom_features = []
        positions = []
        
        for atom in mol.GetAtoms():
            pos = conf.GetAtomPosition(atom.GetIdx())
            pos_array = np.array([pos.x, pos.y, pos.z])
            
            dist = np.linalg.norm(pos_array - center)
            
            if dist < radius:
                features = np.zeros(27, dtype=np.float32)
                features[atom.GetAtomicNum()] = 1.0
                features[atom.GetDegree()] = 1.0
                features[9 + atom.GetTotalNumHs()] = 1.0
                features[13 + int(atom.GetHybridization())] = 1.0
                features[18 + int(atom.GetIsAromatic())] = 1.0
                features[20 + int(atom.IsInRing())] = 1.0
                
                atom_features.append(features)
                positions.append(pos_array)
        
        return np.array(atom_features), np.array(positions)
    
    def generate(self, pdb_path: str, 
                pocket_center: Tuple[float, float, float],
                max_atoms: int = 50,
                num_samples: int = 1) -> List[Chem.Mol]:
        """
        生成3D分子
        
        Args:
            pdb_path: 蛋白PDB文件
            pocket_center: 口袋中心
            max_atoms: 最大原子数
            num_samples: 生成数量
            
        Returns:
            生成的分子列表
        """
        atom_features, positions = self.extract_pocket_info(
            pdb_path, pocket_center
        )
        
        atom_features_tensor = torch.tensor(atom_features).unsqueeze(0).to(self.device)
        positions_tensor = torch.tensor(positions).unsqueeze(0).to(self.device)
        
        pocket_condition = self.model.encode_pocket(
            atom_features_tensor, positions_tensor
        )
        
        generated_mols = []
        
        for _ in range(num_samples):
            current_features = []
            current_positions = []
            
            for i in range(max_atoms):
                if current_features:
                    current_features_tensor = torch.tensor(
                        current_features, dtype=torch.float32
                    ).unsqueeze(0).to(self.device)
                    current_positions_tensor = torch.tensor(
                        current_positions, dtype=torch.float32
                    ).unsqueeze(0).to(self.device)
                else:
                    current_features_tensor = torch.zeros(1, 0, 27).to(self.device)
                    current_positions_tensor = torch.zeros(1, 0, 3).to(self.device)
                
                with torch.no_grad():
                    new_features, new_positions = self.model.generate_step(
                        current_features_tensor,
                        current_positions_tensor,
                        pocket_condition,
                        1
                    )
                
                atom_probs = F.softmax(new_features.squeeze(1), dim=-1)
                atom_type = torch.argmax(atom_probs, dim=-1).item()
                
                new_pos = new_positions.squeeze(1).cpu().numpy()[0]
                
                if atom_type in self.atom_vocab:
                    current_features.append(new_features.squeeze(1).cpu().numpy()[0])
                    current_positions.append(new_pos)
            
            if current_positions:
                mol = self._build_mol(current_positions, current_features)
                if mol:
                    generated_mols.append(mol)
        
        return generated_mols
    
    def _build_mol(self, positions: List[np.ndarray], 
                  features: List[np.ndarray]) -> Optional[Chem.Mol]:
        """根据位置和特征构建分子"""
        mol = Chem.RWMol()
        
        for i, (pos, feat) in enumerate(zip(positions, features)):
            atom_type = np.argmax(feat[:20])
            atomic_num = [6, 7, 8, 9, 15, 16, 17, 35, 53].get(atom_type, 6)
            
            atom = Chem.Atom(atomic_num)
            mol.AddAtom(atom)
        
        conf = Chem.Conformer(len(positions))
        
        for i, pos in enumerate(positions):
            conf.SetAtomPosition(i, (float(pos[0]), float(pos[1]), float(pos[2])))
        
        mol.AddConformer(conf)
        
        try:
            mol = mol.GetMol()
            Chem.SanitizeMol(mol)
            return mol
        except:
            return None


class Simple3DGenerator:
    """
    简单的3D分子生成器（基于规则和几何约束）
    """
    
    def __init__(self):
        self.atom_types = ['C', 'N', 'O', 'S', 'F', 'Cl']
        
    def generate(self, pocket_center: Tuple[float, float, float],
                num_atoms: int = 20) -> Chem.Mol:
        """
        生成3D分子
        
        Args:
            pocket_center: 口袋中心
            num_atoms: 原子数量
            
        Returns:
            分子对象
        """
        mol = Chem.RWMol()
        
        center = np.array(pocket_center)
        
        atom_positions = []
        
        for i in range(num_atoms):
            angle = 2 * np.pi * i / num_atoms
            radius = 2.0 + np.random.rand() * 3.0
            
            x = center[0] + radius * np.cos(angle)
            y = center[1] + radius * np.sin(angle)
            z = center[2] + (np.random.rand() - 0.5) * 2.0
            
            atom_type = np.random.choice([6, 7, 8])
            atom = Chem.Atom(atom_type)
            mol.AddAtom(atom)
            
            atom_positions.append([x, y, z])
        
        conf = Chem.Conformer(num_atoms)
        
        for i, pos in enumerate(atom_positions):
            conf.SetAtomPosition(i, (pos[0], pos[1], pos[2]))
        
        mol.AddConformer(conf)
        
        try:
            mol = mol.GetMol()
            AllChem.MMFFOptimizeMolecule(mol)
            return mol
        except:
            return mol.GetMol()


def generate_3d_molecules(pdb_path: str,
                          pocket_center: Tuple[float, float, float],
                          num_molecules: int = 10,
                          max_atoms: int = 30) -> List[Chem.Mol]:
    """
    便捷函数：生成3D分子
    
    Args:
        pdb_path: 蛋白PDB文件
        pocket_center: 口袋中心
        num_molecules: 生成数量
        max_atoms: 最大原子数
        
    Returns:
        分子列表
    """
    try:
        generator = Pocket2MolGenerator()
        molecules = generator.generate(
            pdb_path, pocket_center, 
            max_atoms=max_atoms, 
            num_samples=num_molecules
        )
        
        if molecules:
            return molecules
        
    except Exception as e:
        print(f"Pocket2Mol generation failed: {e}")
    
    print("Falling back to simple generator...")
    simple_gen = Simple3DGenerator()
    
    molecules = []
    for _ in range(num_molecules):
        mol = simple_gen.generate(pocket_center, max_atoms)
        if mol:
            molecules.append(mol)
    
    return molecules


if __name__ == "__main__":
    print("Testing 3D Generator...")
    
    pocket_center = (0.0, 0.0, 0.0)
    
    print("Generating molecules...")
    mols = generate_3d_molecules(
        "protein.pdb",
        pocket_center,
        num_molecules=5,
        max_atoms=15
    )
    
    print(f"Generated {len(mols)} molecules")

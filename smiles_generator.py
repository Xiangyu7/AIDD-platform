"""
SMILES Generator Module
功能: 使用基于Transformer的语言模型生成新的SMILES字符串
"""

import os
import random
import numpy as np
import torch
import torch.nn as nn
from typing import List, Optional, Dict
from collections import Counter

try:
    from rdkit import Chem
    from rdkit.Chem import AllChem, Descriptors
    from rdkit import RDLogger
    RDLogger.DisableLog('rdApp.*')
except ImportError:
    raise ImportError("RDKit is required")

try:
    from transformers import (
        GPT2LMHeadModel, GPT2Tokenizer, GPT2Config,
        Trainer, TrainingArguments, pipeline,
        set_seed
    )
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    print("Warning: Transformers not available. Using rule-based generation.")


class SMILESVocabulary:
    """SMILES词汇表类"""
    
    def __init__(self):
        self.token_to_idx = {}
        self.idx_to_token = {}
        self._build_vocabulary()
    
    def _build_vocabulary(self):
        """构建基础SMILES词汇表"""
        tokens = [
            'C', 'N', 'O', 'S', 'P', 'F', 'Cl', 'Br', 'I',
            'c', 'n', 'o', 's', 'p',
            '(', ')', '[', ']', '=', '#', '@', '+', '-',
            '1', '2', '3', '4', '5', '6', '7', '8', '9', '0',
            'H', 'h', 'X', 'Y', 'Z',
            ' ', '<unk>', '<pad>', '<bos>', '<eos>'
        ]
        
        for idx, token in enumerate(tokens):
            self.token_to_idx[token] = idx
            self.idx_to_token[idx] = token
        
        self.special_tokens = {'<unk>': 0, '<pad>': 1, '<bos>': 2, '<eos>': 3}
    
    def encode(self, smiles: str) -> List[int]:
        """编码SMILES为token索引"""
        tokens = self._tokenize(smiles)
        return [self.token_to_idx.get(t, 0) for t in tokens]
    
    def decode(self, indices: List[int]) -> str:
        """解码token索引为SMILES"""
        tokens = [self.idx_to_token.get(i, '<unk>') for i in indices]
        return ''.join(t for t in tokens if t not in ['<bos>', '<eos>', '<pad>'])
    
    def _tokenize(self, smiles: str) -> List[str]:
        """简单分词"""
        tokens = []
        i = 0
        while i < len(smiles):
            if i + 1 < len(smiles) and smiles[i:i+2] in ['Cl', 'Br']:
                tokens.append(smiles[i:i+2])
                i += 2
            else:
                tokens.append(smiles[i])
                i += 1
        return tokens
    
    def __len__(self):
        return len(self.token_to_idx)


class SMILESGenerator:
    """SMILES生成器类"""
    
    def __init__(self, model_name: str = None, model_path: str = None, 
                 device: str = 'cpu', seed: int = 42):
        """
        初始化生成器
        
        Args:
            model_name: Hugging Face模型名称
            model_path: 本地模型路径
            device: 设备
            seed: 随机种子
        """
        self.device = device
        self.seed = seed
        self.vocab = SMILESVocabulary()
        
        self.model = None
        self.tokenizer = None
        self.pipeline = None
        
        if model_path and os.path.exists(model_path):
            self._load_local_model(model_path)
        elif model_name and TRANSFORMERS_AVAILABLE:
            self._load_pretrained_model(model_name)
        else:
            print("No model provided. Using rule-based generation.")
            self.generator_type = 'rule_based'
    
    def _load_pretrained_model(self, model_name: str):
        """加载预训练模型"""
        try:
            self.pipeline = pipeline(
                'text-generation',
                model=model_name,
                device=0 if self.device == 'cuda' else -1
            )
            self.generator_type = 'transformer'
            print(f"Loaded pretrained model: {model_name}")
        except Exception as e:
            print(f"Error loading model: {e}")
            self.generator_type = 'rule_based'
    
    def _load_local_model(self, model_path: str):
        """加载本地模型"""
        try:
            self.tokenizer = GPT2Tokenizer.from_pretrained(model_path)
            self.model = GPT2LMHeadModel.from_pretrained(model_path)
            self.model.to(self.device)
            self.model.eval()
            self.generator_type = 'local'
            print(f"Loaded local model from: {model_path}")
        except Exception as e:
            print(f"Error loading local model: {e}")
            self.generator_type = 'rule_based'
    
    def generate(self, num_samples: int = 10, 
                prompt: str = "",
                max_length: int = 100,
                temperature: float = 1.0,
                top_k: int = 50,
                top_p: float = 0.95,
                valid_only: bool = True) -> List[str]:
        """
        生成SMILES字符串
        
        Args:
            num_samples: 生成数量
            prompt: 提示SMILES（可选）
            max_length: 最大长度
            temperature: 温度参数
            top_k: top-k采样
            top_p: nucleus采样
            valid_only: 只返回有效的SMILES
            
        Returns:
            生成的SMILES列表
        """
        if self.generator_type == 'rule_based':
            return self._rule_based_generation(num_samples)
        
        elif self.generator_type == 'transformer' and self.pipeline:
            return self._transformer_generation(
                num_samples, prompt, max_length, 
                temperature, top_k, top_p, valid_only
            )
        
        elif self.generator_type == 'local' and self.model:
            return self._local_generation(
                num_samples, prompt, max_length,
                temperature, top_k, top_p, valid_only
            )
        
        return []
    
    def _transformer_generation(self, num_samples: int, prompt: str,
                               max_length: int, temperature: float,
                               top_k: int, top_p: float, 
                               valid_only: bool) -> List[str]:
        """使用Hugging Face pipeline生成"""
        results = []
        
        for _ in range(num_samples):
            try:
                outputs = self.pipeline(
                    prompt if prompt else "C",
                    max_length=max_length,
                    temperature=temperature,
                    top_k=top_k,
                    top_p=top_p,
                    do_sample=True,
                    num_return_sequences=1
                )
                
                generated = outputs[0]['generated_text']
                
                if valid_only:
                    mol = Chem.MolFromSmiles(generated)
                    if mol is not None:
                        canonical = Chem.MolToSmiles(mol)
                        results.append(canonical)
                else:
                    results.append(generated)
                    
            except Exception as e:
                continue
        
        return results
    
    def _local_generation(self, num_samples: int, prompt: str,
                          max_length: int, temperature: float,
                          top_k: int, top_p: float,
                          valid_only: bool) -> List[str]:
        """使用本地模型生成"""
        results = []
        
        input_ids = self.tokenizer.encode(
            prompt if prompt else "<bos>", 
            return_tensors='pt'
        ).to(self.device)
        
        for _ in range(num_samples):
            try:
                with torch.no_grad():
                    outputs = self.model.generate(
                        input_ids,
                        max_length=max_length,
                        temperature=temperature,
                        top_k=top_k,
                        top_p=top_p,
                        do_sample=True,
                        pad_token_id=self.tokenizer.pad_token_id,
                        eos_token_id=self.tokenizer.eos_token_id
                    )
                
                generated = self.tokenizer.decode(outputs[0])
                smiles = generated.replace("<bos>", "").replace("<eos>", "")
                
                if valid_only:
                    mol = Chem.MolFromSmiles(smiles)
                    if mol is not None:
                        canonical = Chem.MolToSmiles(mol)
                        results.append(canonical)
                else:
                    results.append(smiles)
                    
            except Exception as e:
                continue
        
        return results
    
    def _rule_based_generation(self, num_samples: int) -> List[str]:
        """基于规则的SMILES生成（备选方案）"""
        results = []
        
        templates = [
            "c1ccccc1",
            "CC(C)C",
            "c1ccncc1",
            "CC(=O)O",
            "CCN",
            "CCO",
            "CC(C)CC",
            "c1ccc(N)cc1",
            "c1ccc(O)cc1",
            "CC(=O)N"
        ]
        
        fragments = [
            "C", "CC", "CCC", "C(C)C", "c1ccccc1", 
            "c1ccncc1", "N", "O", "S", "F", "Cl"
        ]
        
        for _ in range(num_samples):
            template = random.choice(templates)
            
            num_modifications = random.randint(0, 3)
            for _ in range(num_modifications):
                frag = random.choice(fragments)
                if random.random() > 0.5:
                    template = frag + template
                else:
                    template = template + frag
            
            try:
                mol = Chem.MolFromSmiles(template)
                if mol is not None:
                    canonical = Chem.MolToSmiles(mol)
                    results.append(canonical)
            except:
                continue
        
        return results
    
    def fine_tune(self, training_smiles_list: List[str],
                  output_dir: str,
                  epochs: int = 3,
                  batch_size: int = 8,
                  learning_rate: float = 5e-5):
        """
        微调模型
        
        Args:
            training_smiles_list: 训练SMILES列表
            output_dir: 输出目录
            epochs: 训练轮数
            batch_size: 批次大小
            learning_rate: 学习率
        """
        if not TRANSFORMERS_AVAILABLE:
            print("Transformers library required for fine-tuning")
            return
        
        print(f"Fine-tuning on {len(training_smiles_list)} molecules...")
        
        encodings = self.tokenizer(
            training_smiles_list,
            truncation=True,
            padding=True,
            max_length=128,
            return_tensors='pt'
        )
        
        class SMILESTextDataset(torch.utils.data.Dataset):
            def __init__(self, encodings):
                self.encodings = encodings
            
            def __getitem__(self, idx):
                return {key: val[idx] for key, val in self.encodings.items()}
            
            def __len__(self):
                return len(self.encodings['input_ids'])
        
        dataset = SMILESTextDataset(encodings)
        
        training_args = TrainingArguments(
            output_dir=output_dir,
            num_train_epochs=epochs,
            per_device_train_batch_size=batch_size,
            learning_rate=learning_rate,
            save_steps=100,
            save_total_limit=2,
            logging_steps=50,
            logging_dir=f"{output_dir}/logs"
        )
        
        trainer = Trainer(
            model=self.model,
            args=training_args,
            train_dataset=dataset
        )
        
        trainer.train()
        self.model.save_pretrained(output_dir)
        self.tokenizer.save_pretrained(output_dir)
        
        print(f"Model saved to {output_dir}")


class SMILESGeneratorWrapper:
    """SMILES生成器包装类"""
    
    def __init__(self, model_name: str = None):
        """
        初始化包装类
        
        Args:
            model_name: 模型名称
        """
        if model_name is None:
            model_name = "seyonec/ChemBERTa-zinc-base-v1"
        
        self.generator = SMILESGenerator(model_name=model_name)
    
    def generate(self, num_samples: int = 100, prompt: str = "") -> List[str]:
        """
        生成SMILES
        
        Args:
            num_samples: 生成数量
            prompt: 提示
            
        Returns:
            SMILES列表
        """
        return self.generator.generate(
            num_samples=num_samples,
            prompt=prompt,
            valid_only=True
        )
    
    def generate_diverse(self, num_samples: int = 100) -> List[str]:
        """生成多样化的SMILES"""
        results = []
        
        prompts = ["C", "c1", "CC", "N", "O", "S", "F", "Cl"]
        
        samples_per_prompt = num_samples // len(prompts)
        
        for prompt in prompts:
            generated = self.generator.generate(
                num_samples=samples_per_prompt,
                prompt=prompt,
                valid_only=True
            )
            results.extend(generated)
        
        return results
    
    def validate_smiles(self, smiles: str) -> bool:
        """验证SMILES是否有效"""
        try:
            mol = Chem.MolFromSmiles(smiles)
            return mol is not None
        except:
            return False
    
    def canonicalize(self, smiles: str) -> Optional[str]:
        """标准化SMILES"""
        try:
            mol = Chem.MolFromSmiles(smiles)
            if mol:
                return Chem.MolToSmiles(mol)
        except:
            pass
        return None


def generate(num_samples: int = 100, prompt: str = "") -> List[str]:
    """
    便捷函数：生成SMILES
    
    Args:
        num_samples: 生成数量
        prompt: 提示
        
    Returns:
        SMILES列表
    """
    wrapper = SMILESGeneratorWrapper()
    return wrapper.generate(num_samples, prompt)


def generate_diverse(num_samples: int = 100) -> List[str]:
    """
    便捷函数：生成多样化SMILES
    
    Args:
        num_samples: 生成数量
        
    Returns:
        SMILES列表
    """
    wrapper = SMILESGeneratorWrapper()
    return wrapper.generate_diverse(num_samples)


def smiles_to_mol(smiles: str) -> Optional[Chem.Mol]:
    """
    将SMILES转换为分子对象
    
    Args:
        smiles: SMILES字符串
        
    Returns:
        分子对象或None
    """
    try:
        mol = Chem.MolFromSmiles(smiles)
        return mol
    except:
        return None


if __name__ == "__main__":
    print("Testing SMILES generator...")
    
    wrapper = SMILESGeneratorWrapper()
    
    print("\nGenerating 10 diverse SMILES...")
    smiles_list = wrapper.generate_diverse(10)
    
    for i, smiles in enumerate(smiles_list):
        print(f"{i+1}. {smiles}")

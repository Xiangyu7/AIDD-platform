# AIDD-Advanced: AI驱动药物发现平台

<div align="center">

![Version](https://img.shields.io/badge/version-2.0.0-blue.svg)
![Python](https://img.shields.io/badge/Python-3.9%2B-green.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-teal.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

**从基因序列到候选药物的端到端智能药物设计平台**

[功能特性](#功能特性) • [快速开始](#快速开始) • [系统架构](#系统架构) • [API文档](#api文档)

</div>

---

## 📋 目录

- [项目概述](#项目概述)
- [功能特性](#功能特性)
- [系统架构](#系统架构)
- [技术栈](#技术栈)
- [快速开始](#快速开始)
- [核心模块](#核心模块)
- [API文档](#api文档)
- [支持的基因与药物](#支持的基因与药物)
- [部署指南](#部署指南)
- [常见问题](#常见问题)

---

## 🎯 项目概述

**AIDD-Advanced** 是一个基于人工智能的药物发现平台，实现了从"基因型-药物结构"端到端的定制化药物设计流程。该平台整合了多种先进的AI模型和生物计算工具，支持精准医疗场景下的个性化药物设计。

### 核心工作流程

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   基因输入   │ ──▶ │  蛋白结构   │ ──▶ │  药物生成   │ ──▶ │  候选输出   │
│ (EGFR/KRAS) │     │ (AlphaFold) │     │  (Diffusion)│     │  (Top-10)   │
└─────────────┘     └─────────────┘     └─────────────┘     └─────────────┘
```

### 应用场景

| 场景 | 描述 |
|------|------|
| **精准医疗** | 根据患者基因突变设计个性化药物 |
| **耐药性研究** | 分析耐药突变并设计新药 |
| **新药发现** | 针对新靶点进行从头药物设计 |
| **药物优化** | 改进现有药物的ADMET性质 |

---

## ✨ 功能特性

### 🧬 基因分析模块
- **AlphaGenome集成**: DNA序列功能预测、致病区域识别
- **UniProt/Ensembl API**: 实时获取基因和蛋白质信息
- **突变分析**: 支持已知致病突变和新突变预测

### 🧪 蛋白质结构模块
- **AlphaFold DB**: 从数据库获取高精度蛋白质结构
- **本地AlphaFold3**: 通过WSL调用本地预测突变蛋白结构
- **结合位点预测**: 自动识别药物结合口袋

### 💊 药物生成模块
- **Diffusion模型**: 基于去噪扩散概率模型的分子生成
- **SMILES Transformer**: 基于Transformer的分子序列生成
- **规则引擎**: 生物电子等排体替换、R-基团扫描、片段生长

### 📊 评估预测模块
- **Schrodinger Glide**: 工业级分子对接 (需授权)
- **AutoDock Vina**: 开源分子对接
- **ADMET预测**: 完整的药物性质计算
  - Lipinski五规则
  - QED类药性
  - PAINS/毒性基团检测
  - hERG心脏毒性风险
  - CYP酶抑制风险

### 🔄 迭代优化模块
- **遗传算法**: 多目标优化
- **多维度评分**: 亲和力、ADMET、合成可及性综合评估
- **自动迭代**: 持续优化直到满足目标

---

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────────────────┐
│                           前端层 (React)                             │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐  │
│  │ Dashboard │ │ Workflow │ │ Results  │ │Visualization│ │ Config │  │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └──────────┘  │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        API网关层 (FastAPI)                           │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │                    service_main.py (:8004)                    │  │
│  └──────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                          微服务层                                    │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌────────────┐       │
│  │AlphaGenome │ │ AlphaFold  │ │ DrugEngine │ │ Precision  │       │
│  │  Service   │ │  Service   │ │  Service   │ │  Medicine  │       │
│  └────────────┘ └────────────┘ └────────────┘ └────────────┘       │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌────────────┐       │
│  │Schrodinger │ │   VINA     │ │   ADMET    │ │Orchestration│      │
│  │  Service   │ │  Predictor │ │ Predictor  │ │  Service   │       │
│  └────────────┘ └────────────┘ └────────────┘ └────────────┘       │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                          核心计算层                                  │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌────────────┐       │
│  │ Diffusion  │ │   SMILES   │ │  Iterative │ │   RDKit    │       │
│  │ Generator  │ │ Generator  │ │ Optimizer  │ │  Computing │       │
│  └────────────┘ └────────────┘ └────────────┘ └────────────┘       │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        外部服务/数据源                               │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌────────────┐       │
│  │AlphaFold DB│ │  UniProt   │ │  Ensembl   │ │ Schrodinger│       │
│  │    API     │ │    API     │ │    API     │ │   Suite    │       │
│  └────────────┘ └────────────┘ └────────────┘ └────────────┘       │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 🛠️ 技术栈

### 后端技术

| 类别 | 技术 | 版本 | 用途 |
|------|------|------|------|
| Web框架 | FastAPI | 0.100+ | REST API服务 |
| ASGI服务器 | Uvicorn | 0.23+ | 异步服务 |
| 分子计算 | RDKit | 2023.x | 分子处理、描述符计算 |
| 深度学习 | PyTorch | 2.0+ | Diffusion模型、神经网络 |
| 图神经网络 | PyTorch Geometric | 2.3+ | 分子图神经网络 |
| 分子对接 | AutoDock Vina | 1.2+ | 开源分子对接 |
| 商业软件 | Schrodinger | 2023-x | Glide对接、QikProp ADMET |

### 前端技术

| 类别 | 技术 | 版本 |
|------|------|------|
| 框架 | React | 18.x |
| 构建工具 | Vite | 4.x |
| UI库 | Ant Design | 5.x |
| 路由 | React Router | 6.x |
| HTTP客户端 | Axios | 1.x |
| 语言 | TypeScript | 5.x |

### 部署技术

| 类别 | 技术 |
|------|------|
| 容器化 | Docker, Docker Compose |
| 反向代理 | Nginx |
| 监控 | Prometheus, Grafana |
| 内网穿透 | Natapp |

---

## 🚀 快速开始

### 环境要求

- Python 3.9+
- Node.js 18+ (前端开发)
- RDKit
- PyTorch 2.0+
- Schrodinger Suite (可选，用于Glide对接)

### 安装步骤

```bash
# 1. 克隆项目
git clone https://github.com/your-repo/AIDD-advanced.git
cd AIDD-advanced

# 2. 创建虚拟环境
conda create -n aidd python=3.9
conda activate aidd

# 3. 安装依赖
pip install -r services/requirements.txt

# 4. 安装RDKit
conda install -c conda-forge rdkit

# 5. 启动服务
python services/service_main.py
```

### 访问服务

- **Web界面**: http://localhost:8004
- **API文档**: http://localhost:8004/docs
- **健康检查**: http://localhost:8004/health

---

## 📦 核心模块

### 分子生成模块

#### DiffusionMoleculeGenerator
基于去噪扩散概率模型(DDPM)的分子生成器，支持：
- 从头生成分子
- 基于参考分子生成
- 基于口袋约束生成
- 生物电子等排体替换

```python
from diffusion_generator import DiffusionMoleculeGenerator

generator = DiffusionMoleculeGenerator()
molecules = generator.generate(num_samples=10)
```

#### SMILESGenerator
基于Transformer的SMILES序列生成器：

```python
from smiles_generator import SMILESGenerator

generator = SMILESGenerator(model_path="path/to/model")
smiles_list = generator.generate(seed_smiles="CCO", num_samples=10)
```

### 评估预测模块

#### ADMETPredictor
完整的药物性质预测：

```python
from admet_predictor import ADMETPredictor

predictor = ADMETPredictor()
result = predictor.predict("CC(=O)Oc1ccccc1C(=O)O")  # Aspirin
# 返回: MW, LogP, QED, Lipinski, 毒性风险等
```

#### VinaAffinityPredictor
分子对接与亲和力预测：

```python
from vina_affinity_predictor import VinaAffinityPredictor

predictor = VinaAffinityPredictor()
score = predictor.predict(protein_pdb, ligand_sdf)
```

### 迭代优化模块

```python
from iterative_optimizer import IterativeOptimizer

optimizer = IterativeOptimizer(
    evaluator=evaluator,
    mutation_operators=["add_group", "remove_group", "halogen_swap"]
)
best_molecules = optimizer.optimize(seed_smiles, iterations=10)
```

---

## 📚 API文档

### 核心端点

#### 精准医疗分析

```http
POST /precision_medicine/analyze
Content-Type: application/json

{
  "gene_name": "EGFR",
  "mutation": "T790M",
  "seed_drug": "Gefitinib"
}
```

#### 完整流程

```http
POST /orchestration/full_pipeline
Content-Type: application/json

{
  "gene_name": "KRAS",
  "dna_sequence": "ATG...",
  "num_candidates": 10
}
```

#### 分子对接

```http
POST /schrodinger/dock
Content-Type: application/json

{
  "protein_pdb": "...",
  "ligand_smiles": "CCO",
  "grid_size": [20, 20, 20]
}
```

### 响应示例

```json
{
  "job_id": "uuid-xxx",
  "status": "completed",
  "results": {
    "candidates": [
      {
        "smiles": "CCO...",
        "docking_score": -8.5,
        "qed": 0.85,
        "admet": {...}
      }
    ]
  }
}
```

---

## 🧪 支持的基因与药物

### 支持的基因

| 基因 | UniProt ID | 描述 | 关联疾病 |
|------|------------|------|----------|
| EGFR | P00533 | 表皮生长因子受体 | 肺癌、胶质母细胞瘤 |
| KRAS | P01116 | GTPase KRas | 胰腺癌、结直肠癌 |
| ALK | Q9UMX5 | 间变性淋巴瘤激酶 | 非小细胞肺癌 |
| BRAF | P15056 | 丝氨酸/苏氨酸激酶B-raf | 黑色素瘤 |
| TP53 | P04637 | 肿瘤蛋白p53 | 多种癌症 |
| BRCA1 | P38398 | 乳腺癌易感蛋白1 | 乳腺癌、卵巢癌 |
| MET | P08581 | 肝细胞生长因子受体 | 肺癌、肝癌 |
| ROS1 | P08922 | 原癌基因酪氨酸激酶 | 非小细胞肺癌 |
| RET | P07949 | 酪氨酸激酶受体Ret | 甲状腺髓样癌 |
| HER2 | P04626 | 人表皮生长因子受体2 | 乳腺癌、胃癌 |

### 种子药物库

| 基因 | 药物 | 适应症 |
|------|------|--------|
| EGFR | Osimertinib, Gefitinib, Erlotinib | 非小细胞肺癌 |
| KRAS | Sotorasib, Adagrasib | 肺癌、结直肠癌 |
| ALK | Alectinib, Crizotinib | 非小细胞肺癌 |
| BRAF | Vemurafenib, Dabrafenib | 黑色素瘤 |
| HER2 | Trastuzumab, Lapatinib | 乳腺癌 |

---

## 🐳 部署指南

### Docker部署

```bash
# 构建镜像
docker-compose build

# 启动服务
docker-compose up -d

# 查看日志
docker-compose logs -f
```

### 手动部署

```bash
# 1. 启动后端服务
python services/service_main.py

# 2. 构建前端
cd webapp
npm install
npm run build

# 3. 配置Nginx
# 将webapp/dist目录配置到Nginx
```

---

## ❓ 常见问题

### Q: Schrodinger Glide无法使用？
A: 确保Schrodinger软件已正确安装并授权，jserver服务正在运行：
```bash
jserver -start
```

### Q: AlphaFold本地预测失败？
A: 检查WSL中AlphaFold是否正确配置：
```bash
wsl -d Ubuntu -- python3 /path/to/alphafold/run_alphafold.py
```

### Q: 分子生成质量不佳？
A: 尝试调整参数：
- 增加生成数量 `num_samples`
- 调整迭代次数 `iterations`
- 使用不同的种子药物

### Q: 对接评分为N/A？
A: 检查：
- 蛋白质结构是否有效
- 配体SMILES是否正确
- Glide/VINA是否正确安装

---

## 📄 许可证

本项目采用 MIT 许可证。详见 [LICENSE](LICENSE) 文件。

---

## 🤝 贡献指南

欢迎提交Issue和Pull Request！

1. Fork本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建Pull Request

---

## 📧 联系方式

- 项目主页: https://github.com/your-repo/AIDD-advanced
- 问题反馈: https://github.com/your-repo/AIDD-advanced/issues

---

<div align="center">

**Made with ❤️ by AIDD Team**

</div>

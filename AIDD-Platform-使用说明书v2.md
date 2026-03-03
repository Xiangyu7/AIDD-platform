# AIDD智能药物发现平台 - 基因驱动增强版 v2.0

## 项目概述

AIDD (AI-Driven Drug Discovery) 平台是一个基于AI的药物分子生成与优化系统。结合了AlphaFold蛋白质结构预测功能，可实现从基因/蛋白质序列到药物分子的完整流程。

---

## 系统架构

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        AIDD 智能药物发现平台 v2.0                       │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ╔═══════════════════════════════════════════════════════════════════╗ │
│  ║                      三种工作模式                                  ║ │
│  ╠═══════════════════════════════════════════════════════════════════╣ │
│  ║  ① 传统模式        ② 基因驱动模式        ③ 精准医疗模式          ║ │
│  ║  PDB文件 ──────► 基因/UniProt ──────► 患者VCF ─────────►         ║ │
│  ║  分子生成        AlphaFold结构预测     突变分析+靶向药物           ║ │
│  ╚═══════════════════════════════════════════════════════════════════╝ │
│                                                                          │
│  ┌───────────────────────────────────────────────────────────────────┐ │
│  │                      API服务层 (port 8004)                        │ │
│  │  /pipeline/* - 分子生成流程    /structure/* - 蛋白结构获取       │ │
│  │  /chembl/* - 靶点数据        /genomics/* - 基因组分析           │ │
│  └───────────────────────────────────────────────────────────────────┘ │
│                                                                          │
└────────────────────────────────────────────────────────────────────────────┘
```

---

## 功能特性

### 1. 蛋白质结构获取
- **RCSB PDB**: 直接从PDB数据库获取已知结构
- **AlphaFold**: 从EBI获取预测结构 (支持20万+蛋白)
- **基因名查询**: 输入基因名自动获取结构

### 2. 分子生成
- Diffusion扩散模型生成
- 基于参考配体的引导生成
- 多目标优化 (亲和力、类药性、毒性)

### 3. ADMET评估
- 完整的药代动力学预测
- 毒性风险评估
- 类药性评估

### 4. 基因组分析
- 突变影响预测
- 药物靶点相关性分析

---

## 快速开始

### 启动服务

```bash
# Windows端
set PATH=D:\Anaconda;D:\Anaconda\Scripts;D:\Anaconda\Library\bin;%PATH%
D:\Anaconda\python.exe G:\AIDD-advanced\services\service_orchestration.py
```

服务地址: **http://localhost:8004**

---

## API接口

### 蛋白质结构

| 接口 | 方法 | 说明 |
|------|------|------|
| `/structure/get` | POST | 获取结构 (PDB/UniProt/基因名) |
| `/structure/pdb/{id}` | GET | 通过PDB ID获取 |
| `/structure/alphafold/{uniprot}` | GET | 通过UniProt获取 |
| `/structure/gene/{name}` | GET | 通过基因名获取 |
| `/structure/common_targets` | GET | 常用靶点列表 |

### 分子生成

| 接口 | 方法 | 说明 |
|------|------|------|
| `/pipeline/run` | POST | 启动分子生成 |
| `/pipeline/status/{job_id}` | GET | 查询状态 |
| `/pipeline/jobs` | GET | 任务列表 |

### 基因组分析

| 接口 | 方法 | 说明 |
|------|------|------|
| `/genomics/analyze` | POST | 突变影响分析 |

---

## 使用示例

### 示例1: 获取EGFR蛋白结构

```bash
curl http://localhost:8004/structure/gene/EGFR
```

返回:
```json
{
  "status": "success",
  "uniprot_id": "P00533",
  "gene_name": "EGFR",
  "pdb_content": "...",
  "source": "alphafold"
}
```

### 示例2: 启动分子生成

```bash
curl -X POST http://localhost:8004/pipeline/run \
  -H "Content-Type: application/json" \
  -d '{"reference_ligand_smiles": "CCOC1=CC=C(C=C1)C(=O)OCC=2C3=C(NC2)C=NC=C3", "config": {"num_samples": 50}}'
```

### 示例3: 基因组分析

```bash
curl -X POST http://localhost:8004/genomics/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "gene_name": "EGFR",
    "mutations": [
      {"position": 858, "wild_type": "L", "mutant": "R"}
    ]
  }'
```

---

## 常用药物靶点

| 靶点 | UniProt | 描述 |
|------|---------|------|
| EGFR | P00533 | 表皮生长因子受体 |
| KRAS | P01116 | KRAS原癌基因 |
| TP53 | P04637 | 肿瘤抑制因子 |
| BRCA1 | P38398 | 乳腺癌易感基因 |
| ALK | Q9UMX5 | 间变性淋巴瘤激酶 |
| BRAF | P15056 | B-Raf原癌基因 |
| VEGFR2 | P35968 | 血管内皮生长因子受体 |

---

## 项目结构

```
AIDD-advanced/
├── services/
│   ├── service_orchestration.py   # 主服务 (含所有API)
│   ├── service_structure.py        # 蛋白质结构服务
│   ├── service_genomics.py       # 基因组分析服务
│   └── ...
├── diffusion_generator.py          # Diffusion分子生成
├── vina_affinity_predictor.py     # 对接预测
├── main_pipeline.py               # 主流程
├── webapp/                       # 前端界面
└── 启动服务.bat                   # 启动脚本
```

---

## 依赖

### Windows端 (D:\Anaconda)
- Python 3.9+
- rdkit, fastapi, uvicorn
- transformers, pydantic

### WSL2端 (可选)
- AlphaFold 3 (用于本地预测)
- Docker (可选)

---

## 技术亮点

1. **AlphaFold集成**: 直接从EBI获取蛋白结构，无需本地部署
2. **Diffusion模型**: 先进的分子生成技术
3. **多目标优化**: 同时优化亲和力、类药性、毒性
4. **完整ADMET**: 工业级药物属性预测

---

## 下一步

1. ✅ 蛋白质结构获取 (AlphaFold/RCSB PDB)
2. ✅ 分子生成 (Diffusion模型)
3. ✅ ADMET评估
4. ⏳ 更多靶点模型
5. ⏳ 临床数据集成

---

## 联系方式

有问题请查看代码或提交Issue。

---

*最后更新: 2026-02-27*
*版本: 2.0*

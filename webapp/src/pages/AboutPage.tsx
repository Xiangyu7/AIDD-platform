import { Card, Typography, Space, Tag, Divider, Row, Col, Alert, Steps, Timeline, Button, Collapse, Badge } from 'antd'
import { RocketOutlined, ExperimentOutlined, SafetyCertificateOutlined, ApiOutlined, CloudUploadOutlined, DownloadOutlined, SearchOutlined, TeamOutlined, BulbOutlined, SettingOutlined, CheckCircleOutlined, WarningOutlined, TrophyOutlined, ArrowRightOutlined } from '@ant-design/icons'

const { Title, Paragraph, Text } = Typography

const AboutPage = () => {
  return (
    <div style={{ padding: '24px', maxWidth: '1400px', margin: '0 auto' }}>
      <Alert
        message="🏭 工业级AIDD智能药物发现平台 - 完整工作流程"
        description="本平台基于人工智能技术，结合药物化学知识，提供从靶点定义到候选分子筛选的完整药物发现流程。遵循工业级标准，确保分子可合成性和成药性。"
        type="success"
        showIcon
        style={{ marginBottom: '24px' }}
      />

      <Card title="📋 第一步：定义任务与成功标准" style={{ marginBottom: '16px' }} bordered={false}>
        <Row gutter={[16, 16]}>
          <Col xs={24} md={8}>
            <div style={{ textAlign: 'center', padding: '20px', background: '#f0f5ff', borderRadius: '8px' }}>
              <Tag color="blue" style={{ marginBottom: '12px' }}>机制选择</Tag>
              <Title level={5}>靶点/机制定义</Title>
              <Paragraph style={{ fontSize: '13px' }}>
                选择药物类型：激动剂(Agonist) / 拮抗剂(Antagonist) / 降解剂(PROTAC) / 共价抑制剂
              </Paragraph>
            </div>
          </Col>
          <Col xs={24} md={8}>
            <div style={{ textAlign: 'center', padding: '20px', background: '#f6ffed', borderRadius: '8px' }}>
              <Tag color="green" style={{ marginBottom: '12px' }}>成药约束</Tag>
              <Title level={5}>TPP (Target Product Profile)</Title>
              <Paragraph style={{ fontSize: '13px' }}>
                口服/注射？中枢/外周？暴露目标(AUC/Cmax)？
              </Paragraph>
            </div>
          </Col>
          <Col xs={24} md={8}>
            <div style={{ textAlign: 'center', padding: '20px', background: '#fff7e6', borderRadius: '8px' }}>
              <Tag color="orange" style={{ marginBottom: '12px' }}>优化指标</Tag>
              <Title level={5}>优化目标</Title>
              <Paragraph style={{ fontSize: '13px' }}>
                Potency: IC50/Kd | Selectivity: off-target | ADME | Safety: PAINS/毒性
              </Paragraph>
            </div>
          </Col>
        </Row>
        <Alert 
          message="⚠️ 重要提示" 
          description="在开始分子生成前，必须明确「要什么药」，否则模型会生成「看起来很强但不可用」的分子。" 
          type="warning" 
          showIcon 
          style={{ marginTop: '16px' }}
        />
      </Card>

      <Card title="🗄️ 第二步：数据底座" style={{ marginBottom: '16px' }} bordered={false}>
        <Row gutter={[16, 16]}>
          <Col xs={24} lg={12}>
            <Timeline
              items={[
                {
                  color: 'blue',
                  children: (
                    <>
                      <Text strong>靶点结构层 (PDB)</Text>
                      <br/>
                      <Text type="secondary" style={{ fontSize: '12px' }}>
                        PDB结构优先；缺失用AlphaFold/同源模建回退。需要：口袋定义、关键残基、构象集合(apo/holo)
                      </Text>
                    </>
                  ),
                },
                {
                  color: 'blue',
                  children: (
                    <>
                      <Text strong>活性数据层 (SAR)</Text>
                      <br/>
                      <Text type="secondary" style={{ fontSize: '12px' }}>
                        ChEMBL / BindingDB / 文献抽取。统一：单位、实验类型、物种、条件、可靠性
                      </Text>
                    </>
                  ),
                },
              ]}
            />
          </Col>
          <Col xs={24} lg={12}>
            <Timeline
              items={[
                {
                  color: 'green',
                  children: (
                    <>
                      <Text strong>化学空间层 (可合成库)</Text>
                      <br/>
                      <Text type="secondary" style={{ fontSize: '12px' }}>
                        Enamine REAL / ZINC / 内部库 + 反应规则库（用于可合成生成）
                      </Text>
                    </>
                  ),
                },
                {
                  color: 'green',
                  children: (
                    <>
                      <Text strong>ADMET/安全层</Text>
                      <br/>
                      <Text type="secondary" style={{ fontSize: '12px' }}>
                        公共数据 + 内部assay结果 → 建立可复用的「预测模型训练集」
                      </Text>
                    </>
                  ),
                },
              ]}
            />
          </Col>
        </Row>
      </Card>

      <Card title="⚙️ 第三步：设计引擎 (Design)" style={{ marginBottom: '16px' }} bordered={false}>
        <Steps
          direction="horizontal"
          current={3}
          items={[
            {
              title: '结构驱动 SBDD',
              description: '虚拟筛选(docking)+重评分 | 片段生长/链接 | 构象/诱导契合',
              icon: <ExperimentOutlined />,
            },
            {
              title: '配体驱动 LBDD',
              description: 'QSAR/GNN预测 | 相似性 + scaffold hopping',
              icon: <BulbOutlined />,
            },
            {
              title: '生成式设计',
              description: '分子生成(SMILES/graph diffusion) | 强约束：SA + 性质 + 毒性',
              icon: <RocketOutlined />,
            },
            {
              title: '多目标排序',
              description: '三路各出TopN → 统一排序',
              icon: <TrophyOutlined />,
            },
          ]}
        />
        <Divider />
        <Row gutter={[16, 16]} style={{ marginTop: '16px' }}>
          <Col xs={24} md={8}>
            <Card size="small" title="🔬 结构驱动 SBDD" style={{ height: '100%' }}>
              <ul style={{ paddingLeft: '20px', margin: 0 }}>
                <li><Text code>虚拟筛选</Text>：对接 + 重评分(ML score/MM-GBSA)</li>
                <li><Text code>片段生长</Text>：fragment-based grow/link</li>
                <li><Text code>构象适配</Text>：ensemble docking</li>
              </ul>
            </Card>
          </Col>
          <Col xs={24} md={8}>
            <Card size="small" title="💡 配体驱动 LBDD" style={{ height: '100%' }}>
              <ul style={{ paddingLeft: '20px', margin: 0 }}>
                <li><Text code>QSAR预测</Text>：活性预测</li>
                <li><Text code>GNN</Text>：图神经网络预测</li>
                <li><Text code>Scaffold Hopping</Text>：换骨架保活性</li>
              </ul>
            </Card>
          </Col>
          <Col xs={24} md={8}>
            <Card size="small" title="🧬 生成式设计" style={{ height: '100%' }}>
              <ul style={{ paddingLeft: '20px', margin: 0 }}>
                <li><Text code>Diffusion模型</Text>：SMILES生成</li>
                <li><Text code>SA Score</Text>：合成可行性</li>
                <li><Text code>性质约束</Text>：cLogP/PSA/RO5</li>
              </ul>
            </Card>
          </Col>
        </Row>
      </Card>

      <Card title="🔧 第四步：平台分子生成流程 (本系统实现)" style={{ marginBottom: '16px' }} bordered={false}>
        <Steps
          direction="vertical"
          current={6}
          items={[
            {
              title: '1. 输入准备',
              description: '上传蛋白质PDB文件(可选) + 参考配体SMILES/SDF(可选) + 口袋中心坐标(可选)',
            },
            {
              title: '2. 分子生成',
              description: 'Diffusion模型生成 → 失败时使用改进的fallback算法',
            },
            {
              title: '3. 参考配体改造',
              description: '基于参考配体进行：甲基化、乙基化、卤素替换、羟基化、氨基化等',
            },
            {
              title: '4. 分子对接',
              description: 'AutoDock Vina进行对接计算，预测结合亲和力(kcal/mol)',
            },
            {
              title: '5. ADMET评估',
              description: '完整ADMET属性计算：溶解度、渗透性、代谢稳定性、毒性、hERG风险等',
            },
            {
              title: '6. 门控过滤',
              description: 'PAINS过滤、类药性评估、合成可行性评分',
            },
            {
              title: '7. 迭代优化',
              description: '多轮优化迭代，基于目标亲和力、QED、毒性权重进行多目标优化',
            },
            {
              title: '8. 结果输出',
              description: 'SDF文件生成 + 单分子下载 + 可视化',
            },
          ]}
        />
      </Card>

      <Card title="🧪 第五步：Make - 合成可行性" style={{ marginBottom: '16px' }} bordered={false}>
        <Alert 
          message="工业级关键门控" 
          description="再强的生成分子，合成不了就是0分。本平台提供以下合成可行性评估：" 
          type="info" 
          showIcon 
        />
        <Row gutter={[16, 16]} style={{ marginTop: '16px' }}>
          <Col xs={24} md={8}>
            <Card size="small" style={{ textAlign: 'center' }}>
              <Badge count="🔬" offset={[10, 0]}>
                <Title level={4}>SA Score</Title>
              </Badge>
              <Paragraph>合成复杂度评分：步数、反应成功率、保护基风险</Paragraph>
            </Card>
          </Col>
          <Col xs={24} md={8}>
            <Card size="small" style={{ textAlign: 'center' }}>
              <Badge count="🧪" offset={[10, 0]}>
                <Title level={4}>反应规则匹配</Title>
              </Badge>
              <Paragraph>验证分子结构是否符合已知化学反应规则</Paragraph>
            </Card>
          </Col>
          <Col xs={24} md={8}>
            <Card size="small" style={{ textAlign: 'center' }}>
              <Badge count="📦" offset={[10, 0]}>
                <Title level={4}>可购原料匹配</Title>
              </Badge>
              <Paragraph>检查分子片段是否可从商业库购买(building blocks)</Paragraph>
            </Card>
          </Col>
        </Row>
      </Card>

      <Card title="📊 第六步：Test - 计算/实验测试" style={{ marginBottom: '16px' }} bordered={false}>
        <Row gutter={[16, 16]}>
          <Col xs={24} md={12}>
            <Card title="🖥️ 低成本计算测试" size="small">
              <Timeline
                items={[
                  { children: 'Docking + pose过滤', color: 'blue' },
                  { children: 'MD - 短程稳定性', color: 'blue' },
                  { children: 'MM-GBSA / FEP (少量候选)', color: 'blue' },
                ]}
              />
            </Card>
          </Col>
          <Col xs={24} md={12}>
            <Card title="🔬 有条件实验测试" size="small">
              <Timeline
                items={[
                  { children: 'Biochem binding / Cell assay', color: 'green' },
                  { children: '溶解度、代谢稳定性、CYP、hERG快筛', color: 'green' },
                  { children: '体内药效学验证', color: 'green' },
                ]}
              />
            </Card>
          </Col>
        </Row>
      </Card>

      <Card title="📈 第七步：Analyze - 分析与迭代" style={{ marginBottom: '16px' }} bordered={false}>
        <Row gutter={[16, 16]}>
          <Col xs={24} md={8}>
            <Card size="small" hoverable>
              <Title level={5}>🔍 失败原因归因</Title>
              <Paragraph style={{ fontSize: '13px' }}>不活性？渗透差？代谢快？毒性？</Paragraph>
            </Card>
          </Col>
          <Col xs={24} md={8}>
            <Card size="small" hoverable>
              <Title level={5}>🗺️ SAR + Property Map</Title>
              <Paragraph style={{ fontSize: '13px' }}>哪些取代基提升活性？哪些导致hERG？</Paragraph>
            </Card>
          </Col>
          <Col xs={24} md={8}>
            <Card size="small" hoverable>
              <Title level={5}>🤖 Active Learning</Title>
              <Paragraph style={{ fontSize: '13px' }}>训练/更新多目标模型，持续改进</Paragraph>
            </Card>
          </Col>
        </Row>
      </Card>

      <Card title="🏗️ 第八步：平台工程化特性" style={{ marginBottom: '16px' }} bordered={false}>
        <Row gutter={[16, 16]}>
          <Col xs={24} md={12}>
            <Card size="small" title="✅ 已实现功能" style={{ background: '#f6ffed' }}>
              <ul>
                <li><Text type="success">✓ 统一数据模型：每个分子UUID，关联结构/对接/预测/证据</Text></li>
                <li><Text type="success">✓ 负证据门控：PAINS/反应性基团/毒性预警</Text></li>
                <li><Text type="success">✓ ADMET红线路线：hERG高风险直接淘汰</Text></li>
                <li><Text type="success">✓ 多目标排序：加权评分，非单一docking分数</Text></li>
              </ul>
            </Card>
          </Col>
          <Col xs={24} md={12}>
            <Card size="small" title="🔄 待完善功能" style={{ background: '#fffbe6' }}>
              <ul>
                <li><Text type="warning">⏳ 缓存与断点续跑</Text></li>
                <li><Text type="warning">⏳ 失败重试机制</Text></li>
                <li><Text type="warning">⏳ 日志告警系统</Text></li>
                <li><Text type="warning">⏳ Retro-synthesis自动逆合成路线</Text></li>
              </ul>
            </Card>
          </Col>
        </Row>
      </Card>

      <Card title="📱 本平台核心功能" style={{ marginBottom: '16px' }} bordered={false}>
        <Row gutter={[16, 16]}>
          <Col xs={24} md={8}>
            <Card size="small" title="🧬 分子生成" hoverable>
              <ul style={{ paddingLeft: '20px', fontSize: '13px' }}>
                <li>Diffusion模型生成</li>
                <li>参考配体结构改造</li>
                <li>Fallback多样化生成</li>
                <li>迭代优化(多轮)</li>
              </ul>
            </Card>
          </Col>
          <Col xs={24} md={8}>
            <Card size="small" title="🔬 分子对接" hoverable>
              <ul style={{ paddingLeft: '20px', fontSize: '13px' }}>
                <li>AutoDock Vina集成</li>
                <li>口袋中心自动计算</li>
                <li>PDBQT文件生成</li>
                <li>结合亲和力预测</li>
              </ul>
            </Card>
          </Col>
          <Col xs={24} md={8}>
            <Card size="small" title="💊 ADMET评估" hoverable>
              <ul style={{ paddingLeft: '20px', fontSize: '13px' }}>
                <li>物化性质(MW/LogP/TPSA)</li>
                <li>吸收/渗透性预测</li>
                <li>代谢稳定性评估</li>
                <li>毒性风险(hERG/CYP)</li>
                <li>PAINS过滤</li>
                <li>类药性评分(QED)</li>
              </ul>
            </Card>
          </Col>
        </Row>
        <Row gutter={[16, 16]} style={{ marginTop: '16px' }}>
          <Col xs={24} md={8}>
            <Card size="small" title="📊 结果展示" hoverable>
              <ul style={{ paddingLeft: '20px', fontSize: '13px' }}>
                <li>Job ID搜索</li>
                <li>高质量/低质量筛选</li>
                <li>完整分子列表</li>
                <li>ADMET雷达图</li>
              </ul>
            </Card>
          </Col>
          <Col xs={24} md={8}>
            <Card size="small" title="💾 文件下载" hoverable>
              <ul style={{ paddingLeft: '20px', fontSize: '13px' }}>
                <li>完整SDF文件</li>
                <li>单分子SDF下载</li>
                <li>SMILES导出</li>
              </ul>
            </Card>
          </Col>
          <Col xs={24} md={8}>
            <Card size="small" title="🖼️ 3D可视化" hoverable>
              <ul style={{ paddingLeft: '20px', fontSize: '13px' }}>
                <li>SMILES输入可视化</li>
                <li>SDF文件上传</li>
                <li>3D分子结构展示</li>
              </ul>
            </Card>
          </Col>
        </Row>
      </Card>

      <Card title="⚡ 快速使用指南" style={{ marginBottom: '16px' }} bordered={false}>
        <Steps
          direction="vertical"
          current={4}
          items={[
            {
              title: '任务配置',
              description: '设置生成分子数量、迭代次数、各评价指标权重',
            },
            {
              title: '上传文件(可选)',
              description: '蛋白质PDB文件 + 参考配体SMILES/SDF',
            },
            {
              title: '启动任务',
              description: '点击「启动任务」，系统自动执行完整pipeline',
            },
            {
              title: '查看结果',
              description: '在结果页面查看分子、ADMET评分，可下载SDF',
            },
            {
              title: '可视化',
              description: '在3D可视化页面查看分子结构',
            },
          ]}
        />
      </Card>

      <Card title="🛠️ 技术栈" style={{ marginBottom: '16px' }} bordered={false}>
        <Space wrap>
          <Tag color="red">Python</Tag>
          <Tag color="red">FastAPI</Tag>
          <Tag color="blue">React</Tag>
          <Tag color="blue">TypeScript</Tag>
          <Tag color="green">RDKit</Tag>
          <Tag color="green">PyTorch</Tag>
          <Tag color="purple">Ant Design</Tag>
          <Tag color="orange">AutoDock Vina</Tag>
          <Tag color="cyan">Diffusion Models</Tag>
          <Tag color="gold">QSAR</Tag>
        </Space>
      </Card>

      <Card title="📝 版本信息" bordered={false}>
        <Paragraph>
          <Text strong>AIDD Platform v2.0 (工业版)</Text>
        </Paragraph>
        <Paragraph>
          <Text type="secondary">基于深度学习的智能药物发现与分子优化平台 - 工业级实现</Text>
        </Paragraph>
        <Paragraph>
          <Text type="secondary">支持：参考配体改造 | AutoDock Vina对接 | 工业级ADMET评估 | 门控过滤 | 多目标排序</Text>
        </Paragraph>
        <Divider />
        <Paragraph>
          <Text type="secondary" style={{ fontSize: '12px' }}>
            遵循工业级AIDD平台标准：定义任务 → 数据底座 → 设计引擎 → 合成可行性 → 测试 → 分析 → 工程化
          </Text>
        </Paragraph>
      </Card>
    </div>
  )
}

export default AboutPage

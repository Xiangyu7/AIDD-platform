import { useState } from 'react'
import { Card, Typography, Space, Tag, Divider, Row, Col, Alert, Timeline, Button, Collapse, Badge, List } from 'antd'
import { 
  RocketOutlined, ExperimentOutlined, SafetyCertificateOutlined, ApiOutlined, CloudUploadOutlined, 
  DownloadOutlined, BulbOutlined, SettingOutlined, CheckCircleOutlined, 
  TrophyOutlined, ArrowRightOutlined, SyncOutlined, NodeIndexOutlined, 
  CloudServerOutlined, SecurityScanOutlined, CloseCircleOutlined
} from '@ant-design/icons'

const { Title, Paragraph, Text } = Typography
const { Panel } = Collapse

const WorkflowPage = () => {
  const [selectedStep, setSelectedStep] = useState<number | null>(null)

  const services = [
    { name: 'Frontend', port: '8080', icon: <CloudServerOutlined />, color: '#1890ff', desc: 'React + Ant Design UI' },
    { name: 'Orchestration', port: '8004', icon: <NodeIndexOutlined />, color: '#722ed1', desc: '任务调度与协调' },
    { name: 'Preprocessing', port: '8001', icon: <SettingOutlined />, color: '#52c41a', desc: 'PDB/SDF处理' },
    { name: 'Generation', port: '8003', icon: <RocketOutlined />, color: '#fa8c16', desc: '分子生成' },
    { name: 'Inference', port: '8002', icon: <BulbOutlined />, color: '#eb2f96', desc: 'ADMET预测' },
    { name: 'Vina', port: 'local', icon: <ExperimentOutlined />, color: '#f5222d', desc: '分子对接' },
  ]

  const workflowSteps = [
    {
      step: 1,
      title: '用户输入 & ADMET标准设置',
      icon: <CloudUploadOutlined />,
      color: '#1890ff',
      description: '用户在ConfigPage上传蛋白质PDB文件和参考配体(SMILES/SDF)，设置生成参数和ADMET达标标准',
      inputs: ['蛋白质PDB文件', '参考配体(SMILES/SDF)', '生成数量', '迭代次数', 'ADMET阈值', '权重设置'],
      outputs: ['任务配置JSON'],
      services: ['Frontend'],
      details: [
        '1. 用户通过React前端界面上传文件',
        '2. 前端验证文件格式(PDB/SDF/SMILES)',
        '3. 用户设置生成分子数量(10-500)',
        '4. 用户设置最大迭代次数(1-100)',
        '',
        '【🎯 ADMET达标标准 - 客户自定义】:',
        '  • 目标结合能 (kcal/mol): 如 ≤ -8.0',
        '  • 最小QED类药性: 如 ≥ 0.5',
        '  • 最大毒性风险: 如 ≤ 0.3',
        '  • 分子量范围(MW): 如 200-600',
        '  • 脂溶性范围(LogP): 如 -1 到 6',
        '  • 极性表面积(TPSA): 如 ≤ 140',
        '',
        '5. 用户设置目标权重(亲和力/类药性/毒性)',
        '6. 开启"达标后提前停止"开关',
        '7. 点击"启动任务"提交到后端',
      ],
    },
    {
      step: 2,
      title: '任务接收与分发',
      icon: <NodeIndexOutlined />,
      color: '#722ed1',
      description: 'Orchestration服务接收任务，分发给各微服务',
      inputs: ['任务配置JSON', '上传文件'],
      outputs: ['Job ID', '任务状态'],
      services: ['Orchestration'],
      details: [
        '1. FastAPI接收POST请求',
        '2. 生成唯一Job ID(uuid)',
        '3. 将任务写入jobs.json',
        '4. 创建任务目录结构',
        '5. 触发异步任务处理',
        '6. 返回Job ID给前端',
      ],
    },
    {
      step: 3,
      title: '预处理服务',
      icon: <SettingOutlined />,
      color: '#52c41a',
      description: '处理蛋白质PDB文件，识别结合口袋，转换配体格式',
      inputs: ['蛋白质PDB文件', '参考配体SDF'],
      outputs: ['处理后的PDB', '口袋中心坐标', '3D配体结构'],
      services: ['Preprocessing'],
      details: [
        '1. 解析PDB文件提取原子坐标',
        '2. 根据配体位置确定口袋中心',
        '3. 计算口袋中心坐标',
        '4. 使用RDKit处理SDF生成3D结构',
        '5. 添加氢原子和电荷',
        '6. 返回口袋坐标和配体信息',
      ],
    },
    {
      step: 4,
      title: '分子生成 (核心AI引擎)',
      icon: <RocketOutlined />,
      color: '#fa8c16',
      description: '🎯 Diffusion深度学习模型 + 多策略基团改造，生成高活性新分子',
      inputs: ['参考配体SMILES', '生成数量', '种子'],
      outputs: ['生成的SMILES列表', '分子结构'],
      services: ['Generation'],
      details: [
        '【Diffusion扩散模型】- 先进的深度生成AI:',
        '  • 基于去噪扩散概率模型(DDPM)架构',
        '  • 学习分子空间潜在分布，生成全新结构',
        '  • 支持条件生成(基于参考配体/靶点口袋)',
        '',
        '【多策略基团改造】- 经典药物化学方法:',
        '  • 甲基化 (添加-CH3，增加疏水性)',
        '  • 乙基化 (添加-C2H5，扩大分子)',
        '  • 卤素替换 (H→F/Cl/Br/I，提高代谢稳定性)',
        '  • 羟基化 (添加-OH，增加极性)',
        '  • 氨基化 (添加-NH2，改善碱性)',
        '  • 磺酸化 (添加-SO3，提高溶解性)',
        '',
        '【智能选择策略】:',
        '  • 有参考配体: Diffusion + 基团改造协同优化',
        '  • 无参考配体: Diffusion从头生成多样化分子',
        '',
        '  • RDKit验证SMILES有效性 + 类药性过滤',
        '  • 去重处理，保留最优结构',
      ],
    },
    {
      step: 5,
      title: '分子对接',
      icon: <ExperimentOutlined />,
      color: '#f5222d',
      description: 'AutoDock Vina进行分子对接，预测结合亲和力',
      inputs: ['处理后的PDB', '口袋中心', '生成的小分子SDF'],
      outputs: ['结合亲和力(kcal/mol)', '对接姿态'],
      services: ['Vina', 'Preprocessing'],
      details: [
        '1. 使用RDKit将小分子转为PDBQT格式',
        '2. 准备蛋白质PDBQT文件',
        '3. 调用Vina命令行进行对接',
        '4. 解析Vina输出获取结合亲和力',
        '5. 返回最佳结合姿态和分数',
      ],
    },
    {
      step: 6,
      title: 'ADMET预测',
      icon: <BulbOutlined />,
      color: '#eb2f96',
      description: 'Inference服务计算分子的ADMET属性',
      inputs: ['生成的SMILES'],
      outputs: ['物化性质', '吸收/分布', '代谢稳定性', '毒性风险'],
      services: ['Inference'],
      details: [
        '1. 使用RDKit计算分子描述符: 分子量/LogP/TPSA/氢键',
        '2. 类药性评估(QED)',
        '3. 毒性风险评估: PAINS/hERG/CYP',
        '4. 代谢稳定性评估',
      ],
    },
    {
      step: 7,
      title: '门控过滤',
      icon: <SecurityScanOutlined />,
      color: '#faad14',
      description: '过滤不符合条件的分子',
      inputs: ['ADMET预测结果'],
      outputs: ['通过过滤的分子', '过滤原因'],
      services: ['Inference'],
      details: [
        '1. MW过滤: 150 < MW < 600',
        '2. LogP过滤: -1 < LogP < 6',
        '3. TPSA过滤: TPSA < 140',
        '4. QED阈值: > 0.3',
        '5. hERG风险过滤',
      ],
    },
    {
      step: 8,
      title: '迭代优化 (智能循环)',
      icon: <SyncOutlined />,
      color: '#13c2c2',
      description: '多轮迭代优化 + 智能提前停止，确保分子达到ADMET标准',
      inputs: ['通过过滤的分子', '迭代次数', 'ADMET阈值', '权重设置'],
      outputs: ['优化后的分子', '最终评分', '达标报告'],
      services: ['Orchestration'],
      details: [
        '【迭代流程】:',
        '1. 从上一轮选取Top分子',
        '2. 用Diffusion模型生成新变体',
        '3. 分子对接 + ADMET预测',
        '4. 门控过滤 - 移除不合格分子',
        '',
        '【🎯 达标检测 - 每轮检查】:',
        '  • 检查结合能是否达标 (≤ 阈值)',
        '  • 检查QED类药性是否达标 (≥ 阈值)',
        '  • 检查毒性是否达标 (≤ 阈值)',
        '  • 检查MW/LogP/TPSA范围',
        '',
        '【⚡ 提前停止】:',
        '  • 如果开启"达标后提前停止"',
        '  • 当找到N个满足所有标准的分子时',
        '  • 立即停止迭代，返回结果',
        '  • 避免不必要的计算',
        '',
        '5. 达到最大迭代次数或达标后结束',
      ],
    },
    {
      step: 9,
      title: '结果输出',
      icon: <DownloadOutlined />,
      color: '#2f54eb',
      description: '生成SDF文件，保存结果，更新前端',
      inputs: ['优化后的分子列表'],
      outputs: ['SDF文件', 'jobs.json更新', '前端通知'],
      services: ['Orchestration', 'Frontend'],
      details: [
        '1. 使用RDKit生成SDF文件',
        '2. 保存完整结果到jobs.json',
        '3. 更新任务状态为"completed"',
        '4. 前端轮询获取更新',
        '5. 用户可在ResultsPage查看',
        '6. 支持SDF文件下载',
        '7. 支持单分子下载',
      ],
    },
  ]

  const dataFlows = [
    { from: 'Frontend', to: 'Orchestration', label: '上传文件+配置', type: 'http' },
    { from: 'Orchestration', to: 'Preprocessing', label: 'PDB/SDF处理请求', type: 'http' },
    { from: 'Orchestration', to: 'Generation', label: '分子生成请求', type: 'http' },
    { from: 'Generation', to: 'Preprocessing', label: '获取口袋坐标', type: 'http' },
    { from: 'Orchestration', to: 'Vina', label: '对接请求(命令行)', type: 'process' },
    { from: 'Vina', to: 'Orchestration', label: '结合亲和力', type: 'result' },
    { from: 'Orchestration', to: 'Inference', label: 'ADMET预测请求', type: 'http' },
    { from: 'Inference', to: 'Orchestration', label: 'ADMET结果', type: 'result' },
    { from: 'Orchestration', to: 'Orchestration', label: '迭代优化', type: 'loop' },
    { from: 'Orchestration', to: 'Frontend', label: '推送更新', type: 'websocket' },
  ]

  return (
    <div style={{ padding: '24px', maxWidth: '1600px', margin: '0 auto', background: '#f0f2f5', minHeight: '100vh' }}>
      <Alert
        message="🔄 完整Pipeline工作流程 - 实时数据流向"
        description="展示本平台各服务间的真实调用关系和数据流向。每个步骤都可点击查看详细实现代码。"
        type="info"
        showIcon
        style={{ marginBottom: '24px' }}
      />

      <Row gutter={[16, 16]}>
        <Col xs={24} xl={16}>
          <Card 
            title="📊 Pipeline执行流程" 
            style={{ marginBottom: '16px' }}
            extra={
              <Space>
                <Tag color="blue">数据流</Tag>
                <Tag color="purple">服务调用</Tag>
                <Tag color="orange">循环</Tag>
              </Space>
            }
          >
            <div style={{ position: 'relative', minHeight: '600px', padding: '20px' }}>
              {workflowSteps.map((s, idx) => (
                <div 
                  key={s.step}
                  onClick={() => setSelectedStep(idx)}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    marginBottom: '12px',
                    padding: '12px',
                    background: selectedStep === idx ? '#e6f7ff' : '#fafafa',
                    borderRadius: '8px',
                    cursor: 'pointer',
                    border: selectedStep === idx ? '2px solid #1890ff' : '1px solid #d9d9d9',
                    transition: 'all 0.3s'
                  }}
                >
                  <div style={{
                    width: '50px',
                    height: '50px',
                    borderRadius: '50%',
                    background: s.color,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    color: 'white',
                    fontSize: '20px',
                    marginRight: '16px',
                    flexShrink: 0
                  }}>
                    {s.icon}
                  </div>
                  <div style={{ flex: 1 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <Text strong style={{ fontSize: '16px' }}>{s.step}. {s.title}</Text>
                      {idx < workflowSteps.length - 1 && (
                        <ArrowRightOutlined style={{ color: '#d9d9d9' }} />
                      )}
                    </div>
                    <Text type="secondary" style={{ fontSize: '12px' }}>{s.description}</Text>
                  </div>
                  <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap', maxWidth: '200px' }}>
                    {s.services.map(svc => {
                      const service = services.find(s => s.name === svc)
                      return service ? (
                        <Tag key={svc} color={service.color} style={{ fontSize: '10px' }}>
                          {service.name}:{service.port}
                        </Tag>
                      ) : null
                    })}
                  </div>
                </div>
              ))}
            </div>
          </Card>

          <Card title="🔗 服务间数据流向" style={{ marginBottom: '16px' }}>
            <div style={{ padding: '20px' }}>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '16px', justifyContent: 'center' }}>
                {services.map((svc) => (
                  <div 
                    key={svc.name}
                    style={{
                      padding: '16px',
                      background: svc.color + '15',
                      border: '2px solid ' + svc.color,
                      borderRadius: '12px',
                      textAlign: 'center',
                      minWidth: '120px'
                    }}
                  >
                    <div style={{ fontSize: '24px', color: svc.color, marginBottom: '8px' }}>
                      {svc.icon}
                    </div>
                    <div style={{ fontWeight: 'bold', color: svc.color }}>{svc.name}</div>
                    <div style={{ fontSize: '12px', color: '#666' }}>Port {svc.port}</div>
                    <div style={{ fontSize: '11px', color: '#999' }}>{svc.desc}</div>
                  </div>
                ))}
              </div>
              
              <Divider>数据流向</Divider>
              
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {dataFlows.map((flow, idx) => {
                  const fromSvc = services.find(s => s.name === flow.from)
                  const toSvc = services.find(s => s.name === flow.to)
                  return (
                    <div 
                      key={idx}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        gap: '12px',
                        padding: '8px',
                        background: '#fafafa',
                        borderRadius: '4px'
                      }}
                    >
                      <Tag color={fromSvc?.color}>{flow.from}</Tag>
                      <ArrowRightOutlined />
                      <Text strong>{flow.label}</Text>
                      <ArrowRightOutlined />
                      <Tag color={toSvc?.color}>{flow.to}</Tag>
                      {flow.type === 'loop' && <Tag color="cyan">循环</Tag>}
                      {flow.type === 'process' && <Tag color="red">进程调用</Tag>}
                    </div>
                  )
                })}
              </div>
            </div>
          </Card>
        </Col>

        <Col xs={24} xl={8}>
          {selectedStep !== null ? (
            <Card 
              title={`${workflowSteps[selectedStep].step}. ${workflowSteps[selectedStep].title}`}
              style={{ position: 'sticky', top: '24px' }}
            >
              <Alert
                message="步骤说明"
                description={workflowSteps[selectedStep].description}
                type="info"
                showIcon
                style={{ marginBottom: '16px' }}
              />

              <Button 
                type="text" 
                icon={<CloseCircleOutlined />} 
                onClick={() => setSelectedStep(null)}
                style={{ position: 'absolute', right: '50px', top: '20px' }}
              />

              <Collapse defaultActiveKey={['details']}>
                <Panel header="📝 详细步骤" key="details">
                  <List
                    size="small"
                    dataSource={workflowSteps[selectedStep].details}
                    renderItem={(item) => (
                      <List.Item>
                        <Text style={{ fontSize: '12px' }}>{item}</Text>
                      </List.Item>
                    )}
                  />
                </Panel>
                <Panel header="📥 输入数据" key="inputs">
                  <Space wrap>
                    {workflowSteps[selectedStep].inputs.map(inp => (
                      <Tag key={inp} color="blue">{inp}</Tag>
                    ))}
                  </Space>
                </Panel>
                <Panel header="📤 输出数据" key="outputs">
                  <Space wrap>
                    {workflowSteps[selectedStep].outputs.map(out => (
                      <Tag key={out} color="green">{out}</Tag>
                    ))}
                  </Space>
                </Panel>
              </Collapse>

              <Divider>涉及服务</Divider>
              <Space wrap>
                {workflowSteps[selectedStep].services.map(svcName => {
                  const svc = services.find(s => s.name === svcName)
                  return svc ? (
                    <Card 
                      key={svcName}
                      size="small"
                      style={{ background: svc.color + '15', borderColor: svc.color }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span style={{ color: svc.color }}>{svc.icon}</span>
                        <div>
                          <div style={{ fontWeight: 'bold', color: svc.color }}>{svc.name}</div>
                          <div style={{ fontSize: '11px', color: '#666' }}>端口 {svc.port}</div>
                        </div>
                      </div>
                    </Card>
                  ) : null
                })}
              </Space>
            </Card>
          ) : (
            <Card title="👈 点击步骤查看详情">
              <Alert
                message="操作提示"
                description="点击左侧任意步骤，可查看该步骤的详细实现代码、输入输出数据、涉及的服务等信息。"
                type="success"
                showIcon
              />
              <Divider />
              <div style={{ textAlign: 'center', padding: '40px 0' }}>
                <NodeIndexOutlined style={{ fontSize: '48px', color: '#1890ff' }} />
                <Paragraph style={{ marginTop: '16px' }}>
                  <Text type="secondary">
                    共 {workflowSteps.length} 个步骤<br/>
                    涉及 {services.length} 个服务<br/>
                    {dataFlows.length} 条数据流向
                  </Text>
                </Paragraph>
              </div>
            </Card>
          )}
        </Col>
      </Row>

      <Card title="🔄 完整Pipeline伪代码" style={{ marginTop: '16px' }}>
        <pre style={{ 
          background: '#1e1e1e', 
          color: '#d4d4d4', 
          padding: '20px', 
          borderRadius: '8px',
          fontSize: '12px',
          overflow: 'auto'
        }}>
{`# ==================== 完整Pipeline执行流程 ====================

# 1. 用户上传文件 (Frontend :8080)
#    输入: protein.pdb, ligand.sdf, config.json

# 2. 任务接收 (Orchestration :8004)
job_id = create_job(config)
asyncio.create_task(run_pipeline(job_id, config))

# 3. 分子生成 (Generation :8003)
if config.reference_ligand:
    molecules = modify_molecule(config.reference_ligand, num=config.num_molecules)
else:
    molecules = fallback_generate(num=config.num_molecules)

# 4. 循环迭代 (最多 iterations 次)
for iteration in range(config.iterations):
    for mol in molecules:
        # 5. 分子对接 (Vina 本地进程)
        affinity = run_vina_docking(protein_pdb, mol.sdf, pocket_center)
        
        # 6. ADMET预测 (Inference :8002)
        admet = predict_admet(mol.smiles)
        
        # 7. 门控过滤
        if not pass_gating(admet):
            mol.filtered = True
        
        # 8. 计算综合评分
        mol.score = calc_score(affinity, admet, weights)
    
    # 9. 选择Top分子进入下一轮
    molecules = select_top(molecules, top_n=20)

# 10. 结果输出
save_results(job_id, molecules)
generate_sdf_file(molecules)
update_job_status(job_id, status="completed")`}
        </pre>
      </Card>
    </div>
  )
}

export default WorkflowPage

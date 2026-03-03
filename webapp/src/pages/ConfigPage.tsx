import { useState } from 'react'
import { Card, Form, InputNumber, Input, Button, Upload, Slider, Row, Col, Divider, message, Spin, Switch, Collapse, Alert } from 'antd'
import { UploadOutlined, PlayCircleOutlined, SettingOutlined } from '@ant-design/icons'
import type { UploadFile } from 'antd/es/upload/interface'
import { runPipelineUpload, getDefaultConfig } from '../api/pipeline'

const { TextArea } = Input
const { Panel } = Collapse

function ConfigPage() {
  const [form] = Form.useForm()
  const [loading, setLoading] = useState(false)
  const [advancedExpanded, setAdvancedExpanded] = useState(false)

  const onFinish = async (values: any) => {
    setLoading(true)
    try {
      const admet_thresholds = {
        min_qed: values.min_qed ?? 0.5,
        max_toxicity: values.max_toxicity ?? 0.3,
        min_mw: values.min_mw ?? 200,
        max_mw: values.max_mw ?? 600,
        min_logp: values.min_logp ?? -1,
        max_logp: values.max_logp ?? 6,
        max_tpsa: values.max_tpsa ?? 140,
        max_affinity: values.target_affinity ?? -7.0,
      }

      const response = await runPipelineUpload({
        protein_pdb: values.protein_pdb || '',
        reference_ligand_sdf: values.reference_ligand_sdf || '',
        reference_ligand_smiles: values.reference_ligand,
        pocket_center: values.pocket_center ? values.pocket_center.split(',').map(Number) : null,
        config: {
          num_samples: values.num_samples || 50,
          max_iterations: values.max_iterations || 10,
          affinity_weight: values.affinity_weight || 0.7,
          qed_weight: values.qed_weight || 0.2,
          toxicity_weight: values.toxicity_weight || -0.3,
          target_affinity: values.target_affinity || null,
          admet_thresholds: Object.keys(admet_thresholds).length > 0 ? admet_thresholds : null,
          stop_early: values.stop_early !== false,
        },
      })
      message.success(`任务已启动! Job ID: ${response.job_id}`)
      form.resetFields()
    } catch (error: any) {
      message.error(`启动失败: ${error.message || '未知错误'}`)
    } finally {
      setLoading(false)
    }
  }

  const uploadProps = {
    accept: '.pdb',
    beforeUpload: (file: File) => {
      const reader = new FileReader()
      reader.onload = (e) => {
        form.setFieldValue('protein_pdb', e.target?.result)
      }
      reader.readAsText(file)
      return false
    },
  }

  const uploadSdfProps = {
    accept: '.sdf',
    beforeUpload: (file: File) => {
      const reader = new FileReader()
      reader.onload = (e) => {
        form.setFieldValue('reference_ligand_sdf', e.target?.result)
      }
      reader.readAsText(file)
      return false
    },
  }

  return (
    <div>
      <Spin spinning={loading}>
        <Form
          form={form}
          layout="vertical"
          onFinish={onFinish}
          initialValues={{
            num_samples: 50,
            max_iterations: 10,
            affinity_weight: 0.7,
            qed_weight: 0.2,
            toxicity_weight: -0.3,
            enable_admet: true,
            stop_early: true,
            min_qed: 0.5,
            max_toxicity: 0.3,
            min_mw: 200,
            max_mw: 600,
            min_logp: -1,
            max_logp: 6,
            max_tpsa: 140,
          }}
        >
          <Row gutter={16}>
            <Col span={12}>
              <Card title="📁 上传蛋白结构" style={{ marginBottom: 16 }}>
                <Form.Item label="PDB文件" name="protein_pdb_file">
                  <Upload {...uploadProps} maxCount={1}>
                    <Button icon={<UploadOutlined />}>点击上传PDB文件</Button>
                  </Upload>
                </Form.Item>
                <Form.Item label="或粘贴PDB内容" name="protein_pdb">
                  <TextArea rows={8} placeholder="粘贴PDB文件内容..." />
                </Form.Item>
              </Card>

              <Card title="💊 参考配体 (可选)" style={{ marginBottom: 16 }}>
                <Form.Item label="参考配体SDF文件" name="reference_ligand_sdf">
                  <Upload {...uploadSdfProps} maxCount={1}>
                    <Button icon={<UploadOutlined />}>点击上传SDF文件</Button>
                  </Upload>
                </Form.Item>
                <Form.Item label="或参考配体SMILES" name="reference_ligand">
                  <Input placeholder="例如: CC(C)CCc1ccccc1" />
                </Form.Item>
                <Form.Item label="口袋中心坐标 (x,y,z)" name="pocket_center">
                  <Input placeholder="例如: 12.5, 34.2, -5.8" />
                </Form.Item>
              </Card>
            </Col>

            <Col span={12}>
              <Card title="⚙️ 生成参数" style={{ marginBottom: 16 }}>
                <Form.Item label="生成数量" name="num_samples">
                  <Slider min={10} max={500} marks={{ 10: '10', 100: '100', 500: '500' }} />
                </Form.Item>
                <Form.Item label="最大迭代次数" name="max_iterations">
                  <Slider min={1} max={100} marks={{ 1: '1', 10: '10', 50: '50', 100: '100' }} />
                </Form.Item>
                <Form.Item label="达标后提前停止" name="stop_early" valuePropName="checked">
                  <Switch checkedChildren="开启" unCheckedChildren="关闭" />
                </Form.Item>
                <Form.Item tooltip="达到迭代次数前，如果所有分子都满足设定的ADMET标准则提前结束">
                  <span style={{ color: '#888', fontSize: '12px' }}>
                    开启后：当所有ADMET标准都达标时，提前结束任务
                  </span>
                </Form.Item>
              </Card>

              <Card title="📊 优化目标权重" style={{ marginBottom: 16 }}>
                <Form.Item label="结合亲和力权重" name="affinity_weight">
                  <Slider min={0} max={1} step={0.1} />
                </Form.Item>
                <Form.Item label="类药性(QED)权重" name="qed_weight">
                  <Slider min={0} max={1} step={0.1} />
                </Form.Item>
                <Form.Item label="毒性权重 (负值)" name="toxicity_weight">
                  <Slider min={-1} max={0} step={0.1} />
                </Form.Item>
              </Card>
            </Col>
          </Row>

          <Divider />

          <Collapse ghost>
            <Panel header="🔬 ADMET标准设置 (点击展开)" key="admet">
              <Row gutter={16}>
                <Col span={8}>
                  <Card size="small" title="🎯 结合能要求">
                    <Form.Item label="目标结合能 ≤ (kcal/mol)" name="target_affinity">
                      <InputNumber style={{ width: '100%' }} step={0.5} />
                    </Form.Item>
                  </Card>
                </Col>
                <Col span={8}>
                  <Card size="small" title="💊 类药性要求">
                    <Form.Item label="最小QED分数" name="min_qed">
                      <InputNumber style={{ width: '100%' }} min={0} max={1} step={0.05} />
                    </Form.Item>
                  </Card>
                </Col>
                <Col span={8}>
                  <Card size="small" title="☠️ 毒性要求">
                    <Form.Item label="最大毒性风险" name="max_toxicity">
                      <InputNumber style={{ width: '100%' }} min={0} max={1} step={0.05} />
                    </Form.Item>
                  </Card>
                </Col>
              </Row>
              <Row gutter={16} style={{ marginTop: 16 }}>
                <Col span={8}>
                  <Card size="small" title="⚖️ 分子量 (MW)">
                    <Form.Item label="最小" name="min_mw">
                      <InputNumber style={{ width: '100%' }} min={100} max={1000} />
                    </Form.Item>
                    <Form.Item label="最大" name="max_mw">
                      <InputNumber style={{ width: '100%' }} min={100} max={1000} />
                    </Form.Item>
                  </Card>
                </Col>
                <Col span={8}>
                  <Card size="small" title="💧 脂溶性 (LogP)">
                    <Form.Item label="最小" name="min_logp">
                      <InputNumber style={{ width: '100%' }} min={-5} max={10} step={0.5} />
                    </Form.Item>
                    <Form.Item label="最大" name="max_logp">
                      <InputNumber style={{ width: '100%' }} min={-5} max={10} step={0.5} />
                    </Form.Item>
                  </Card>
                </Col>
                <Col span={8}>
                  <Card size="small" title="🔷 极性表面积 (TPSA)">
                    <Form.Item label="最大 TPSA" name="max_tpsa">
                      <InputNumber style={{ width: '100%' }} min={0} max={200} />
                    </Form.Item>
                  </Card>
                </Col>
              </Row>
              <Alert
                message="迭代逻辑说明"
                description="系统会迭代生成新分子，直到：(1) 达到最大迭代次数，或 (2) 找到满足所有ADMET标准的分子（如果开启提前停止）。每轮迭代会基于上一轮的优质分子用Diffusion模型生成新变体。"
                type="info"
                showIcon
                style={{ marginTop: 16 }}
              />
            </Panel>
          </Collapse>

          <Divider />

          <Form.Item>
            <Button 
              type="primary" 
              htmlType="submit" 
              size="large" 
              icon={<PlayCircleOutlined />}
              block
            >
              启动任务
            </Button>
          </Form.Item>
        </Form>
      </Spin>
    </div>
  )
}

export default ConfigPage

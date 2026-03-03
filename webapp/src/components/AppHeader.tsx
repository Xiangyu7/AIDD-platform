import { Layout, Menu } from 'antd'
import { useNavigate, useLocation } from 'react-router-dom'
import { DashboardOutlined, SettingOutlined, FileSearchOutlined, ExperimentOutlined, InfoCircleOutlined, NodeIndexOutlined, MedicineBoxOutlined } from '@ant-design/icons'

const { Header } = Layout

function AppHeader() {
  const navigate = useNavigate()
  const location = useLocation()

  const menuItems = [
    {
      key: '/genedrug',
      icon: <MedicineBoxOutlined />,
      label: '基因药物定制',
    },
    {
      key: '/dashboard',
      icon: <DashboardOutlined />,
      label: '传统分子生成',
    },
    {
      key: '/config',
      icon: <SettingOutlined />,
      label: '任务配置',
    },
    {
      key: '/results',
      icon: <FileSearchOutlined />,
      label: '结果查看',
    },
    {
      key: '/visualization',
      icon: <ExperimentOutlined />,
      label: '3D可视化',
    },
    {
      key: '/about',
      icon: <InfoCircleOutlined />,
      label: '服务说明',
    },
    {
      key: '/workflow',
      icon: <NodeIndexOutlined />,
      label: '工作流程',
    },
  ]

  return (
    <Header style={{ display: 'flex', alignItems: 'center', background: 'linear-gradient(90deg, #1a237e, #311b92)', padding: '0 24px' }}>
      <div style={{ color: 'white', fontSize: '22px', fontWeight: 'bold', marginRight: '40px', display: 'flex', alignItems: 'center' }}>
        🧬 AIDD 基因药物平台
      </div>
      <Menu
        theme="dark"
        mode="horizontal"
        selectedKeys={[location.pathname]}
        items={menuItems}
        onClick={({ key }) => navigate(key)}
        style={{ flex: 1, minWidth: 0, background: 'transparent' }}
      />
    </Header>
  )
}

export default AppHeader

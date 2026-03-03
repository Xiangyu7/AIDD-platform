# AIDD Platform Web界面启用说明

## 前置要求

1. **安装 Node.js** (如果没有)
   - 下载地址: https://nodejs.org/zh-cn/
   - 推荐安装 LTS 长期支持版 (20.x 或 22.x)

2. **安装 Git Bash** (可选，推荐)
   - 下载地址: https://git-scm.com/
   - 安装后在 Git Bash 中运行以下命令更稳定

---

## 启用步骤

### 步骤1: 安装依赖

打开 **PowerShell** 或 **CMD**，运行:

```cmd
cd C:\Users\Administrator\Desktop\AIDD_Workspace\AIDD-advanced\webapp

npm install
```

> 首次安装可能需要3-5分钟

### 步骤2: 构建项目

```cmd
npm run build
```

### 步骤3: 启动Web界面

```cmd
npm run dev
```

启动成功后，终端会显示类似：
```
  Local:   http://localhost:5173/
  Network: http://192.168.x.x:5173/
```

---

## 访问Web界面

打开浏览器访问: **http://localhost:5173**

---

## 页面说明

| 页面 | 地址 | 说明 |
|------|------|------|
| Dashboard | /dashboard | 任务状态监控 |
| 任务配置 | /config | 配置生成参数 |
| 结果查看 | /results | 查看生成结果 |
| 3D可视化 | /visualization | 分子3D结构 |
| 服务说明 | /about | 平台说明文档 |

---

## 注意事项

- Web界面依赖后端服务(8001-8004端口)运行
- 如果8004端口未启动，Web界面将无法正常工作
- 使用前请确保后端服务已启动

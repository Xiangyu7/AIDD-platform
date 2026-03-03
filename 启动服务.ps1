# AIDD Platform - PowerShell启动脚本

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  AIDD Platform - 启动所有服务" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

$PythonExe = "C:\ProgramData\anaconda3\envs\aidd-new\python.exe"
$ProjectDir = "C:\Users\Administrator\Desktop\AIDD_Workspace\AIDD-advanced"

# 检查Python
Write-Host "[1/5] 检查Python环境..." -ForegroundColor Yellow
if (-not (Test-Path $PythonExe)) {
    Write-Host "错误: 找不到Python，请检查Anaconda安装" -ForegroundColor Red
    Read-Host "按回车键退出"
    exit 1
}
Write-Host "找到Python: $PythonExe" -ForegroundColor Green

# 检查依赖
Write-Host ""
Write-Host "[2/5] 检查依赖..." -ForegroundColor Yellow
& $PythonExe -c "import fastapi" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "安装FastAPI..." -ForegroundColor Yellow
    & $PythonExe -m pip install fastapi uvicorn pydantic python-multipart -q
}
Write-Host "依赖检查完成" -ForegroundColor Green

# 关闭占用端口的进程
Write-Host ""
Write-Host "[3/5] 清理端口..." -ForegroundColor Yellow
$ports = @(8001, 8002, 8003, 8004)
foreach ($port in $ports) {
    $connection = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue
    if ($connection) {
        $pid = $connection.OwningProcess
        Write-Host "关闭端口 $port (PID: $pid)" -ForegroundColor Yellow
        Stop-Process -Id $pid -Force -ErrorAction SilentlyContinue
    }
}
Start-Sleep -Seconds 2

# 启动服务
Write-Host ""
Write-Host "[4/5] 启动服务..." -ForegroundColor Yellow
Write-Host ""

$services = @(
    @{Name="预处理服务"; Port=8001; File="service_preprocess.py"},
    @{Name="推理服务"; Port=8002; File="service_inference.py"},
    @{Name="生成服务"; Port=8003; File="service_generation.py"},
    @{Name="编排服务"; Port=8004; File="service_orchestration.py"}
)

foreach ($svc in $services) {
    $scriptPath = Join-Path $ProjectDir "services\$($svc.File)"
    Write-Host "启动 $($svc.Name) (端口 $($svc.Port))..." -ForegroundColor Cyan
    Start-Process -FilePath $PythonExe -ArgumentList $scriptPath -WorkingDirectory $ProjectDir -WindowStyle Normal
    Start-Sleep -Seconds 2
}

Write-Host ""
Write-Host "[5/5] 启动完成!" -ForegroundColor Green
Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  所有服务已启动!" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "  服务地址:" -ForegroundColor White
Write-Host "    - 预处理服务: http://localhost:8001" -ForegroundColor White
Write-Host "    - 推理服务:   http://localhost:8002" -ForegroundColor White
Write-Host "    - 生成服务:   http://localhost:8003" -ForegroundColor White
Write-Host "    - 编排服务:   http://localhost:8004" -ForegroundColor White
Write-Host ""
Write-Host "  API文档:" -ForegroundColor White
Write-Host "    - http://localhost:8001/docs" -ForegroundColor White
Write-Host "    - http://localhost:8002/docs" -ForegroundColor White
Write-Host "    - http://localhost:8003/docs" -ForegroundColor White
Write-Host "    - http://localhost:8004/docs" -ForegroundColor White
Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  按任意键退出 (服务会在后台继续运行)" -ForegroundColor Yellow
Write-Host "============================================================" -ForegroundColor Cyan

Read-Host ""

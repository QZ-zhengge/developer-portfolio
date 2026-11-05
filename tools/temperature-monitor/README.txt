1.本文件下创建python虚拟环境
python -m venv venv

2.使用python虚拟环境内的pip安装依赖
进入Windows PowerShell：
.\venv\Scripts\pip.exe install -r requirements.txt

3.开启LibreHardwareMonitor服务
管理员运行LibreHardwareMonitor.exe（首次打开会提示安装，安装即可，此步骤为安装注册表）
上边栏options-->Remote Web Server-->勾选run

4.开启服务
进入Windows PowerShell：

cd backend

..\venv\Scripts\python.exe app.py
# 本地虚拟环境说明

## 1. 项目位置

本项目的文件夹名称为 software_project_assistant。
当前开发环境为 Windows，终端使用 PowerShell。
本地项目根目录为：

```text
E:\python学习\项目\software_project_assistant
```

## 2. 创建虚拟环境

在项目根目录下，可以使用以下命令创建名为 .venv 的虚拟环境：

```bash
python -m venv .venv
```

.venv 是虚拟环境的目录名称。

## 3. 检查当前解释器

可以使用以下命令查看当前 Python 进程使用的解释器路径：

```bash
python -c "import sys; print(sys.executable)"
```

任务 A 中实际执行该检查命令，输出为：

```text
E:\python学习\项目\software_project_assistant\.venv\Scripts\python.exe
```

该路径指向本项目 .venv 目录中的 Python 解释器，说明本次检查命令使用的是项目虚拟环境。

## 4. 验证范围

本次已确认当前终端使用本项目的虚拟环境。
这项检查不能说明 FastAPI、FAISS 或模型依赖已经安装，也不能说明问答服务已经实现或启动。
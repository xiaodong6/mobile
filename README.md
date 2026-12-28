# 问卷工作台

用于匿名移动问卷、题库管理和多轮现场投票。管理后台和手机页面由同一个服务提供。

## 本机运行

准备 Python 3.12、Node.js 22 和正在运行的 PostgreSQL。本机 PostgreSQL 账号需要能够创建独立数据库和应用账号。

```sh
uv venv --python 3.12
uv pip install -r requirements.txt
.venv/bin/python -m backend.setup --base-url http://127.0.0.1:5091
.venv/bin/alembic upgrade head
npm --prefix frontend ci
npm --prefix frontend run build
.venv/bin/uvicorn backend.app:app --host 0.0.0.0 --port 5091
```

初次初始化的演示账号为 `admin`，密码为 `SurveyDemo2026`。初始化时可使用 `--password` 设置自己的密码。可在首次启动前运行 `.venv/bin/python -m backend.demo`，添加可试填的食堂问卷、示例答卷和两轮活动。

手机扫码时，将 `.env` 的 `SURVEY_PUBLIC_BASE_URL` 配置为电脑的局域网地址和端口，例如 `http://192.168.1.10:5091`，重启服务后重新打开分享二维码。手机与电脑连接同一局域网。

开发前端时可运行 `npm --prefix frontend run dev`，Vite 将 API 请求代理到本地 5091。部署运行时使用已构建的前端和单个 Uvicorn 工作进程，活动的 SSE 通知由该进程发出。数据库状态在进程重启后仍可恢复。

### 在 PyCharm 中运行

选择项目的 `.venv` 解释器，直接运行 `backend/app.py`。默认打开 [管理后台](http://127.0.0.1:5091/)。

如果 5091 上已有问卷工作台，可以直接访问该地址。需要在 PyCharm 单独启动调试实例时，在运行配置的「脚本参数」填入 `--port 5092`，然后打开 [调试后台](http://127.0.0.1:5092/)。如需用调试实例生成手机二维码，同时将其运行配置中的 `SURVEY_PUBLIC_BASE_URL` 设为相应的局域网地址和端口。

## 使用流程

1. **题库**。逐题录入，或下载模板并上传 `.docx` 或文字版 PDF。按题型标记和逐行选项识别，支持校对、勾选入库。导出的 Word 使用同一模板，可以重新导入。
2. **问卷**。新建草稿后，可直接批量导入 Word 或文字版 PDF，校对并选题后加入当前问卷，也可勾选「同时存入题库」。从题库选题时可以全选搜索结果。逐题设置必答、调整顺序并发布后，手机可扫码匿名填写，管理员可在调查结果页查看答卷。
3. **投票**。从已发布问卷选择单选题并排列轮次。手机扫描活动二维码后，主持人在电脑后台依次开票、揭晓、结束本轮和切换下一轮。一个浏览器每轮最多计一票。

## 项目结构

- `backend/` 提供 FastAPI 接口、数据库模型和题库文件解析。
- `migrations/` 管理 PostgreSQL 数据结构。
- `frontend/` 包含 Vue 3 管理后台和手机页面，统计图使用 ECharts。

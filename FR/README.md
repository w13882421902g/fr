# 人脸识别 Django 系统

单 Django 进程，五个页面、一条识别主线：

> 登录 → 人脸识别页 → 打开摄像头 → 抓拍 → 后台比对 → 显示结果 → 写入记录

## 页面与路由

| 页面 | 路由 | 说明 |
|---|---|---|
| 登录 | `/login/` | 账号密码登录，登录态存入 session |
| 人员录入 | `/enroll/` | 登记姓名、工号/学号；库底照支持「选择文件上传」或「摄像头直接拍照」，后台提取人脸编码入库 |
| 人脸识别 | `/recognize/` | 浏览器打开摄像头、抓拍，提交后台比对 |
| 结果展示 | `/result/<id>/` | 按记录 id 回看本次识别结果 |
| 识别记录 | `/records/` | 全部识别历史列表 |
| 管理员管理 | `/admins/` | 仅超级管理员可见：新建管理员、删除其他管理员（不能删除当前登录账号） |

## 目录结构

```
E:\FR
├── manage.py
├── requirements.txt
├── fr_project/            # 项目配置
│   ├── settings/          # base / development
│   ├── urls.py
│   ├── wsgi.py
│   ├── templates/          # 五个页面模板
│   └── static/             # css / js / facedb
└── fr/                     # 业务 app
    ├── models.py            # Person 库底人员、RecognizeRecord 识别记录
    ├── face_service.py    # face_recognition 封装：提取编码、比对、阈值判断
    ├── views.py            # 五个页面视图 + 比对 API
    ├── urls.py
    └── admin.py
```

## 本地运行

> 本机 Python 解释器为 `E:\python\python.exe`（3.13），下文命令如 `python` 不可用，请替换为该路径。

1. 安装依赖（已在本机装好 Django 4.2、dlib 20.0.1、face_recognition 1.3.0、Pillow 11.3）：

   ```powershell
   pip install -r requirements.txt
   ```

   > `face_recognition` 依赖 `dlib`；`face_recognition_models` 旧版依赖 `pkg_resources`，
   > 因此 `setuptools` 需保持 `<81`（已写入 requirements）。

2. 初始化数据库（迁移已执行过，换环境时重跑）：

   ```powershell
   python manage.py makemigrations
   python manage.py migrate
   ```

3. 创建管理员。本工程已初始化默认账号：

   - 用户名：`admin`
   - 密码：`admin123`（登录后请尽快在后台修改）

   如需另建账号：`python manage.py createsuperuser`，或重跑 `python init_admin.py`。

4. 启动服务：

   ```powershell
   python manage.py runserver
   ```

5. 浏览器访问 `http://127.0.0.1:8000/`，用管理员账号登录。

## 识别主线实现要点

- **抓拍**：`recognize.html` 调 `getUserMedia` 打开摄像头，`canvas` 截帧转 base64 JPEG。
- **上传比对**：`fr/views.py` 的 `recognize_api` 解码图片 → `face_service.extract_encoding` 提取编码 → 与库内人员编码逐一 `face_distance` 取最近者。
- **阈值**：`settings/base.py` 中 `FACE_MATCH_THRESHOLD = 0.6`，距离 ≤ 阈值判为匹配。
- **入库**：无论成功/未匹配/未检测到人脸，都写一条 `RecognizeRecord`；命中人员关联 `Person`。

## 新增功能说明

### 拍照录入
- 录入页提供「选择文件上传」和「摄像头拍照」两种来源，单选切换。
- 拍照流程：打开摄像头 → 拍照 → 页面预览 → 提交；拍照帧以 base64 随表单提交，后台解码后提取人脸编码并保存照片。
- 未检测到人脸时给出提示，不会写入无效登记记录。

### 摄像头镜像
- 识别页与录入页的摄像头画面默认开启镜像（自拍视角），可通过「镜像画面」复选框切换。
- 预览用 CSS 水平翻转；抓拍/拍照时在 canvas 上同步翻转，保证保存和上传的图片与所见画面一致。

### 管理员管理
- 仅 `is_superuser` 可访问 `/admins/`，普通登录用户看不到导航入口。
- 创建管理员需填写用户名、密码并二次确认；校验用户名非空、两次密码一致、用户名不重复。
- 可删除其他管理员；当前登录账号禁止删除，防止把自己锁在系统外。

## 常见问题

- **摄像头打不开**：浏览器要求 `localhost` 或 HTTPS 环境；确认浏览器已授权摄像头。
- **face_recognition 导入失败**：先确认 dlib 编译环境就绪；未就绪时页面可启动，抓拍比对会在接口返回错误信息。
- **图片不显示**：确认已执行 `migrate`，媒体文件默认存于数据库记录对应的上传目录。

# 简易人脸识别系统（simple-face）

单 Django 进程、五个页面、一条识别主线：
登录 → 人脸识别页 → 打开摄像头 → 抓拍 → 后台比对 → 显示结果 → 写入记录。

## 一、运行环境

| 组件 | 本项目实测版本 |
|---|---|
| Python | 3.13.5 |
| Django | 4.2.30 |
| dlib / face_recognition | 20.0.1 / 1.3.0 |
| MySQL | 9.4（规范要求 8.0+） |
| 驱动 | PyMySQL（通过 `install_as_MySQLdb()` 充当 MySQLdb） |
| 前端 | Bootstrap 5.3.3 + ECharts 5.5.1，已本地化 |

## 二、启动

```bash
# 1. 装依赖
pip install -r requirements.txt

# 2. 建库（字符集务必 utf8mb4）
mysql -uroot -p -e "CREATE DATABASE simple_face DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

# 3. 迁移（数据库连接信息走环境变量，见下表）
python manage.py migrate

# 4. 初始化演示数据（10 名人员 + 账号）
python scripts/init_data.py

# 5. 启动
python manage.py runserver 127.0.0.1:8000
```

浏览器打开 <http://127.0.0.1:8000/>，账号：

- 管理员 `admin / admin123456`
- 普通用户 `demo / demo123456`

> 摄像头需要浏览器授权，必须用 `127.0.0.1` 或 `localhost` 访问（`file://` 或局域网 IP 会被浏览器判定为不安全上下文而拿不到摄像头）。

## 三、配置项（全部可被同名环境变量覆盖）

| 变量 | 默认值 | 说明 |
|---|---|---|
| `DB_NAME` | `simple_face` | 数据库名 |
| `DB_USER` | `root` | 数据库账号 |
| `DB_PASSWORD` | `123qwe` | 数据库密码 |
| `DB_HOST` / `DB_PORT` | `127.0.0.1` / `3306` | 数据库地址 |
| `FACE_MATCH_THRESHOLD` | `0.40` | 距离 ≤ 该值判为识别成功 |
| `FACE_LOW_THRESHOLD` | `0.50` | 介于两阈值之间判为「相似度偏低」 |
| `FACE_MIN_SIZE` | `80` | 人脸框短边小于该值判为「人脸过小」 |
| `FACE_MAX_UPLOAD_MB` | `5` | 上传图片体积上限 |

修改阈值不需要动代码：

```bash
set FACE_MATCH_THRESHOLD=0.38
python manage.py runserver
```

## 四、目录结构

```
simple-face/
├── manage.py
├── simpleface/            # 项目配置：settings / urls / wsgi
├── faceapp/
│   ├── models.py          # Department / Person / FaceFeature / RecognizeLog
│   ├── views/             # pages / person / face / record / stats / account / department
│   ├── utils/             # response（统一 JSON）/ face（检测与比对）
│   ├── templates/         # base / login / recognize / persons / records / dashboard / admins / departments
│   └── static/            # css / js / vendor（Bootstrap、ECharts 本地文件）
├── scripts/
│   ├── init_data.py       # 初始化账号与演示数据
│   ├── check_face.py      # 单图自检（能不能当底库照片）
│   ├── load_face.py       # 批量录入底库
│   ├── verify_match.py    # 1:1 比对
│   └── threshold_sweep.py # 阈值实验（选做 S3）
├── photos/                # 底库原始照片，文件名 = 人员编号
├── media/                 # 上传的人脸照片与抓拍图
└── experiments/           # 选做 S3 的 known / unknown 样本目录
```

## 五、接口一览

统一响应格式：`{"status": true/false, "data": ..., "error": null/"提示"}`。

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/login/` | 登录页 |
| POST | `/logout/` | 退出登录（`LogoutView`，导航栏 POST 表单） |
| GET | `/recognize/`、`/persons/`、`/records/`、`/dashboard/` | 四个功能页 |
| GET | `/admins/` | 账号管理页（仅 `is_staff` 可见） |
| GET | `/departments/` | 部门管理页 |
| GET | `/api/persons/` | 人员分页 + 搜索 |
| POST | `/api/persons/create/` | 新增人员（部门必须已存在于部门字典） |
| POST | `/api/persons/<id>/update/` | 编辑人员 |
| POST | `/api/persons/<id>/delete/` | 删除人员 |
| GET | `/api/persons/<id>/faces/` | 某人已录入的人脸 |
| POST | `/api/persons/<id>/faces/add/` | 上传人脸并提取特征（支持本地上传与摄像头拍照；重新上传覆盖旧特征，一人一份） |
| POST | `/api/faces/<id>/delete/` | 删除该人员的人脸特征 |
| GET/POST | `/api/admins/`、`/api/admins/create/`、`/api/admins/<id>/delete/` | 账号列表 / 新建 / 删除 |
| GET | `/api/departments/` | 部门分页 + 关键词，附各部门人数 |
| GET | `/api/departments/options/` | 人员表单下拉用的启用部门 |
| POST | `/api/departments/create/`、`/api/departments/<id>/update/`、`/api/departments/<id>/delete/` | 部门增改删（改名同步人员档案；有人员的部门不可删） |
| POST | `/api/recognize/` | 抓拍图识别（核心接口） |
| GET | `/api/records/` | 识别记录分页 + 筛选 |
| GET | `/api/records/export/` | 按筛选导出 Excel（选做 S4） |
| GET | `/api/dashboard/` | 看板数据：今日四项指标 + 今日结果分布 + 近 7 天次数（柱状） |

除登录页外，所有页面与接口都要求登录（`@login_required`）；非 GET 接口都要 CSRF token。

## 六、六种判定结果

| result | 触发条件 | 前端提示 |
|---|---|---|
| `success` | 距离 ≤ 0.40 | 识别成功 |
| `low` | 0.40 < 距离 ≤ 0.50 | 相似度偏低，请调整姿态后重试 |
| `unmatched` | 距离 > 0.50，或底库为空 | 数据库中未查询到该人员 |
| `no_face` | 未检测到人脸 | 未检测到人脸，请正对摄像头 |
| `multi_face` | 检测到多于一张人脸 | 检测到多张人脸，请保证画面中只有一人 |
| `too_small` | 人脸框短边 < 80px | 人脸过小，请靠近摄像头 |

无论哪种结果都会写入 `recognize_log` 并保存抓拍图，保证「失败也留痕」。

## 七、脚本用法

```bash
python scripts/check_face.py photos/                  # 目录批量自检
python scripts/check_face.py photos/P001.jpg          # 单张自检
python scripts/load_face.py photos/                   # 按文件名批量录入底库
python scripts/seed_departments.py                    # 补齐部门字典（沿用现有人员部门）
python scripts/verify_match.py photos/P001.jpg photos/P001_2.jpg
python scripts/threshold_sweep.py                     # 选做 S3 阈值实验
```

人脸有两条录入路径：在人员管理里点「人脸」上传本地图片；或在同一弹窗点「打开摄像头拍照」，浏览器请求摄像头权限，取景为镜像画面，点「拍照」把当前帧截成 JPG 直接上传，服务端仍会重新检测人脸数量与尺寸。每个人只保留一张最新底库照片，重新录入会覆盖旧照片（旧文件同步删除）。摄像头要求以 `127.0.0.1` / `localhost` 或 HTTPS 访问，局域网 IP 会被浏览器判定为非安全上下文而禁用 `getUserMedia`。

`experiments/` 结构（S3 用）：

```
experiments/known/P001/1.jpg, 2.jpg        # 同一个人，两两组合算同人距离
experiments/unknown/P001_vs_P002/a.jpg,b.jpg  # 不同人
```

## 八、选做完成情况

| 编号 | 内容 | 状态 |
|---|---|---|
| S1 | 多帧投票识别 | 未做 |
| S2 | 连续识别模式 | 未做 |
| S3 | 阈值实验脚本 | 已实现 `scripts/threshold_sweep.py` |
| S4 | 识别记录导出 Excel | 已实现（记录页「导出当前筛选（Excel）」） |

## 九、演示照片说明

`photos/P001.jpg ~ P010.jpg` 是用于演示的免版权图库人像（Pexels），仅作底库样本。
换成真实人员照片时，把文件命名为对应编号覆盖即可，然后执行 `python scripts/load_face.py photos/`。
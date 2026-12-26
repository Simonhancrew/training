# 训记数据导入和导出 API v3

[知识库](../README.md) · 接口与运行说明

Content-Type: application/json
Accept-Encoding: gzip
Authorization: Bearer <XUNJI_KEY>

仅访问用户明确授权的数据。将日期、ID 和数值替换为实际值。Key 只放在请求头，禁止写入网址、请求体和日志。

写入前展示变更并等待确认，再传 confirmed: true。仅饮食和身体数据支持 dry_run: true 预览，确认后改为 false。训练和个人模板不支持预览。

三台服务器共用一把 Key，每个账号合计每分钟 60 次业务请求。训练按天限频，轻量读取 15 秒、完整读取 30 秒、写入和删除共用 45 秒间隔。其他业务接口间隔 15 秒。预览也占用额度。

所有数据接口使用 HTTPS POST，支持 gzip 响应。压缩请求体时另加 Content-Encoding: gzip，解压后不超过 256 KiB。

成功时读取 res。遇到 429 按 retry_after_ms 等待，请勿自动重试写入。401 请核对 Key，403 请检查会员与开放状态。

## 训练记录

每天最多读取 6 条训练，truncated 为 true 表示结果不完整。删除前先完整读取并向用户确认日期、标题和动作，使用该条的 localid 和 version，每次只删除一条。已完成的组填 done: true，未完成的组填 false。轻量读取可能省略未完成的组，写入后用 include_full_data: true 核对。更新前读完整记录，保留 localid、起止时间和未改动的动作。新建时省略 localid。写入仍限同日最多 4 条，限今天前后 6 个月，每条最多 15 个动作，每个动作最多 20 组。计划只读，先 list，再用返回的 plan_ref 查询最多 92 天。

### 读取训练
POST https://trains.xunjiapp.cn/open/v3/train/query

```json
{
  "datestr": "YYYY-MM-DD",
  "include_full_data": true
}
```

→ res.trains

### 查询动作库
POST https://trains.xunjiapp.cn/open/v3/train/movements

```json
{}
```

→ res.movements

### 写入训练
POST https://trains.xunjiapp.cn/open/v3/train/upsert

```json
{
  "confirmed": true,
  "include_full_data": true,
  "trains": [
    {
      "datestr": "YYYY-MM-DD",
      "title": "上肢",
      "movements": [
        {
          "name": "杠铃卧推",
          "sets": [
            {
              "weight": 40,
              "reps": 8,
              "unit": "kg",
              "done": true
            }
          ]
        }
      ]
    }
  ]
}
```

→ res.trains

### 删除单条训练
POST https://trains.xunjiapp.cn/open/v3/train/delete

```json
{
  "datestr": "YYYY-MM-DD",
  "localid": "<localid>",
  "base_version": "<version>",
  "confirmed": true
}
```

→ res.deleted

### 列出官方计划
POST https://api.xunjiapp.cn/open/v3/plan/query

```json
{
  "action": "list"
}
```

→ res.plans

### 读取计划日程
POST https://api.xunjiapp.cn/open/v3/plan/query

```json
{
  "action": "get",
  "plan_ref": "platform:155",
  "start_date": "YYYY-MM-DD",
  "end_date": "YYYY-MM-DD",
  "include_movements": true
}
```

→ res.days

## 饮食记录

日期限过去 365 天至未来 90 天。先搜食物，用返回的 uniquekey 和每 100 g 的营养值，未知时向用户确认。每天单独提交，默认追加，避免重复提交。套用模板时用列表返回的 ID。

### 读取饮食
POST https://eatings.xunjiapp.cn/open/v3/food/query

```json
{
  "start_date": "YYYY-MM-DD",
  "end_date": "YYYY-MM-DD",
  "include_detail": true
}
```

→ res.days

### 搜索食物
POST https://eatings.xunjiapp.cn/open/v3/food/search

```json
{
  "keyword": "鸡胸肉",
  "limit": 8
}
```

→ res.foods

### 写入饮食
POST https://eatings.xunjiapp.cn/open/v3/food/upsert

```json
{
  "dry_run": true,
  "foods": [
    {
      "date": "YYYY-MM-DD",
      "meal_type": "lunch",
      "name": "鸡胸肉",
      "amount": 150,
      "unit": "g",
      "uniquekey": "<food_id>",
      "ntr": {
        "cal": 165,
        "protein": 31,
        "fat": 3.6,
        "carb": 0
      }
    }
  ]
}
```

→ res.day

### 保存自定义食物
POST https://eatings.xunjiapp.cn/open/v3/food/custom/upsert

```json
{
  "dry_run": true,
  "food": {
    "name": "鸡胸肉",
    "ntr": {
      "cal": 165,
      "protein": 31,
      "fat": 3.6,
      "carb": 0
    },
    "units": []
  }
}
```

→ res.food

### 列出饮食模板
POST https://eatings.xunjiapp.cn/open/v3/food/templates/list

```json
{}
```

→ res.templates

### 套用饮食模板
POST https://eatings.xunjiapp.cn/open/v3/food/templates/apply

```json
{
  "dry_run": true,
  "template_id": 123,
  "datestr": "YYYY-MM-DD",
  "meal_type": "lunch",
  "ratio": 1
}
```

→ res.day

## 身体数据

不传 types 时读取全部指标。体重用 kg，体脂率用 %，围度用 cm，腰围字段为 weist。按日期与指标更新，每次最多 50 项。

### 读取身体数据
POST https://api.xunjiapp.cn/open/v3/body/query

```json
{
  "start_date": "YYYY-MM-DD",
  "end_date": "YYYY-MM-DD",
  "types": [
    "weight",
    "bodyfat"
  ],
  "limit": 100,
  "offset": 0
}
```

→ res.records

### 写入身体数据
POST https://api.xunjiapp.cn/open/v3/body/upsert

```json
{
  "dry_run": true,
  "records": [
    {
      "datestr": "YYYY-MM-DD",
      "type": "weight",
      "value": 72.4
    }
  ]
}
```

→ res.summary

## 个人模板

仅操作 Agent 文件夹。先同步，更新或删除时传 template_id 和最新 base_version。新建用稳定的 client_id，同一请求重试保留 mutation_id。最多 15 个模板，每个 15 个动作，每个动作 20 组。支持官方动作与用户自定义动作（可从 /train/movements 或 /templates/sync 返回的 custom_movements 获取名称和 key）。文件夹已删除时，未经用户同意不得重建。

### 同步模板
POST https://trains.xunjiapp.cn/open/v3/templates/sync

```json
{
  "template_versions": {}
}
```

→ res.templates

### 修改模板
POST https://trains.xunjiapp.cn/open/v3/templates/mutate

```json
{
  "confirmed": true,
  "mutation_id": "<unique_request_id>",
  "upserts": [
    {
      "client_id": "push-a",
      "name": "推 A",
      "movements": [
        {
          "name": "杠铃卧推",
          "sets": [
            {
              "weight": 40,
              "reps": 8,
              "unit": "kg"
            }
          ]
        }
      ]
    }
  ],
  "deletes": []
}
```

→ res.applied
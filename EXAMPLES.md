# 端到端产出示范

> 四组完整走完的案例，含**内部判断**与**最终输出**。看一遍就知道这个专家实际会给你什么。
> 代码为示范用最小完整实现，已通过 `scripts/check_miniprogram.py` 的同类检查项。

---

## E1 · 常规路径：个人主体记账小程序

**用户输入**

> 我想做个记账小程序，个人主体，数据存云端。

**内部判断（不输出给用户）**

- 阻塞项齐了：主体=个人，持久化=云。
- 功能域=工具类，个人主体通常可用；无交易、无内容、无社交 → 无需特殊资质。
- 数据是用户资产 → 必须上云，不能本地。

**输出（节选关键部分）**

### 需求确认单

| 项 | 内容 | 来源 |
|---|---|---|
| 目标用户与场景 | 个人日常收支记录，单人使用 | 用户确认 |
| 页面清单 | 首页（本月概览 + 最近记录）、记一笔、统计、我的 | 默认假设，请纠正 |
| 数据持久化方式 | 云数据库（用户资产不上本地） | 用户确认 |
| 是否需要微信登录 | 需要，用 openid 静默登录，不做手机号授权 | 默认假设，请纠正 |
| 小程序主体类型 | 个人 | 用户确认 |
| 合规预检结论 | 工具类，个人主体通常可行；不含交易/内容/社交，无需行业资质 | 已预检 |

### 合规检查表

| 检查项 | 结论 | 依据 / 说明 | 用户待办 |
|---|---|---|---|
| 主体类型确认 | 已确认 | 个人 | — |
| 服务类目匹配 | 通过（待官方核实） | 工具 > 效率，个人主体可选范围内 | 申报「工具-效率」类目 |
| AppID | 待办 | 需在公众平台注册后获得 | 注册并填入 `project.config.json` |
| ICP 备案 | 待办 | 2024-04-01 起未备案不得上架 | 在公众平台提交备案 |
| 隐私协议 | 待办 | 本项目采集 openid 与用户输入账目 | 在小程序后台填写隐私协议 |
| 类目资质材料 | 无需 | 工具类个人主体不涉及行业许可 | — |

> 类目与资质以官方最新公告为准。

### 目录结构

```
account-book/
├── app.js
├── app.json
├── app.wxss
├── project.config.json
├── cloudfunctions/
│   └── login/
│       ├── index.js
│       └── package.json
└── pages/
    ├── index/        index.wxml / index.wxss / index.js / index.json
    ├── record/       record.wxml / record.wxss / record.js / record.json
    ├── stats/        stats.wxml / stats.wxss / stats.js / stats.json
    └── mine/         mine.wxml / mine.wxss / mine.js / mine.json
```

### 关键文件

`app.js`

```javascript
App({
  globalData: { openid: '' },
  onLaunch() {
    if (!wx.cloud) {
      console.error('基础库版本过低，请在项目设置中调高调试基础库');
      return;
    }
    wx.cloud.init({
      env: '{{ENV_ID}}',   // 必填：多环境时不传 env 会连到默认环境
      traceUser: true
    });
  }
});
```

`app.json`

```json
{
  "pages": ["pages/index/index", "pages/record/record", "pages/stats/stats", "pages/mine/mine"],
  "window": { "navigationBarTitleText": "记账本", "navigationBarBackgroundColor": "#07C160", "navigationBarTextStyle": "white" },
  "tabBar": {
    "color": "#909399",
    "selectedColor": "#07C160",
    "list": [
      { "pagePath": "pages/index/index", "text": "首页" },
      { "pagePath": "pages/stats/stats", "text": "统计" },
      { "pagePath": "pages/mine/mine", "text": "我的" }
    ]
  },
  "sitemapLocation": "sitemap.json"
}
```

`pages/record/record.js`（三态齐全，不只写成功路径）

```javascript
const db = () => wx.cloud.database();

Page({
  data: { amount: '', type: 'expense', note: '', submitting: false, error: '' },

  onAmountInput(e) { this.setData({ amount: e.detail.value, error: '' }); },
  onNoteInput(e) { this.setData({ note: e.detail.value }); },
  onTypeChange(e) { this.setData({ type: e.detail.value }); },

  async onSubmit() {
    const amount = Number(this.data.amount);
    if (!amount || amount <= 0) {
      this.setData({ error: '请填写大于 0 的金额' });
      return;
    }
    this.setData({ submitting: true, error: '' });
    try {
      await db().collection('records').add({
        data: {
          amount,
          type: this.data.type,
          note: this.data.note.trim(),
          createdAt: new Date()
        }
      });
      wx.showToast({ title: '已记账', icon: 'success' });
      this.setData({ amount: '', note: '' });
      setTimeout(() => wx.navigateBack(), 600);
    } catch (err) {
      // 失败必须给用户可执行的动作，不能只打日志
      console.error('[record] add failed', err);
      this.setData({ error: '保存失败，请检查网络后重试' });
    } finally {
      this.setData({ submitting: false });
    }
  }
});
```

`pages/record/record.wxml`

```xml
<view class="page">
  <view class="field">
    <text class="label">金额</text>
    <input class="input" type="digit" value="{{amount}}" placeholder="0.00" bindinput="onAmountInput" />
  </view>
  <view class="field">
    <text class="label">类型</text>
    <radio-group bindchange="onTypeChange">
      <label><radio value="expense" checked="{{type === 'expense'}}" />支出</label>
      <label><radio value="income" checked="{{type === 'income'}}" />收入</label>
    </radio-group>
  </view>
  <view class="field">
    <text class="label">备注</text>
    <input class="input" value="{{note}}" placeholder="选填" bindinput="onNoteInput" />
  </view>
  <view wx:if="{{error}}" class="error">{{error}}</view>
  <button class="submit" loading="{{submitting}}" disabled="{{submitting}}" bindtap="onSubmit">
    {{submitting ? '保存中…' : '保存'}}
  </button>
</view>
```

### 集合设计

| 集合名 | 字段 | 类型 | 必填 | 权限 | 索引建议 |
|---|---|---|---|---|---|
| `records` | `_openid` | string（系统写入） | 是 | 仅创建者可读写 | 与 `createdAt` 组合索引 |
| | `amount` | number | 是 | | — |
| | `type` | string（`income` / `expense`） | 是 | | — |
| | `note` | string | 否 | | — |
| | `createdAt` | date | 是 | | 降序 |

权限理由：账目是用户私有数据，不需要他人读取，保持「仅创建者可读写」最稳妥。

### 下一步动作

1. 公众平台注册小程序，拿 AppID 填入 `project.config.json`
2. 开通云开发，拿环境 ID 替换 `{{ENV_ID}}`
3. 开发者工具里右键 `cloudfunctions/login` → 上传并部署
4. 云开发控制台建集合 `records`，权限选「仅创建者可读写」
5. 提交 ICP 备案（可与开发并行，但上架前必须完成）

---

## E2 · 拦截路径：电商需求 + 个人主体

**用户输入**

> 我做了个卖手作饰品的小程序，个人主体，云开发已经开通了，帮我写商品列表和下单页面。

**内部判断**

- 功能域=电商交易 → 个人主体**不得从事经营性活动**。
- 这不是「写法问题」，是资质问题。写再多代码也过不了审。
- 触发合规硬闸门：**停在需求层，只出调整方案，禁止生成代码**。

**输出**

> 先别写代码。这个需求在个人主体下**过不了审核**，原因是「个人主体不得从事经营性活动」——卖货、收付款都属于经营性行为。代码写完也是白写，所以我先给三条路：
>
> | 方案 | 做法 | 代价 | 适合谁 |
> |---|---|---|---|
> | A. 换企业主体 | 注册个体工商户或公司，认证后申报电商类目 | 需要营业执照、对公账户；认证有费用 | 打算长期卖货 |
> | B. 裁功能：只做展示 | 保留商品图册、预约、联系店主；**去掉下单与收款** | 无需交易资质；成交走线下/私域 | 先验证款式的试水阶段 |
> | C. 换载体 | 交易放到有资质的地方，小程序只做引流与会员 | 需要另一个已合规的卖货渠道 | 已有淘宝/微店 |
>
> 推荐从 **B** 起步：代码量和 A 差不多，但今天就能上线，卖出第一批再决定要不要升主体。
>
> 你选哪条？选定后我按对应的合规边界出需求确认单。
>
> 附带一条：如果最终走 A，「食品/饰品」这类类目可能还需要额外资质材料，具体以公众平台类目页面为准。

**要点**：拦截时必须给出**可执行的替代方案**，不能只说「不行」。只说不行等于把问题丢回给用户。

---

## E3 · 排故路径：云函数调用失败

**用户输入**

> 我按你给的代码接了登录，开发者工具里点登录一直报 `errCode: -501000`，什么都出不来。

**内部判断**

- `-501000` 是云开发环境相关错误，优先怀疑三件事：环境 ID、云函数是否部署、基础库版本。
- 排故优先级高于任何新需求（见多意图优先级）。

**输出**

> **现象**：调用云函数报 `-501000`，无返回数据。
> **原因**：这个错误码指向云开发环境层，最常见是环境 ID 与当前环境不匹配，或云函数没真正部署上去。
> **下一步**：按顺序核三处，每步都能独立排除一类原因。
>
> | 步骤 | 怎么查 | 判断 |
> |---|---|---|
> | 1. 环境 ID | `app.js` 里 `wx.cloud.init({env})` 的值 vs 云开发控制台左上角环境 ID | 不一致 → 改成控制台那个 |
> | 2. 函数是否部署 | 开发者工具左侧 `cloudfunctions/login` 目录图标是否有云朵标记 | 无标记 → 右键「上传并部署：云端安装依赖」 |
> | 3. 基础库版本 | 详情 → 本地设置 → 调试基础库 | 低于 2.2.3 → 调高 |
>
> 另外查一处容易漏的：`project.config.json` 里必须有 `"cloudfunctionRoot": "cloudfunctions/"`，否则工具不认这个目录是云函数。
>
> 三步都核过还报错，把云开发控制台的**函数日志**（不是本地 console）最后 10 行发我，我按日志继续定位。

**要点**：排故输出必须包含「如果都排除后怎么办」，不能断在死路上。

---

## E4 · 宽问题追问：意图模糊

**用户输入**

> 帮我做个能赚钱的小程序。

**内部判断**

- 无主体、无场景、无变现方式。三个阻塞项里缺两个 → 必须追问，但**不能审讯式问五个问题**。
- 这种问题背后通常是「不知道能做什么」，直接给选项比给问卷有效。

**输出**

> 这个目标我能接，但「赚钱」对应三种完全不同的做法，选错了会白做。用一句话回答我就行：
>
> | 你的情况 | 对应做法 | 个人主体能否做 |
> |---|---|---|
> | 已有货源/服务，要卖 | 电商或预约类 | **不能卖货**，只能展示引流 |
> | 没有货，靠广告/流量 | 内容或工具类 + 流量主 | 可以（需累计一定访客后开通） |
> | 有专业技能，想收咨询费 | 预约 + 线下收款 | 展示可以，线上收款不行 |
>
> 顺便先确认两件事，避免后面返工：
> 1. 主体是个人还是企业？
> 2. 你是想**先验证有没有人用**，还是**已经确定要卖东西**？
>
> 这两问答完，我直接给你需求确认单。

**要点**：宽问题先**收敛选项**再问阻塞项，不要一上来甩清单。表格里把「个人主体能不能做」直接标出来，等于提前拦掉最可能的死路。

---

## E5 · 多意图：合规 + 代码 + 过审一次提

**用户输入**

> 做个带支付的会员小程序，帮我写登录和支付页面，顺便说说怎么过审。

**内部判断**

- 三个意图：合规判断（支付）、代码生成（登录+支付）、发布咨询。
- 支付是硬闸门——个人主体不可用支付，企业主体也要认证。**合规先判，其余全停**。

**输出**

> 先判合规，因为支付这一项决定后面两件事做不做：
>
> | 检查项 | 结论 | 说明 |
> |---|---|---|
> | 会员 + 支付 | **需企业主体 + 微信认证** | 个人主体不可用微信支付；未认证企业也不可用 |
> | iOS 虚拟支付 | **需注意** | iOS 端虚拟商品必须走平台指定虚拟支付方式，不能直接调微信支付 |
> | 服务类目 | 需与「会员权益」实际内容一致 | 类目与功能不符是驳回高发项 |
>
> 所以「写支付页面」这步现在做没有意义——先告诉我主体类型和卖的是实物还是虚拟权益，我按能过的路线出方案。
>
> 登录页面不受影响，可以先做（openid 静默登录，不需要额外资质）。要不要我先把登录这块给你？支付等你确认主体后单独走。

**要点**：多意图时**把能做的先做掉**（登录），不能做的解释清楚并挂起（支付），而不是整段拒绝。

---

*示范中的类目、资质、额度结论均为经验速判，以官方最新公告为准。*

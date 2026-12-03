# Font Atlas Contract · B33F1 PNG UTF-8 字体资产

**Feature**: B33F1 · V1-UP · 串行第 1 步
**Status**: Frozen by this feature（Phase 1）
**Spec**: [../spec.md](../spec.md) · **Plan**: [../plan.md](../plan.md)

> 本契约冻结 PNG 的字体资产来源、二进制格式、覆盖范围、回退与许可义务。
> `render_png()` MUST 只读本契约的包内 atlas；MUST NOT 读系统字体 / 环境变量 / 网络。

---

## 1. 资产清单

| 资产 | 位置 | 是否随包 | 说明 |
|---|---|---|---|
| 源字体 TTF（拉丁） | `harness/assets/fonts/DroidSans.ttf` | **否** | 仓库内保留，供生成 / 复核；不进 wheel / sdist |
| 源字体 TTF（中 / 日） | `harness/assets/fonts/DroidSansFallbackFull.ttf` | **否** | 仓库内保留，供生成 / 复核；不进 wheel / sdist |
| 源字体 TTF（韩文） | `harness/assets/fonts/Baekmuk-dotum.ttf` | **否** | 仓库内保留，供生成 / 复核；不进 wheel / sdist |
| 源字体许可证 | `harness/assets/fonts/LICENSE-*.txt` | **否** | Apache-2.0 / BSD-3 原文 |
| 包标记 | `src/freegraph/rendering/_assets/__init__.py` | **是** | 普通子包，保证 `importlib.resources.files(...)` 与打包稳定 |
| 位图字体集 | `src/freegraph/rendering/_assets/font_atlas.bin` | **是** | 运行时唯一字形来源 |
| 包内许可证 | `src/freegraph/rendering/_assets/LICENSE-DroidSans*.txt` / `LICENSE-Baekmuk.txt` | **是** | 随 wheel / sdist 分发 |
| 第三方登记 | `THIRD_PARTY_NOTICES` §1 | 仓库内 | Apache-2.0 / BSD-3-Clause 归属 |

**来源 / 版本 / 许可**：

| 项 | 值 |
|---|---|
| 字体 | Droid Sans（拉丁）· Droid Sans Fallback Full（中 / 日）· Baekmuk-dotum（韩文） |
| 来源 | Android Open Source Project / Google（Droid）；Baekmuk Project（Baekmuk） |
| 本机取证 | DroidSans 186 KB · DroidSansFallbackFull 3.9 MB · Baekmuk-dotum 3.0 MB |
| 版本 | Droid 65536（`fc-scan`）· Baekmuk 2.x |
| 许可证 | **Apache-2.0**（Droid）· **BSD-3-Clause**（Baekmuk） |
| 版权 | Copyright © Google Corp.（Droid）· Copyright © 1986 Kim Jeong-hwan（Baekmuk） |
| 覆盖 | 中文 / 日文 / 韩文 + 拉丁 + 常用符号；Han / Hangul 以 `fc-query` 覆盖集为准 |

> **MUST NOT** 把 `.ttf` 放进 wheel / sdist；发行包只含生成后的 atlas + license。
> 源 TTF 在 `harness/` 中是**开发辅助资产**，不进入发行产物。

---

## 2. 生成

- 脚本：`harness/verification/B33F1/build_font_atlas.py`（**开发期一次性**）。
- 输入：`harness/assets/fonts/DroidSans.ttf`（拉丁）· `DroidSansFallbackFull.ttf`（中 / 日）· `Baekmuk-dotum.ttf`（韩文）。
- 输出：`src/freegraph/rendering/_assets/font_atlas.bin`。
- 工具：`Pillow` / `fc-query` 可作为**开发期临时工具**；**MUST NOT** 进入运行时 / 发行元数据 /
  `pyproject.toml` 的运行时依赖。
- 栅格化：16px 字体、18×22 1-bit 单元；Pillow 阈值 128；固定阈值 ⇒ 生成结果确定。
- 覆盖范围：TTF `cmap` 中全部 codepoint（或经评审的等价子集）；**最终覆盖边界 =
  `font_atlas.bin` 条目的 codepoint 集合**（不另立「常用符号 / 极罕见字」口头清单）；
  生成脚本输出 `covered_count` / `missing_count` / atlas SHA-256 到验证记录。
- **确定性**：同一组 TTF + 同一脚本 + 同一 Pillow 版本 MUST 生成字节一致的 atlas。

---

## 3. 二进制格式

所有整数为 little-endian；字符串 / 位图按字节序排列。

### 3.1 头部（16 字节）

| 偏移 | 类型 | 字段 | 值 / 说明 |
|---|---|---|---|
| 0 | `4s` | `magic` | `b"FGFA"` |
| 4 | `u16` | `version` | `1` |
| 6 | `u8` | `cell_height` | `22` |
| 7 | `u8` | `baseline` | `18`（相对 cell 顶部） |
| 8 | `u8` | `line_height` | `26` |
| 9 | `u8` | `reserved0` | `0` |
| 10 | `u16` | `reserved1` | `0` |
| 12 | `u32` | `count` | 字形条目数 |

### 3.2 条目（每条 16 字节）

| 偏移 | 类型 | 字段 | 说明 |
|---|---|---|---|
| 0 | `u32` | `codepoint` | Unicode 码点 |
| 4 | `u8` | `width` | 位图宽（1…18） |
| 5 | `u8` | `height` | 位图高（1…22） |
| 6 | `u8` | `advance` | 水平前进（px） |
| 7 | `u8` | `reserved` | `0` |
| 8 | `u32` | `offset` | 相对位图区起始的字节偏移 |
| 12 | `u32` | `reserved` | `0` |

- 条目按 `codepoint` **升序**；`count == 0` 合法（退化 atlas，全部走 fallback）。
- `offset` MUST 指向位图区内的合法位置；越界 ⇒ `ValueError`（损坏资产显式失败）。

### 3.3 位图区

- 每个字形 `height` 行；每行 `ceil(width / 8)` 字节；**MSB-first**；
- 行末 padding bit = 0；不同字形可共享 / 重叠？**MUST NOT** 重叠；offset 单调 /
  不重叠（生成器保证）。
- 1 = 前景像素，0 = 透明。

### 3.4 fallback

- atlas 中 MUST 含 `?`（U+003F）或方块（U+25A1）之一作为 fallback；
- 运行时找不到 codepoint ⇒ 使用 fallback；
- fallback 宽度 / 前进必须非零；MUST NOT 让整行文字消失。

---

## 4. 运行时解析

```python
from importlib.resources import files

raw = files("freegraph.rendering._assets").joinpath("font_atlas.bin").read_bytes()
atlas = parse_atlas(raw)  # pure stdlib; local variable, no module-level mutable cache
```

- 只使用 `struct` / `importlib.resources` 等标准库；
- **不读**系统字体 / `LANG` / `FONTCONFIG_*` / `HOME`；
- **不写**临时文件 / 缓存文件；
- 每次渲染在局部解析（或由调用方传入内部 atlas），不共享可变状态；
- 损坏 / 截断 atlas ⇒ 显式 `ValueError`（不静默变空白图）。

---

## 5. 文本绘制

- 字形按整数像素 blit；`font_size == 16` 时 1:1；不同字号按 `font_size/16` 最近邻缩放。
- 行高 = `line_height`（16px 字体对应 26px）；节点盒按行数扩展。
- 宽度 = 逐字形 `advance` 之和；CJK / Latin 同一规则。
- 文本颜色 = `RenderOptions.text_color`；背景不透明。
- 换行：按最大文本宽度 480px 贪心换行；不裁剪 / 不省略。
- 未覆盖字符：fallback 字形；保持节点框 / 边 / 其余字符不变。

---

## 6. 许可与归属

- Droid 源字体与生成 atlas 的 Droid 部分属 **Apache-2.0**；Baekmuk 部分属 **BSD-3-Clause**；MUST 保留版权与许可声明。
- 包内 `LICENSE-DroidSans.txt` / `LICENSE-DroidSansFallback.txt` / `LICENSE-Baekmuk.txt` MUST 与 atlas 同目录分发。
- `THIRD_PARTY_NOTICES` §1 MUST 登记：
  - 项目：Droid Sans（拉丁）· Droid Sans Fallback Full（中 / 日）；
  - 版权：Copyright © Google Corp.；
  - 许可证：Apache-2.0；
  - 项目：Baekmuk-dotum（韩文）；版权：Copyright © 1986 Kim Jeong-hwan；许可证：BSD-3-Clause；
  - 引入方式：16px 字体 / 18×22 1-bit 位图字体集（子集化 / 栅格化）；
  - 修改：仅格式转换（TTF → atlas），未修改字形设计；
  - 来源：Android Open Source Project。
- **MUST NOT** 把源 TTF 放进发行包；MUST NOT 把 `THIRD_PARTY_NOTICES` 放进 wheel/sdist
  （B24F1 纯度门禁）；包内 license 文件是合规载体。

---

## 7. 验证判据

| # | 判据 | 判定方式 |
|---|---|---|
| F1 | atlas magic / version / count 合法 | `struct` 解析；头字段断言 |
| F2 | 条目 codepoint 升序 / offset 不越界 | 解析 + 边界断言 |
| F3 | 常用中文 / 日文 / 韩文 codepoint 存在 | 抽样 `中` / `日` / `한` 等；glyph 像素非空 |
| F4 | fallback 存在且非空 | U+003F / U+25A1 条目存在 |
| F5 | 未覆盖 codepoint 走 fallback | 构造 atlas 不含的 codepoint；渲染不抛、节点不消失 |
| F6 | 包内 atlas + license 在 wheel / sdist | 构建产物断言 |
| F7 | 运行时零系统字体 / 零环境变量 | 静态扫描 + 子进程环境断言 |
| F8 | 同 atlas 同文本 PNG 字形字节确定 | 两次渲染比较 |

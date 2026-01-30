# Parquet to JSONL 转换工具使用说明

## 简介

`parquet_to_jsonl_with_images.py` 是一个专门为 NeurIPS 数据集设计的 Parquet 到 JSONL 格式转换工具。该工具能够处理包含二进制图像数据和 NumPy 数组的 Parquet 文件,并将其转换为易于使用的 JSONL 格式。

### 主要特性

- ✅ 支持 NeurIPS 数据集的特殊格式(图像、摘要等)
- ✅ 正确处理二进制图像数据(自动 Base64 编码)
- ✅ 处理 NumPy 数组和特殊数据类型
- ✅ 支持单文件转换和批量转换
- ✅ 支持多种压缩格式(gzip、bz2、xz、zstd)
- ✅ 提供详细的转换过程信息
- ✅ 自动创建输出目录

## 环境要求

### Python 版本
- Python 3.6+

### 依赖库

```bash
pip install pandas pyarrow numpy
```

#### 依赖说明

| 库 | 用途 | 必需 |
|---|---|---|
| pandas | 数据读取和处理 | ✅ 是 |
| pyarrow | Parquet 文件格式支持 | ✅ 是 |
| numpy | NumPy 数组处理 | ✅ 是 |
| gzip/bz2/xz/zstd | 输出文件压缩(可选) | ❌ 否 |

## 快速开始

### 1. 安装依赖

```bash
pip install pandas pyarrow numpy
```

### 2. 基本使用

```bash
# 转换单个文件
python parquet_to_jsonl_with_images.py train-00000-of-00016.parquet output.jsonl

# 批量转换
python parquet_to_jsonl_with_images.py --batch "train-*.parquet" --output-dir train_jsonl
```

## 使用方法

### 单文件转换

#### 基本用法

```bash
python parquet_to_jsonl_with_images.py <输入文件.parquet> <输出文件.jsonl>
```

#### 示例

```bash
# 转换单个训练文件
python parquet_to_jsonl_with_images.py train-00000-of-00016.parquet train_00000.jsonl

# 转换验证文件
python parquet_to_jsonl_with_images.py validation-00000-of-00002.parquet validation_00000.jsonl

# 转换测试文件
python parquet_to_jsonl_with_images.py test-00000-of-00004.parquet test_00000.jsonl
```

### 带压缩的转换

#### Gzip 压缩(推荐)

```bash
python parquet_to_jsonl_with_images.py input.parquet output.jsonl.gz --compression gzip
```

#### 其他压缩格式

```bash
# Bzip2 压缩(压缩率更高,速度较慢)
python parquet_to_jsonl_with_images.py input.parquet output.jsonl.bz2 --compression bz2

# XZ 压缩(压缩率最高,速度最慢)
python parquet_to_jsonl_with_images.py input.parquet output.jsonl.xz --compression xz

# Zstandard 压缩(需要额外安装库)
python parquet_to_jsonl_with_images.py input.parquet output.jsonl.zst --compression zstd
```

#### 压缩格式对比

| 格式 | 压缩率 | 速度 | 兼容性 | 推荐场景 |
|---|---|---|---|---|
| 无压缩 | N/A | 最快 | 最好 | 开发测试 |
| gzip | 中等 | 快 | 很好 | 生产环境推荐 |
| bz2 | 高 | 慢 | 好 | 存储受限 |
| xz | 很高 | 很慢 | 中等 | 长期存储 |
| zstd | 中高 | 很快 | 中等 | 大数据量 |

### 批量转换

#### 基本批量转换

```bash
# 转换所有训练文件
python parquet_to_jsonl_with_images.py --batch "train-*.parquet" --output-dir train_jsonl

# 转换所有验证文件
python parquet_to_jsonl_with_images.py --batch "validation-*.parquet" --output-dir validation_jsonl

# 转换所有测试文件
python parquet_to_jsonl_with_images.py --batch "test-*.parquet" --output-dir test_jsonl
```

#### 带压缩的批量转换

```bash
# 使用 gzip 压缩批量转换
python parquet_to_jsonl_with_images.py --batch "*.parquet" --output-dir all_jsonl --compression gzip

# 使用 bz2 压缩
python parquet_to_jsonl_with_images.py --batch "train-*.parquet" --output-dir train_jsonl --compression bz2
```

#### 批量转换输出规则

输出文件名自动生成:
- 无压缩:`<原文件名>.jsonl`
- 有压缩:`<原文件名>.jsonl.<压缩格式>`

例如:
```
train-00000-of-00016.parquet → train-00000-of-00016.jsonl
train-00000-of-00016.parquet → train-00000-of-00016.jsonl.gz (使用 --compression gzip)
```

### 查看帮助信息

```bash
# 显示完整帮助
python parquet_to_jsonl_with_images.py --help

# 显示版本信息
python parquet_to_jsonl_with_images.py --version
```

## 命令行参数详解

### 位置参数(单文件模式)

| 参数 | 说明 | 必需 |
|---|---|---|
| `input_file` | 输入的 Parquet 文件路径 | 单文件模式时必需 |
| `output_file` | 输出的 JSONL 文件路径 | 单文件模式时必需 |

### 可选参数

| 参数 | 短参数 | 说明 | 默认值 |
|---|---|---|---|
| `--batch` | `-b` | 批量转换的 glob 模式(如 "*.parquet") | 无 |
| `--output-dir` | `-o` | 批量转换的输出目录 | `jsonl_output` |
| `--compression` | `-c` | 压缩格式:gzip/bz2/xz/zstd | 无 |
| `--version` | | 显示版本信息 | |
| `--help` | `-h` | 显示帮助信息 | |

## 数据处理说明

### NeurIPS 数据集结构

NeurIPS 数据集通常包含以下字段:

| 字段名 | 类型 | 说明 |
|---|---|---|
| `id` | string | 记录唯一标识符 |
| `image` | array[bytes] | 图像数据的数组(PNG 格式) |
| `page_number` | array[int] | 页码数组 |
| `summaries` | array[string] | 文本摘要数组 |
| 其他字段 | various | 其他元数据字段 |

### 数据转换规则

#### 1. `id` 字段
- 保持为字符串格式
- NaN 值转换为 `null`

#### 2. `image` 字段
- NumPy 数组 → Python 列表
- 二进制图像数据 → Base64 编码字符串
- 保留数组结构

**转换示例:**
```python
# 原始数据
image: ndarray([b'\x89PNG\r\n\x1a\n...', ...])

# 转换后
image: ["iVBORw0KGgoAAAANSUhEUg...", ...]
```

#### 3. `page_number` 字段
- NumPy 整数数组 → Python 整数列表
- NaN 值转换为 `null`

#### 4. `summaries` 字段
- NumPy 字符串数组 → Python 字符串列表
- NaN 值转换为 `null`

#### 5. 其他字段
- NumPy 标量 → Python 原生类型
- NumPy 数组 → Python 列表
- Bytes → Base64 编码字符串
- NaN → `null`

## 使用示例

### 示例 1:转换单个训练文件

```bash
python parquet_to_jsonl_with_images.py train-00000-of-00016.parquet output/train_00000.jsonl
```

**输出示例:**
```
Reading Parquet file: train-00000-of-00016.parquet
Data shape: (1000, 5)
Columns: ['id', 'image', 'page_number', 'summaries', 'metadata']

Sample data inspection:

Record 1:
  id: str = 'neurips_2023_001'
  image: List[3] of bytes (first: 24567 bytes, starts with: b'\x89PNG\r\n\x1a\n...'...)
  page_number: List[3] items
  summaries: List[3] items
  metadata: str = 'Some metadata...'

Sample record 1: {"id": "neurips_2023_001", "image": "List[3 images, first: 32744 chars]", "page_number": "List[3 items]", "summaries": "List[3 items]", "metadata": "Some metadata..."}

Successfully converted 1000 records
Output saved to: output/train_00000.jsonl
Output file size: 45.23 MB
```

### 示例 2:批量转换所有训练集并压缩

```bash
python parquet_to_jsonl_with_images.py --batch "train-*.parquet" --output-dir jsonl/train --compression gzip
```

**输出示例:**
```
Found 16 files to convert:
  - train-00000-of-00016.parquet
  - train-00001-of-00016.parquet
  ...
  - train-00015-of-00016.parquet

============================================================
Converting: train-00000-of-00016.parquet -> jsonl/train/train-00000-of-00016.jsonl.gz
============================================================
Reading Parquet file: train-00000-of-00016.parquet
...
Successfully converted 1000 records
Output saved to: jsonl/train/train-00000-of-00016.jsonl.gz
Output file size: 12.34 MB

...(继续处理其他文件)

============================================================
Batch conversion complete: 16/16 files converted successfully
============================================================
```

### 示例 3:验证集转换

```bash
# 创建输出目录
mkdir -p jsonl/validation

# 转换所有验证文件
python parquet_to_jsonl_with_images.py --batch "validation-*.parquet" --output-dir jsonl/validation --compression gzip
```

### 示例 4:测试集转换(最高压缩率)

```bash
# 使用 xz 压缩获得最大压缩率
python parquet_to_jsonl_with_images.py --batch "test-*.parquet" --output-dir jsonl/test --compression xz
```

## 输出文件格式

### JSONL 格式说明

每行是一个独立的 JSON 对象,包含转换后的记录。

**示例记录:**
```json
{"id": "neurips_2023_001", "image": ["iVBORw0KGgoAAAANSUhEUgAA...", "iVBORw0KGgoAAAANSUhEUgBB..."], "page_number": [1, 2, 3], "summaries": ["Abstract text...", "Main content...", "Conclusion..."], "metadata": "Additional info"}
{"id": "neurips_2023_002", "image": ["iVBORw0KGgoAAAANSUhEUgCC..."], "page_number": [1], "summaries": ["Another abstract..."], "metadata": "More info"}
```

### 读取输出文件

#### Python 示例

```python
import json

# 读取 JSONL 文件
with open('output.jsonl', 'r', encoding='utf-8') as f:
    for line in f:
        record = json.loads(line)
        print(f"ID: {record['id']}")
        print(f"Images: {len(record['image'])} images")
        print(f"Pages: {record['page_number']}")
        print(f"Summaries: {len(record['summaries'])} summaries")

# 读取压缩的 JSONL 文件
import gzip

with gzip.open('output.jsonl.gz', 'rt', encoding='utf-8') as f:
    for line in f:
        record = json.loads(line)
        # 处理记录...
```

#### Pandas 示例

```python
import pandas as pd

# 读取 JSONL 文件
df = pd.read_json('output.jsonl', lines=True)

# 查看数据
print(df.head())
print(f"Total records: {len(df)}")

# 访问图像数据
first_record_images = df.iloc[0]['image']
print(f"First record has {len(first_record_images)} images")

# 解码图像(如果需要)
import base64

image_bytes = base64.b64decode(first_record_images[0])
with open('image.png', 'wb') as f:
    f.write(image_bytes)
```

## 常见问题

### Q1: 如何处理内存不足的问题?

**A:** 对于大型文件,可以考虑:
1. 使用批量转换模式处理单个文件
2. 增加系统可用内存
3. 使用压缩减少输出文件大小

### Q2: 图像数据为什么要 Base64 编码?

**A:** JSON 格式不支持二进制数据,Base64 编码将二进制转换为可打印的 ASCII 字符串,便于在 JSON 中存储和传输。

### Q3: 如何验证转换是否成功?

**A:** 工具会输出转换记录数和文件大小。可以额外检查:
```bash
# 查看文件行数(应该等于记录数)
wc -l output.jsonl

# 查看前几条记录
head -n 2 output.jsonl | python -m json.tool
```

### Q4: 可以转换其他 Parquet 文件吗?

**A:** 该工具专门为 NeurIPS 数据集设计,处理了特定的字段结构。对于其他 Parquet 文件,可能需要修改 `process_neurips_record()` 函数。

### Q5: 转换速度如何提升?

**A:**
1. 使用 SSD 存储提高 I/O 速度
2. 增加系统内存
3. 考虑使用多进程并行处理(需要修改脚本)

### Q6: 如何处理损坏的 Parquet 文件?

**A:** 工具会捕获异常并显示错误信息。如果文件损坏:
```bash
# 验证 Parquet 文件
python -c "import pandas as pd; df = pd.read_parquet('file.parquet'); print(df.shape)"
```

### Q7: 压缩格式如何选择?

**A:**
- **开发测试**:无压缩(最快)
- **生产环境**:gzip(速度和压缩率平衡)
- **存储受限**:bz2 或 xz(高压缩率)
- **频繁读写**:gzip(兼容性好)

## 性能参考

### 转换速度(参考值)

| 文件大小 | 记录数 | 无压缩 | gzip | bz2 |
|---|---|---|---|---|
| 100 MB | 1000 | ~5秒 | ~8秒 | ~15秒 |
| 1 GB | 10000 | ~50秒 | ~80秒 | ~150秒 |

### 压缩效果(参考值)

| 原始大小 | gzip | bz2 | xz |
|---|---|---|---|
| 100 MB | ~15 MB | ~10 MB | ~8 MB |
| 1 GB | ~150 MB | ~100 MB | ~80 MB |

*注:实际效果取决于数据特征*

## 高级用法

### 1. 结合其他工具使用

```bash
# 转换后立即进行数据处理
python parquet_to_jsonl_with_images.py input.parquet output.jsonl && \
python process_data.py output.jsonl

# 转换并统计
python parquet_to_jsonl_with_images.py input.parquet output.jsonl && \
wc -l output.jsonl
```

### 2. 并行批量转换

```bash
# 使用 GNU Parallel
ls train-*.parquet | parallel -j 4 \
  'python parquet_to_jsonl_with_images.py {} {.}.jsonl --compression gzip'
```

### 3. 转换后直接使用

```python
# 在 Python 中直接使用转换后的数据
import json
import subprocess

# 转换
subprocess.run(['python', 'parquet_to_jsonl_with_images.py',
                'input.parquet', 'output.jsonl'])

# 立即使用
with open('output.jsonl') as f:
    for line in f:
        record = json.loads(line)
        # 处理数据...
```

## 故障排除

### 错误 1:`FileNotFoundError`

```
Error: Input file 'xxx.parquet' does not exist.
```

**解决方案:**
- 检查文件路径是否正确
- 使用相对或绝对路径
- 确认文件确实存在

### 错误 2:`ImportError`

```
ModuleNotFoundError: No module named 'pyarrow'
```

**解决方案:**
```bash
pip install pandas pyarrow numpy
```

### 错误 3:内存错误

```
MemoryError: Unable to allocate array
```

**解决方案:**
- 关闭其他程序释放内存
- 处理较小的文件
- 增加系统交换空间

### 错误 4:权限错误

```
PermissionError: [Errno 13] Permission denied: 'output.jsonl'
```

**解决方案:**
- 检查输出目录的写权限
- 使用有权限的目录
- Linux/Mac: 使用 `sudo`(不推荐)

## 最佳实践

### 1. 文件组织

```
project/
├── parquet/              # 原始 Parquet 文件
│   ├── train-*.parquet
│   ├── validation-*.parquet
│   └── test-*.parquet
├── jsonl/                # 转换后的 JSONL 文件
│   ├── train/
│   ├── validation/
│   └── test/
└── scripts/              # 脚本和文档
    ├── parquet_to_jsonl_with_images.py
    └── README_parquet_to_jsonl.md
```

### 2. 转换流程

1. **先测试单个文件**
   ```bash
   python parquet_to_jsonl_with_images.py train-00000-of-00016.parquet test_output.jsonl
   ```

2. **验证输出正确性**
   ```bash
   head -n 1 test_output.jsonl | python -m json.tool
   ```

3. **批量转换**
   ```bash
   python parquet_to_jsonl_with_images.py --batch "train-*.parquet" --output-dir jsonl/train --compression gzip
   ```

4. **检查转换结果**
   ```bash
   ls -lh jsonl/train/
   ```

### 3. 压缩选择建议

- **训练数据**:gzip(平衡速度和大小)
- **验证数据**:gzip(频繁访问)
- **测试数据**:xz 或 bz2(长期存储)

### 4. 验证转换完整性

```bash
# 检查所有文件是否转换成功
python -c "
import pandas as pd
import json

parquet_file = 'train-00000-of-00016.parquet'
jsonl_file = 'train-00000-of-00016.jsonl'

# 读取 Parquet 记录数
df = pd.read_parquet(parquet_file)
parquet_count = len(df)

# 读取 JSONL 记录数
with open(jsonl_file) as f:
    jsonl_count = sum(1 for _ in f)

print(f'Parquet records: {parquet_count}')
print(f'JSONL records: {jsonl_count}')
print(f'Match: {parquet_count == jsonl_count}')
"
```

## 技术细节

### 支持的 NumPy 数据类型转换

| NumPy 类型 | Python 类型 | 示例 |
|---|---|---|
| `np.integer` | `int` | `int64` → `int` |
| `np.floating` | `float` | `float64` → `float` |
| `np.bool_` | `bool` | `bool_` → `bool` |
| `np.ndarray` | `list` | `array([1,2])` → `[1, 2]` |
| `bytes` | `str` (Base64) | `b'abc'` → `"YWJj"` |

### 处理流程

```
Parquet 文件
    ↓
pandas.read_parquet()
    ↓
DataFrame (行迭代)
    ↓
row.to_dict()
    ↓
process_neurips_record()
    ↓
类型转换和数据清理
    ↓
json.dumps()
    ↓
JSONL 文件(可选压缩)
```

## 版本历史

### v1.0 (当前版本)
- 初始版本
- 支持 NeurIPS 数据集转换
- 支持单文件和批量转换
- 支持多种压缩格式
- 完整的数据类型处理

## 相关资源

- [Pandas 文档](https://pandas.pydata.org/docs/)
- [PyArrow 文档](https://arrow.apache.org/docs/python/)
- [JSONL 格式说明](http://jsonlines.org/)
- [NeurIPS 数据集](https://neurips.cc/)

## 联系支持

如有问题或建议,请通过以下方式联系:
- 提交 Issue 到项目仓库
- 查看项目文档
- 联系维护团队

---

**最后更新**: 2026-01-30
**文档版本**: 1.0

# JSONL to Parquet 转换工具使用说明

## 简介

`jsonl_to_parquet.py` 是一个将 JSONL (JSON Lines) 格式文件转换为 Parquet 格式的工具。该工具支持单文件转换和批量转换,能够自动处理压缩的 JSONL 文件,并提供详细的转换过程信息。

### 主要特性

- ✅ 支持单文件和批量转换
- ✅ 自动处理压缩的 JSONL 文件 (.jsonl.gz)
- ✅ 递归查找目录中的所有 JSONL 文件
- ✅ 支持自定义输出目录
- ✅ 文件存在检测和覆盖选项
- ✅ 详细的转换统计信息
- ✅ 错误处理和跳过损坏数据
- ✅ 使用 Snappy 压缩输出 Parquet 文件

## 环境要求

### Python 版本
- Python 3.6+

### 依赖库

```bash
pip install pandas pyarrow
```

#### 依赖说明

| 库 | 用途 | 必需 |
|---|---|---|
| pandas | 数据读取和处理 | ✅ 是 |
| pyarrow | Parquet 文件格式支持 | ✅ 是 |

## 快速开始

### 1. 安装依赖

```bash
pip install pandas pyarrow
```

### 2. 基本使用

```bash
# 转换当前目录下的所有 JSONL 文件
python jsonl_to_parquet.py .

# 转换指定目录下的 JSONL 文件
python jsonl_to_parquet.py /path/to/jsonl/files
```

## 使用方法

### 基本转换

#### 转换当前目录

```bash
python jsonl_to_parquet.py .
```

这将查找当前目录及其子目录中的所有 `.jsonl` 和 `.jsonl.gz` 文件,并将它们转换为 Parquet 格式。

#### 转换指定目录

```bash
python jsonl_to_parquet.py /path/to/jsonl/files
```

### 指定输出目录

```bash
# 将转换后的 Parquet 文件保存到指定目录
python jsonl_to_parquet.py /path/to/jsonl/files --output-dir /path/to/parquet/files
```

### 覆盖已存在的文件

```bash
# 如果输出文件已存在,覆盖它
python jsonl_to_parquet.py /path/to/jsonl/files --overwrite
```

### 详细输出模式

```bash
# 显示详细的转换信息
python jsonl_to_parquet.py /path/to/jsonl/files --verbose
```

### 组合使用选项

```bash
# 指定输出目录并覆盖已存在文件
python jsonl_to_parquet.py . --output-dir ./parquet_output --overwrite

# 使用短参数形式
python jsonl_to_parquet.py . -o ./parquet_output -w -v
```

## 命令行参数详解

### 位置参数

| 参数 | 说明 | 必需 |
|---|---|---|
| `input_dir` | 包含 JSONL 文件的输入目录 | ✅ 是 |

### 可选参数

| 参数 | 短参数 | 说明 | 默认值 |
|---|---|---|---|
| `--output-dir` | `-o` | 保存 Parquet 文件的输出目录 | 与输入目录相同 |
| `--overwrite` | `-w` | 覆盖已存在的 Parquet 文件 | False (跳过) |
| `--verbose` | `-v` | 启用详细输出模式 | False |
| `--help` | `-h` | 显示帮助信息 | |

## 使用示例

### 示例 1: 转换当前目录的所有 JSONL 文件

```bash
python jsonl_to_parquet.py .
```

**输出示例:**
```
Found 3 JSONL files in .
Converting data/train-00000-of-00016.jsonl to data/train-00000-of-00016.parquet
Successfully read 1000 records from data/train-00000-of-00016.jsonl
Successfully saved 1000 records to data/train-00000-of-00016.parquet
  - Number of columns: 5
  - Column names: ['id', 'image', 'page_number', 'summaries', 'metadata']
  - File size: 245.67 KB

Converting data/validation-00000-of-00002.jsonl to data/validation-00000-of-00002.parquet
Successfully read 500 records from data/validation-00000-of-00002.jsonl
Successfully saved 500 records to data/validation-00000-of-00002.parquet
  - Number of columns: 5
  - Column names: ['id', 'image', 'page_number', 'summaries', 'metadata']
  - File size: 123.45 KB

============================================================
Conversion Summary:
  Total JSONL files found: 3
  Successfully converted: 3
  Failed conversions: 0
  Output directory: .
```

### 示例 2: 转换到指定输出目录

```bash
python jsonl_to_parquet.py ./jsonl_files --output-dir ./parquet_files
```

这将:
1. 从 `./jsonl_files` 目录读取所有 JSONL 文件
2. 将转换后的 Parquet 文件保存到 `./parquet_files` 目录
3. 自动创建 `./parquet_files` 目录(如果不存在)

### 示例 3: 处理压缩的 JSONL 文件

```bash
python jsonl_to_parquet.py ./compressed_jsonl
```

工具会自动识别并处理 `.jsonl.gz` 文件:
```
Found 2 JSONL files in ./compressed_jsonl
Converting compressed_jsonl/data.jsonl.gz to compressed_jsonl/data.parquet
Successfully read 10000 records from compressed_jsonl/data.jsonl.gz
...
```

### 示例 4: 覆盖已存在的文件

```bash
python jsonl_to_parquet.py . --overwrite
```

如果目标 Parquet 文件已存在,使用 `--overwrite` 选项将覆盖它,而不是跳过。

**不使用 --overwrite:**
```
Skipping data.jsonl: data.parquet already exists (use --overwrite to overwrite)
```

**使用 --overwrite:**
```
Converting data.jsonl to data.parquet
Successfully read 1000 records from data.jsonl
...
```

### 示例 5: 批量转换训练、验证和测试集

```bash
# 转换所有 JSONL 文件到统一的 Parquet 目录
python jsonl_to_parquet.py ./jsonl_data --output-dir ./parquet_data --overwrite
```

目录结构:
```
./jsonl_data/
├── train/
│   ├── train-00000-of-00016.jsonl
│   ├── train-00001-of-00016.jsonl
│   └── ...
├── validation/
│   └── validation-00000-of-00002.jsonl
└── test/
    └── test-00000-of-00004.jsonl

转换后 → ./parquet_data/
├── train-00000-of-00016.parquet
├── train-00001-of-00016.parquet
└── ...
```

### 示例 6: 递归查找并转换

```bash
# 在项目根目录运行,会递归查找所有子目录中的 JSONL 文件
python jsonl_to_parquet.py . --output-dir ./all_parquet
```

## 文件格式说明

### JSONL 格式

JSONL (JSON Lines) 是一种每行一个 JSON 对象的格式:

```json
{"id": "001", "name": "Alice", "age": 30}
{"id": "002", "name": "Bob", "age": 25}
{"id": "003", "name": "Charlie", "age": 35}
```

### Parquet 格式

Parquet 是一种列式存储格式,具有以下优势:
- 更高的压缩率
- 更快的查询速度
- 更好的类型保持
- 适合大数据处理

### 转换规则

工具会自动处理以下转换:

| JSONL 类型 | Pandas/Parquet 类型 | 说明 |
|---|---|---|
| string | object/string | 文本数据 |
| integer | int64 | 整数 |
| float | float64 | 浮点数 |
| boolean | bool | 布尔值 |
| null/NaN | NaN | 空值 |
| array/list | object | 列表(作为对象存储) |
| object/dict | object | 嵌套对象 |

## 工作原理

### 转换流程

```
输入目录
    ↓
递归查找 JSONL 文件 (*.jsonl, *.jsonl.gz)
    ↓
逐行读取 JSONL 文件
    ↓
解析 JSON (跳过损坏的行)
    ↓
转换为 pandas DataFrame
    ↓
保存为 Parquet 格式 (Snappy 压缩)
    ↓
输出 Parquet 文件
```

### 数据处理

#### 1. 文件读取

```python
def read_jsonl_file(file_path):
    data = []
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():  # 跳过空行
                data.append(json.loads(line))
    return data
```

#### 2. 错误处理

- **JSON 解析错误**: 跳过损坏的行,记录警告信息
- **文件读取错误**: 显示错误信息并继续处理下一个文件
- **空文件**: 警告并跳过

#### 3. 压缩支持

工具自动识别并处理 `.jsonl.gz` 文件,无需额外参数。

## 输出信息说明

### 转换过程信息

```
Converting data.jsonl to data.parquet
Successfully read 1000 records from data.jsonl
Successfully saved 1000 records to data.parquet
  - Number of columns: 5
  - Column names: ['id', 'name', 'age', 'email', 'address']
  - File size: 45.67 KB
```

### 汇总信息

```
============================================================
Conversion Summary:
  Total JSONL files found: 10
  Successfully converted: 9
  Failed conversions: 1
  Output directory: ./parquet_output

Parquet files created:
  - ./parquet_output/data1.parquet
  - ./parquet_output/data2.parquet
  ...
```

### 警告信息

```
Warning: JSON decode error in data.jsonl at line 42: Expecting property name enclosed in double quotes
Problematic line: {id: 123, name: "Test"}...
Successfully read 999 records from data.jsonl
```

## 常见问题

### Q1: 如何处理大型 JSONL 文件?

**A:** 工具使用 pandas 读取数据,对于非常大的文件(>1GB):
1. 确保有足够的系统内存
2. 考虑先拆分文件再转换
3. 使用 `--verbose` 选项监控进度

### Q2: 转换后的文件可以再次转换回 JSONL 吗?

**A:** 可以! 使用配套的 `parquet_to_jsonl_with_images.py` 工具:
```bash
python parquet_to_jsonl_with_images.py data.parquet data.jsonl
```

### Q3: 为什么有些行被跳过了?

**A:** 如果 JSONL 文件中有格式错误的行,工具会跳过它们并显示警告。检查输出中的警告信息:
```
Warning: JSON decode error in data.jsonl at line 42: ...
```

### Q4: Parquet 文件比 JSONL 文件大吗?

**A:** 通常不会。Parquet 使用 Snappy 压缩,文件大小通常:
- 纯文本数据: Parquet 更小 (50-70% 压缩率)
- 已压缩数据: 大小相近
- 包含大量重复数据: Parquet 更小

### Q5: 如何验证转换是否成功?

**A:** 工具会显示转换记录数和文件统计。可以额外检查:
```python
import pandas as pd

# 读取 Parquet 文件
df = pd.read_parquet('output.parquet')
print(f"Shape: {df.shape}")
print(f"Columns: {list(df.columns)}")
print(df.head())
```

### Q6: 支持哪些 JSONL 格式?

**A:** 支持标准的 JSONL 格式:
- ✅ 每行一个独立的 JSON 对象
- ✅ `.jsonl` 扩展名
- ✅ `.jsonl.gz` 压缩格式
- ❌ 不支持纯 JSON 数组文件 `[{}, {}, ...]`

### Q7: 如何处理嵌套的 JSON 数据?

**A:** 工具会将嵌套对象作为 object 类型存储在 Parquet 中:
```json
{"user": {"name": "Alice", "age": 30}}
```
在 Parquet 中 `user` 列会包含字典对象。

### Q8: 可以转换单个文件吗?

**A:** 工具设计为批量转换目录中的所有文件。如需转换单个文件:
```bash
# 创建临时目录或使用 --output-dir
mkdir temp_output
python jsonl_to_parquet.py . --output-dir temp_output
# 或者直接指定文件所在目录
python jsonl_to_parquet.py /path/to/file/directory
```

## 性能参考

### 转换速度(参考值)

| 文件大小 | 记录数 | 转换时间 |
|---|---|---|
| 10 MB | 10,000 | ~2秒 |
| 100 MB | 100,000 | ~15秒 |
| 1 GB | 1,000,000 | ~2分钟 |

### 文件大小对比(参考值)

| 数据类型 | JSONL 大小 | Parquet 大小 | 压缩率 |
|---|---|---|---|
| 纯文本 | 100 MB | ~30 MB | 70% |
| 数值数据 | 100 MB | ~20 MB | 80% |
| 重复数据 | 100 MB | ~10 MB | 90% |
| 已压缩数据 | 100 MB | ~95 MB | 5% |

*注:实际效果取决于数据特征*

## 高级用法

### 1. 结合其他工具使用

```bash
# 先用其他工具处理 JSONL,然后转换
cat data*.jsonl | python process.py | python jsonl_to_parquet.py . --output-dir ./processed
```

### 2. 在 Python 中使用

```python
import subprocess
import pandas as pd

# 调用转换工具
subprocess.run(['python', 'jsonl_to_parquet.py', './jsonl', '-o', './parquet'])

# 立即使用转换后的数据
df = pd.read_parquet('./parquet/data.parquet')
print(df.head())
```

### 3. 监控转换进度

```bash
# 在后台运行并保存日志
python jsonl_to_parquet.py . --output-dir ./parquet 2>&1 | tee conversion.log

# 或使用 nohup
nohup python jsonl_to_parquet.py . --output-dir ./parquet > conversion.log 2>&1 &
```

### 4. 批量处理多个目录

```bash
# 转换多个独立的目录
for dir in train validation test; do
    python jsonl_to_parquet.py "./jsonl/$dir" --output-dir "./parquet/$dir"
done
```

## 故障排除

### 错误 1: 目录不存在

```
Error: Directory /path/to/jsonl does not exist
No JSONL files found. Exiting.
```

**解决方案:**
- 检查目录路径是否正确
- 使用绝对路径或相对于当前目录的路径
- 确认目录确实存在

### 错误 2: 没有找到 JSONL 文件

```
Found 0 JSONL files in /path/to/dir
No JSONL files found. Exiting.
```

**解决方案:**
- 确认目录中包含 `.jsonl` 或 `.jsonl.gz` 文件
- 检查文件扩展名是否正确
- 使用 `ls` 命令查看目录内容

### 错误 3: 权限错误

```
PermissionError: [Errno 13] Permission denied: 'output.parquet'
```

**解决方案:**
- 检查输出目录的写权限
- 使用有权限的目录
- Linux/Mac: 使用 `sudo` (不推荐)

### 错误 4: 内存不足

```
MemoryError: Unable to allocate array
```

**解决方案:**
- 关闭其他程序释放内存
- 处理较小的文件
- 增加系统交换空间

### 错误 5: JSON 解析错误

```
Warning: JSON decode error in data.jsonl at line 42: Expecting ',' delimiter
```

**解决方案:**
- 检查 JSONL 文件格式
- 确保每行是有效的 JSON 对象
- 使用 JSON 验证工具检查文件

## 最佳实践

### 1. 文件组织

```
project/
├── jsonl/                # JSONL 源文件
│   ├── train/
│   ├── validation/
│   └── test/
├── parquet/              # Parquet 输出文件
│   ├── train/
│   ├── validation/
│   └── test/
└── scripts/              # 转换脚本
    ├── jsonl_to_parquet.py
    └── README_jsonl_to_parquet.md
```

### 2. 转换流程

1. **验证 JSONL 文件**
   ```bash
   # 检查文件格式
   head -n 5 data.jsonl | python -m json.tool
   ```

2. **先测试转换**
   ```bash
   python jsonl_to_parquet.py ./test_jsonl --output-dir ./test_parquet
   ```

3. **验证结果**
   ```python
   import pandas as pd
   df = pd.read_parquet('./test_parquet/data.parquet')
   print(df.shape)
   print(df.head())
   ```

4. **批量转换**
   ```bash
   python jsonl_to_parquet.py ./jsonl --output-dir ./parquet --overwrite
   ```

### 3. 数据验证

```python
import pandas as pd

# 读取原始 JSONL
jsonl_df = pd.read_json('data.jsonl', lines=True)

# 读取转换后的 Parquet
parquet_df = pd.read_parquet('data.parquet')

# 比较记录数
print(f"JSONL records: {len(jsonl_df)}")
print(f"Parquet records: {len(parquet_df)}")
print(f"Match: {len(jsonl_df) == len(parquet_df)}")

# 比较列名
print(f"JSONL columns: {list(jsonl_df.columns)}")
print(f"Parquet columns: {list(parquet_df.columns)}")
```

### 4. 备份策略

```bash
# 转换前备份原始文件
cp -r jsonl jsonl_backup

# 或者使用压缩备份
tar -czf jsonl_backup.tar.gz jsonl/

# 然后再进行转换
python jsonl_to_parquet.py jsonl --output-dir parquet
```

## 与 parquet_to_jsonl_with_images.py 配合使用

这两个工具是互补的,可以实现双向转换:

### 完整工作流

```bash
# 1. Parquet → JSONL (查看和处理)
python parquet_to_jsonl_with_images.py data.parquet data.jsonl

# 2. 处理 JSONL 文件
# ... 使用文本编辑器或其他工具处理 ...

# 3. JSONL → Parquet (转换回高效格式)
python jsonl_to_parquet.py . --output-dir ./parquet
```

### 数据处理管道

```bash
# 提取数据
python parquet_to_jsonl_with_images.py original.parquet temp.jsonl

# 数据清洗/转换
python clean_data.py temp.jsonl cleaned.jsonl

# 重新打包
python jsonl_to_parquet.py . --output-dir ./final_parquet
```

## 技术细节

### 支持的输入格式

| 格式 | 扩展名 | 自动解压 | 说明 |
|---|---|---|---|
| JSONL | `.jsonl` | N/A | 标准格式 |
| 压缩 JSONL | `.jsonl.gz` | ✅ 是 | 自动识别并解压 |

### 输出 Parquet 特性

| 特性 | 值 | 说明 |
|---|---|---|
| 压缩算法 | Snappy | 平衡速度和压缩率 |
| 引擎 | PyArrow | 推荐,性能最好 |
| 版本 | 2.0 | 兼容性好 |

### 数据类型映射

| Python/JSON | Pandas | Parquet | 说明 |
|---|---|---|---|
| str | object | string/binary | 字符串 |
| int | int64 | int64/32 | 整数 |
| float | float64 | double | 浮点数 |
| bool | bool | boolean | 布尔值 |
| null | None | null | 空值 |
| list | object | list | 列表 |
| dict | object | struct | 嵌套对象 |

### 内存使用

对于大型文件,内存使用大致为:
```
内存使用 ≈ JSONL 文件大小 × 2-3
```

建议:
- 1 GB JSONL 文件 → 至少 3 GB 可用内存
- 10 GB JSONL 文件 → 至少 30 GB 可用内存

## 版本历史

### v1.0 (当前版本)
- 初始版本
- 支持 JSONL 到 Parquet 转换
- 支持批量转换
- 自动处理压缩文件
- 错误处理和跳过机制
- 详细的统计信息

## 相关资源

- [Pandas 文档](https://pandas.pydata.org/docs/)
- [PyArrow 文档](https://arrow.apache.org/docs/python/)
- [Parquet 格式说明](https://parquet.apache.org/)
- [JSONL 格式说明](http://jsonlines.org/)

## 配套工具

- **parquet_to_jsonl_with_images.py**: Parquet → JSONL 转换
- **README_parquet_to_jsonl.md**: Parquet → JSONL 工具文档

## 联系支持

如有问题或建议,请通过以下方式联系:
- 提交 Issue 到项目仓库
- 查看项目文档
- 联系维护团队

---

**最后更新**: 2026-01-30
**文档版本**: 1.0

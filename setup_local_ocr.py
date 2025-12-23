#!/usr/bin/env python3
"""
本地PDF OCR解析环境设置脚本
"""

import os
import sys
import subprocess
from pathlib import Path

def check_and_install_dependencies():
    """检查并安装必要的依赖"""
    print("检查依赖...")

    required_packages = [
        "datatrove",
        "pymupdf",  # PyMuPDF
        "transformers",
        "torch",
        "accelerate",
        "vllm",  # 可选，用于GPU加速
    ]

    try:
        import datatrove
        print("✓ datatrove 已安装")
    except ImportError:
        print("✗ datatrove 未安装，尝试安装...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "datatrove"])

    try:
        import fitz  # PyMuPDF
        print("✓ PyMuPDF 已安装")
    except ImportError:
        print("✗ PyMuPDF 未安装，尝试安装...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "PyMuPDF"])

    print("\n依赖检查完成")

def create_directory_structure():
    """创建必要的目录结构"""
    print("\n创建目录结构...")

    directories = [
        "./input_pdfs",
        "./output",
        "./output/ocr_extracted",
        "./output/postprocessed",
        "./output/failed_pages",
        "./output/empty_pages",
        "./output/text_files",
        "./models",
    ]

    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"✓ 创建目录: {directory}")

    print("\n目录结构创建完成")

def create_example_pdf():
    """创建一个示例PDF文件（如果输入目录为空）"""
    input_dir = Path("./input_pdfs")
    pdf_files = list(input_dir.glob("*.pdf"))

    if not pdf_files:
        print("\n输入目录为空，创建示例说明文件...")

        example_text = """
        本地PDF OCR解析管道使用说明

        1. 将PDF文件放入 ./input_pdfs 目录
        2. 运行命令: python local_pdf_ocr_pipeline.py
        3. 可选参数:
           --input-dir: 指定PDF文件目录
           --gpus: 指定GPU数量（0表示CPU）
           --output-format: 输出格式（jsonl或txt）

        处理流程:
          1. 读取本地PDF文件
          2. 使用OCR模型提取文本
          3. 后处理（语言识别、令牌计数等）
          4. 导出结果

        支持的文件格式: .pdf
        """

        # 创建说明文件
        readme_file = input_dir / "README.txt"
        with open(readme_file, 'w', encoding='utf-8') as f:
            f.write(example_text)

        print(f"✓ 创建说明文件: {readme_file}")
        print("请将PDF文件放入 ./input_pdfs 目录")

def create_config_file():
    """创建配置文件"""
    print("\n创建配置文件...")

    config_content = """# 本地PDF OCR解析配置

# 输入输出目录
INPUT_DIR = "./input_pdfs"
OUTPUT_BASE_DIR = "./output"

# OCR模型配置
OCR_MODEL = "reducto/RolmOCR"
USE_GPU = False  # 是否使用GPU
GPU_COUNT = 0    # GPU数量，0表示使用CPU

# 处理配置
MAX_CONCURRENT_TASKS = 10
TIMEOUT_SECONDS = 600

# 后处理配置
LANGUAGE_THRESHOLD = 0.01
TOKENIZER = "hynky/Llama-3.2-1B-no-bos"

# 输出配置
OUTPUT_FORMAT = "jsonl"  # jsonl 或 txt
"""

    config_file = Path("./local_ocr_config.py")
    with open(config_file, 'w', encoding='utf-8') as f:
        f.write(config_content)

    print(f"✓ 创建配置文件: {config_file}")

def create_usage_examples():
    """创建使用示例"""
    print("\n创建使用示例...")

    examples_content = """# 本地PDF OCR解析管道使用示例

## 基本用法
python local_pdf_ocr_pipeline.py

## 指定输入目录
python local_pdf_ocr_pipeline.py --input-dir "/path/to/your/pdfs"

## 使用GPU加速（需要安装vllm）
python local_pdf_ocr_pipeline.py --gpus 1

## 指定输出格式为纯文本
python local_pdf_ocr_pipeline.py --output-format txt

## 跳过OCR步骤（如果已有提取结果）
python local_pdf_ocr_pipeline.py --skip-ocr

## 跳过后处理步骤
python local_pdf_ocr_pipeline.py --skip-postprocess

## 组合使用
python local_pdf_ocr_pipeline.py --input-dir "/data/pdfs" --gpus 2 --output-format txt

## 查看帮助
python local_pdf_ocr_pipeline.py --help
"""

    examples_file = Path("./USAGE_EXAMPLES.md")
    with open(examples_file, 'w', encoding='utf-8') as f:
        f.write(examples_content)

    print(f"✓ 创建使用示例: {examples_file}")

def main():
    print("=" * 60)
    print("本地PDF OCR解析环境设置")
    print("=" * 60)

    # 检查Python版本
    if sys.version_info < (3, 8):
        print("错误: 需要Python 3.8或更高版本")
        sys.exit(1)

    # 执行设置步骤
    check_and_install_dependencies()
    create_directory_structure()
    create_example_pdf()
    create_config_file()
    create_usage_examples()

    print("\n" + "=" * 60)
    print("环境设置完成!")
    print("=" * 60)
    print("\n下一步:")
    print("1. 将PDF文件放入 ./input_pdfs 目录")
    print("2. 运行: python local_pdf_ocr_pipeline.py")
    print("3. 查看 ./output 目录获取结果")
    print("\n详细用法请参考 USAGE_EXAMPLES.md")

if __name__ == "__main__":
    main()
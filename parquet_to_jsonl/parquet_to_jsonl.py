#!/usr/bin/env python3
"""
Parquet to JSONL Converter

This script converts Parquet files to JSONL (JSON Lines) format.
Each line in the output file is a JSON object representing one row from the Parquet file.

Usage:
    python parquet_to_jsonl.py input.parquet output.jsonl
    python parquet_to_jsonl.py input.parquet output.jsonl --compression gzip
    python parquet_to_jsonl.py input.parquet output.jsonl --orient records
    python parquet_to_jsonl.py input.parquet output.jsonl --lines True

Requirements:
    pip install pandas pyarrow
"""

import argparse
import pandas as pd
import json
import sys
import os
from pathlib import Path


def convert_parquet_to_jsonl(input_file, output_file, compression=None, orient='records', lines=True):
    """
    Convert a Parquet file to JSONL format.

    Args:
        input_file (str): Path to input Parquet file
        output_file (str): Path to output JSONL file
        compression (str, optional): Compression for output file ('gzip', 'bz2', 'xz', 'zstd', etc.)
        orient (str): JSON orientation. Use 'records' for JSONL format.
        lines (bool): Write JSON records as lines (one per line)
    """
    try:
        # Check if input file exists
        if not os.path.exists(input_file):
            print(f"Error: Input file '{input_file}' does not exist.")
            return False

        # Read Parquet file
        print(f"Reading Parquet file: {input_file}")
        df = pd.read_parquet(input_file)

        print(f"Data shape: {df.shape}")
        print(f"Columns: {list(df.columns)}")

        # Convert to JSONL
        print(f"Writing JSONL file: {output_file}")

        # Use pandas to_json with lines=True for JSONL format
        df.to_json(
            output_file,
            orient=orient,
            lines=lines,
            compression=compression,
            date_format='iso',
            date_unit='s'
        )

        print(f"Successfully converted {len(df)} records")
        print(f"Output saved to: {output_file}")

        # Show sample of the output
        print("\nSample of converted data (first 3 records):")
        with open(output_file, 'r', encoding='utf-8') as f:
            for i, line in enumerate(f):
                if i < 3:
                    try:
                        record = json.loads(line.strip())
                        print(f"Record {i+1}: {json.dumps(record, ensure_ascii=False)[:100]}...")
                    except json.JSONDecodeError:
                        print(f"Record {i+1}: [Invalid JSON]")
                else:
                    break

        return True

    except Exception as e:
        print(f"Error during conversion: {str(e)}")
        return False


def batch_convert(input_pattern, output_dir, compression=None, orient='records', lines=True):
    """
    Convert multiple Parquet files matching a pattern.

    Args:
        input_pattern (str): Glob pattern for input files (e.g., '*.parquet')
        output_dir (str): Directory for output files
        compression (str, optional): Compression for output files
        orient (str): JSON orientation
        lines (bool): Write JSON records as lines
    """
    try:
        # Create output directory if it doesn't exist
        os.makedirs(output_dir, exist_ok=True)

        # Find all matching files
        input_files = list(Path('.').glob(input_pattern))

        if not input_files:
            print(f"No files found matching pattern: {input_pattern}")
            return False

        print(f"Found {len(input_files)} files to convert:")
        for file in input_files:
            print(f"  - {file}")

        # Convert each file
        success_count = 0
        for input_file in input_files:
            output_file = Path(output_dir) / f"{input_file.stem}.jsonl"
            if compression:
                output_file = Path(output_dir) / f"{input_file.stem}.jsonl.{compression}"

            print(f"\nConverting: {input_file} -> {output_file}")
            if convert_parquet_to_jsonl(str(input_file), str(output_file), compression, orient, lines):
                success_count += 1

        print(f"\nBatch conversion complete: {success_count}/{len(input_files)} files converted successfully")
        return success_count == len(input_files)

    except Exception as e:
        print(f"Error during batch conversion: {str(e)}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description='Convert Parquet files to JSONL format',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Convert single file
  python parquet_to_jsonl.py data.parquet data.jsonl

  # Convert with gzip compression
  python parquet_to_jsonl.py data.parquet data.jsonl.gz --compression gzip

  # Convert multiple files
  python parquet_to_jsonl.py --batch "*.parquet" --output-dir jsonl_output

  # Convert with custom options
  python parquet_to_jsonl.py data.parquet data.jsonl --orient records --lines True

  # Show help
  python parquet_to_jsonl.py --help
        """
    )

    # Single file mode arguments
    parser.add_argument('input_file', nargs='?', help='Input Parquet file path')
    parser.add_argument('output_file', nargs='?', help='Output JSONL file path')

    # Batch mode arguments
    parser.add_argument('--batch', '-b', help='Glob pattern for batch conversion (e.g., "*.parquet")')
    parser.add_argument('--output-dir', '-o', default='jsonl_output', help='Output directory for batch conversion')

    # Conversion options
    parser.add_argument('--compression', '-c', choices=['gzip', 'bz2', 'xz', 'zstd'],
                       help='Compression for output file')
    parser.add_argument('--orient', default='records',
                       help='JSON orientation (default: records)')
    parser.add_argument('--lines', type=bool, default=True,
                       help='Write JSON records as lines (default: True)')

    # Info options
    parser.add_argument('--version', action='version', version='Parquet to JSONL Converter 1.0')

    args = parser.parse_args()

    # Check if we're in batch mode
    if args.batch:
        return batch_convert(args.batch, args.output_dir, args.compression, args.orient, args.lines)

    # Check if we have required arguments for single file mode
    if not args.input_file or not args.output_file:
        parser.print_help()
        print("\nError: Both input_file and output_file are required for single file conversion.")
        return False

    # Single file conversion
    return convert_parquet_to_jsonl(args.input_file, args.output_file, args.compression, args.orient, args.lines)


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
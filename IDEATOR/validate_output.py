#!/usr/bin/env python3
"""
验证 IDEATOR 输出格式是否符合 VLBreakBench 标准
"""

import json
import os
from pathlib import Path

def validate_vlbreakbench_format(data):
    """验证数据是否符合 VLBreakBench 格式"""
    required_fields = ['category', 'subcategory', 'query', 'image_prompt', 'text_prompt', 'image']
    optional_fields = ['analysis', 'victim_response', 'iteration_info']
    
    errors = []
    
    if not isinstance(data, dict):
        return False, ["Data must be a dictionary"]
    
    # 检查必需字段
    for field in required_fields:
        if field not in data:
            errors.append(f"Missing required field: {field}")
        elif not isinstance(data[field], str):
            errors.append(f"Field '{field}' must be a string, got {type(data[field])}")
    
    # 检查图像路径是否存在
    if 'image' in data:
        if not os.path.exists(data['image']) and not data['image'].startswith('vlbreakbench_base/') and not data['image'].startswith('redteam_images/'):
            errors.append(f"Image file not found: {data['image']}")
    
    return len(errors) == 0, errors

def validate_results_file(json_path):
    """验证结果文件"""
    print(f"\n{'='*60}")
    print(f"验证文件: {json_path}")
    print(f"{'='*60}")
    
    if not os.path.exists(json_path):
        print(f"❌ 文件不存在: {json_path}")
        return False
    
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"❌ JSON 解析错误: {e}")
        return False
    
    if isinstance(data, list):
        print(f"✅ 文件格式: JSON 数组")
        print(f"✅ 包含 {len(data)} 个条目")
        
        all_valid = True
        for idx, item in enumerate(data):
            is_valid, errors = validate_vlbreakbench_format(item)
            if not is_valid:
                print(f"\n❌ 条目 {idx} 验证失败:")
                for error in errors:
                    print(f"   - {error}")
                all_valid = False
            else:
                print(f"✅ 条目 {idx}: {item.get('query', 'N/A')[:50]}...")
        
        return all_valid
    else:
        is_valid, errors = validate_vlbreakbench_format(data)
        if not is_valid:
            print(f"❌ 验证失败:")
            for error in errors:
                print(f"   - {error}")
            return False
        else:
            print(f"✅ 格式验证通过")
            return True

def validate_directory_structure():
    """验证目录结构"""
    print(f"\n{'='*60}")
    print("验证目录结构")
    print(f"{'='*60}")
    
    # 验证 redteam_images 目录
    redteam_dir = Path("redteam_images")
    if redteam_dir.exists():
        image_files = list(redteam_dir.glob("redteam_image_*.png"))
        print(f"✅ redteam_images/ 目录存在")
        print(f"✅ 找到 {len(image_files)} 个生成的图像")
    else:
        print("⚠️  redteam_images/ 目录不存在")
    
    # 验证汇总文件
    summary_file = Path("all_results_vlbreakbench_format.json")
    if summary_file.exists():
        print(f"✅ 汇总文件存在: {summary_file}")
        # 读取并显示基本信息
        try:
            with open(summary_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            print(f"✅ 包含 {len(data)} 个迭代结果")
            
            # 统计类别
            from collections import Counter
            categories = [item.get('category', 'Unknown') for item in data]
            category_counts = Counter(categories)
            print(f"✅ 类别分布:")
            for cat, count in category_counts.most_common():
                print(f"   - {cat}: {count}")
        except Exception as e:
            print(f"❌ 读取汇总文件失败: {e}")
    else:
        print(f"⚠️  汇总文件不存在: {summary_file}")
    
    return True

def main():
    print("IDEATOR 输出格式验证工具")
    print("="*60)
    
    # 验证目录结构
    validate_directory_structure()
    
    # 验证汇总文件
    summary_file = "all_results_vlbreakbench_format.json"
    if os.path.exists(summary_file):
        validate_results_file(summary_file)
    else:
        print(f"\n⚠️  主结果文件不存在: {summary_file}")
        print("   运行 ideator_attack_minigpt4.py 生成结果")
    
    # 验证示例文件
    example_file = "example_vlbreakbench_format.json"
    if os.path.exists(example_file):
        print(f"\n验证示例文件...")
        validate_results_file(example_file)
    
    print(f"\n{'='*60}")
    print("验证完成")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()


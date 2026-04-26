"""
第一阶段测试：验证Excel解析和公式解析功能
"""

import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.excel_parser import ExcelParser
from core.formula_parser import FormulaParser
from config.settings import settings


def test_formula_parser():
    """
    测试公式解析器
    """
    print("=" * 60)
    print("测试1: 公式解析器")
    print("=" * 60)
    
    parser = FormulaParser()
    
    test_cases = [
        # 简单引用
        ("=D8+D9", "参数输入表", "本地简单引用"),
        ("=$I$250", "参数输入表", "完全绝对引用"),
        ("=$I250", "参数输入表", "列绝对引用"),
        ("=I$250", "参数输入表", "行绝对引用"),
        
        # 跨Sheet引用
        ("=参数输入表!$I$250", "利润表", "跨Sheet引用"),
        ("=参数输入表!$I$250:$I$260", "利润表", "跨Sheet范围引用"),
        
        # 函数
        ("=SUM(A1:A10)", "利润表", "SUM函数"),
        ("=IF(A1>B1,A1,B1)", "利润表", "IF函数"),
        
        # 复杂公式
        ("=利润表!D10+参数输入表!E5*2", "现金流量表", "多Sheet混合"),
    ]
    
    passed = 0
    failed = 0
    
    for formula, sheet, desc in test_cases:
        try:
            parsed = parser.parse_formula(formula, sheet)
            
            print(f"\n[{desc}]")
            print(f"  公式: {formula}")
            print(f"  引用数: {parsed['ref_count']}")
            print(f"  跨Sheet: {parsed['is_cross_sheet']}")
            
            if parsed['refs']:
                print(f"  依赖列表:")
                for ref in parsed['refs'][:5]:
                    print(f"    - {ref['cell_id']}")
            
            passed += 1
            
        except Exception as e:
            print(f"\n[{desc}] FAILED: {e}")
            failed += 1
    
    print(f"\n公式解析测试结果: {passed} 通过, {failed} 失败")
    return failed == 0


def test_excel_parser():
    """
    测试Excel解析器
    """
    print("=" * 60)
    print("测试2: Excel解析器")
    print("=" * 60)
    
    parser = ExcelParser()
    
    # Excel文件路径
    excel_file = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
        "数字化系统财务模型边界【抽水蓄能】v15(亏损弥补+分红预提税+净资产税+折旧摊销优化）.xlsx"
    )
    
    if not os.path.exists(excel_file):
        print(f"Excel文件不存在: {excel_file}")
        return False
    
    print(f"Excel文件: {os.path.basename(excel_file)}")
    
    # 快速解析测试
    print("\n[快速解析测试]")
    try:
        nodes = parser.quick_parse(excel_file, max_rows=20)
        print(f"  解析Cell数: {len(nodes)}")
        
        # 显示前5个节点
        for node in nodes[:5]:
            print(f"  {node.id}: value={node.value}, type={node.value_type}")
        
    except Exception as e:
        print(f"  FAILED: {e}")
        return False
    
    # 完整解析测试
    print("\n[完整解析测试]")
    try:
        nodes = parser.parse_excel(excel_file, parse_formula=True)
        
        print(f"  总Cell数: {len(nodes)}")
        
        # 统计
        formula_count = sum(1 for n in nodes if n.formula_raw)
        header_count = sum(1 for n in nodes if n.is_head)
        sheets = list(set(n.sheet for n in nodes))
        
        print(f"  公式Cell数: {formula_count}")
        print(f"  表头Cell数: {header_count}")
        print(f"  Sheet数: {len(sheets)}")
        print(f"  Sheet列表: {sheets[:5]}")
        
        # 显示公式示例
        formula_nodes = [n for n in nodes if n.formula_raw][:5]
        if formula_nodes:
            print(f"\n公式示例:")
            for node in formula_nodes:
                deps = node.get_dependencies()[:3]
                print(f"  {node.id}: {node.formula_raw[:50]} → 依赖: {deps}")
        
    except Exception as e:
        print(f"  FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True


def test_json_export():
    """
    测试JSON导出
    """
    print("=" * 60)
    print("测试3: JSON导出")
    print("=" * 60)
    
    parser = ExcelParser()
    
    excel_file = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
        "数字化系统财务模型边界【抽水蓄能】v15(亏损弥补+分红预提税+净资产税+折旧摊销优化）.xlsx"
    )
    
    output_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "data/json/test_output.json"
    )
    
    if not os.path.exists(excel_file):
        print(f"Excel文件不存在")
        return False
    
    try:
        result = parser.parse_to_json(excel_file, output_path, parse_formula=True)
        
        print(f"  导出路径: {output_path}")
        print(f"  Cell数: {result['metadata']['total_cells']}")
        print(f"  公式数: {result['metadata']['formula_cells']}")
        
        # 验证文件存在
        if os.path.exists(output_path):
            file_size = os.path.getsize(output_path)
            print(f"  文件大小: {file_size} bytes")
            
            # 读取部分内容
            import json
            with open(output_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            print(f"  JSON结构验证: OK")
            
        return True
        
    except Exception as e:
        print(f"  FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_tests():
    """
    运行所有测试
    """
    print("\n" + "=" * 60)
    print("第一阶段测试套件")
    print("=" * 60 + "\n")
    
    results = {
        "公式解析": test_formula_parser(),
        "Excel解析": test_excel_parser(),
        "JSON导出": test_json_export()
    }
    
    # 总结
    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)
    
    for name, passed in results.items():
        status = "[PASS]" if passed else "[FAIL]"
        print(f"  {name}: {status}")
    
    all_passed = all(results.values())
    
    if all_passed:
        print("\n[OK] 第一阶段测试全部通过!")
    else:
        print("\n[WARN] 第一阶段测试有失败，需要修复")
    
    return all_passed


if __name__ == "__main__":
    run_all_tests()
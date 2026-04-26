"""
第二阶段测试：验证三层节点生成和图谱构建
"""

import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.excel_parser import ExcelParser
from core.graph_builder import GraphBuilder
from models.cell_node import CellNode
from models.entity_node import EntityNode
from models.business_node import BusinessNode
from models.graph_edge import GraphEdge


def test_entity_extraction():
    """
    测试Entity节点提取
    """
    print("=" * 60)
    print("测试1: Entity节点提取")
    print("=" * 60)
    
    parser = ExcelParser()
    builder = GraphBuilder()
    
    # Excel文件
    excel_file = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
        "数字化系统财务模型边界【抽水蓄能】v15(亏损弥补+分红预提税+净资产税+折旧摊销优化）.xlsx"
    )
    
    if not os.path.exists(excel_file):
        print("Excel文件不存在")
        return False
    
    try:
        # 解析Excel
        cells = parser.parse_excel(excel_file, parse_formula=True)
        
        # 提取Entity
        entities, edges = builder.entity_extractor.extract_entities(cells)
        
        print(f"\nEntity节点数: {len(entities)}")
        print(f"Cell-Entity关系数: {len(edges)}")
        
        # 显示示例
        print("\nEntity示例（前5个）:")
        for entity in entities[:5]:
            print(f"  {entity.id}: {entity.name}")
            if entity.unit:
                print(f"    单位: {entity.unit}")
            if entity.total_value:
                print(f"    合计值: {entity.total_value}")
            if entity.time_series:
                print(f"    时间序列: {entity.time_series['length']}个时间点")
        
        # 统计Entity类型
        type_counts = {}
        for entity in entities:
            type_counts[entity.entity_type] = type_counts.get(entity.entity_type, 0) + 1
        
        print("\nEntity类型统计:")
        for type_name, count in type_counts.items():
            print(f"  {type_name}: {count}")
        
        return True
        
    except Exception as e:
        print(f"FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_business_extraction():
    """
    测试Business节点提取
    """
    print("=" * 60)
    print("测试2: Business节点提取")
    print("=" * 60)
    
    parser = ExcelParser()
    builder = GraphBuilder()
    
    excel_file = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
        "数字化系统财务模型边界【抽水蓄能】v15(亏损弥补+分红预提税+净资产税+折旧摊销优化）.xlsx"
    )
    
    if not os.path.exists(excel_file):
        return False
    
    try:
        # 解析并构建图谱
        cells = parser.parse_excel(excel_file, parse_formula=True)
        graph = builder.build_full_graph(cells)
        
        businesses = graph['businesses']
        
        print(f"\nBusiness节点数: {len(businesses)}")
        
        # 显示所有Business
        print("\nBusiness列表:")
        for business in businesses:
            entity_count = len(business['entity_ids'])
            print(f"  {business['id']}: {business['name']} ({entity_count} entities)")
            
            if business['metrics']:
                print(f"    指标数: {len(business['metrics'])}")
        
        # 统计Business类型
        type_counts = {}
        for business in businesses:
            type_counts[business['business_type']] = type_counts.get(business['business_type'], 0) + 1
        
        print("\nBusiness类型统计:")
        for type_name, count in type_counts.items():
            print(f"  {type_name}: {count}")
        
        return True
        
    except Exception as e:
        print(f"FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_full_graph_build():
    """
    测试完整图谱构建
    """
    print("=" * 60)
    print("测试3: 完整图谱构建")
    print("=" * 60)
    
    parser = ExcelParser()
    builder = GraphBuilder()
    
    excel_file = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
        "数字化系统财务模型边界【抽水蓄能】v15(亏损弥补+分红预提税+净资产税+折旧摊销优化）.xlsx"
    )
    
    output_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "data/json/full_graph_test.json"
    )
    
    if not os.path.exists(excel_file):
        return False
    
    try:
        print("\n构建图谱...")
        
        # 解析Excel
        cells = parser.parse_excel(excel_file, parse_formula=True)
        
        # 构建图谱
        graph = builder.build_full_graph(cells)
        
        # 显示统计
        print("\n图谱统计:")
        print(f"  Cell节点: {graph['metadata']['total_cells']}")
        print(f"  Entity节点: {graph['metadata']['total_entities']}")
        print(f"  Business节点: {graph['metadata']['total_businesses']}")
        print(f"  关系边: {graph['metadata']['total_edges']}")
        print(f"    - 公式依赖边: {graph['metadata']['formula_edges']}")
        print(f"    - Entity边: {graph['metadata']['entity_edges']}")
        print(f"    - Business边: {graph['metadata']['business_edges']}")
        
        # 导出JSON
        builder.export_to_json(graph, output_path)
        
        if os.path.exists(output_path):
            file_size = os.path.getsize(output_path)
            print(f"\n导出文件: {output_path}")
            print(f"  文件大小: {file_size / 1024 / 1024:.2f} MB")
            
            # 读取验证
            with open(output_path, 'r', encoding='utf-8') as f:
                loaded_graph = json.load(f)
            
            print(f"  JSON验证: OK")
        
        return True
        
    except Exception as e:
        print(f"FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_edge_generation():
    """
    测试关系边生成
    """
    print("=" * 60)
    print("测试4: 关系边生成")
    print("=" * 60)
    
    parser = ExcelParser()
    builder = GraphBuilder()
    
    excel_file = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
        "数字化系统财务模型边界【抽水蓄能】v15(亏损弥补+分红预提税+净资产税+折旧摊销优化）.xlsx"
    )
    
    if not os.path.exists(excel_file):
        return False
    
    try:
        cells = parser.parse_excel(excel_file, parse_formula=True)
        graph = builder.build_full_graph(cells)
        
        edges = graph['edges']
        
        print(f"\n关系总数: {len(edges)}")
        
        # 统计关系类型
        type_counts = {}
        for edge in edges:
            type_counts[edge['type']] = type_counts.get(edge['type'], 0) + 1
        
        print("\n关系类型统计:")
        for type_name, count in type_counts.items():
            print(f"  {type_name}: {count}")
        
        # 显示公式依赖示例
        formula_edges = [e for e in edges if e['type'] == 'FORMULA_DEP']
        
        if formula_edges:
            print("\n公式依赖示例（前5个）:")
            for edge in formula_edges[:5]:
                print(f"  {edge['source']} -> {edge['target']}")
                if edge['properties'].get('formula'):
                    print(f"    公式: {edge['properties']['formula'][:50]}")
        
        return True
        
    except Exception as e:
        print(f"FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_tests():
    """
    运行所有第二阶段测试
    """
    print("\n" + "=" * 60)
    print("第二阶段测试套件")
    print("=" * 60 + "\n")
    
    results = {
        "Entity提取": test_entity_extraction(),
        "Business提取": test_business_extraction(),
        "图谱构建": test_full_graph_build(),
        "关系生成": test_edge_generation()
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
        print("\n[OK] 第二阶段测试全部通过!")
    else:
        print("\n[WARN] 第二阶段测试有失败，需要修复")
    
    return all_passed


if __name__ == "__main__":
    import json
    run_all_tests()
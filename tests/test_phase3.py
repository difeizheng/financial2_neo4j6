"""
第三阶段测试：验证Neo4j图谱存储和查询
"""

import sys
import os
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.neo4j_client import Neo4jClient
from core.graph_writer import GraphWriter
from core.graph_query import GraphQuery
from core.graph_builder import GraphBuilder
from core.excel_parser import ExcelParser


def test_neo4j_connection():
    """
    测试Neo4j连接
    """
    print("=" * 60)
    print("测试1: Neo4j连接")
    print("=" * 60)
    
    client = Neo4jClient()
    
    try:
        if client.connect():
            info = client.get_database_info()
            
            print("\n数据库信息:")
            for key, value in info.items():
                print(f"  {key}: {value}")
            
            client.close()
            return True
        else:
            print("\nNeo4j连接失败")
            print("\n请检查:")
            print("  1. Neo4j服务是否启动（运行 neo4j console）")
            print("  2. 配置是否正确（config/settings.py）")
            print("  3. 用户名密码是否正确")
            return False
            
    except Exception as e:
        print(f"\n连接错误: {e}")
        print("\n可能原因:")
        print("  - neo4j Python包未安装: pip install neo4j")
        print("  - Neo4j服务未启动")
        return False


def test_graph_write():
    """
    测试图谱写入
    """
    print("=" * 60)
    print("测试2: 图谱写入")
    print("=" * 60)
    
    client = Neo4jClient()
    
    if not client.connect():
        print("Neo4j连接失败，跳过测试")
        return False
    
    try:
        # 加载测试数据（使用第二阶段生成的JSON）
        json_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "data/json/full_graph_test.json"
        )
        
        if not os.path.exists(json_path):
            print(f"图谱数据不存在: {json_path}")
            print("请先运行第二阶段测试生成数据")
            client.close()
            return False
        
        print(f"\n加载图谱数据...")
        with open(json_path, 'r', encoding='utf-8') as f:
            full_graph = json.load(f)
        
        # 使用小批量数据进行测试（避免写入时间过长）
        test_size = 1000
        test_data = {
            "cells": full_graph['cells'][:test_size],
            "entities": full_graph['entities'][:100],
            "businesses": full_graph['businesses'],
            "edges": full_graph['edges'][:5000],
            "metadata": {
                "total_cells": test_size,
                "total_entities": 100,
                "total_businesses": len(full_graph['businesses'])
            }
        }
        
        print(f"测试数据: {test_size}个Cell, 100个Entity")
        
        writer = GraphWriter(client)
        writer.write_full_graph(test_data, clear_existing=True)
        
        client.close()
        return True
        
    except Exception as e:
        print(f"\n写入错误: {e}")
        import traceback
        traceback.print_exc()
        client.close()
        return False


def test_graph_query():
    """
    测试图谱查询
    """
    print("=" * 60)
    print("测试3: 图谱查询")
    print("=" * 60)
    
    client = Neo4jClient()
    
    if not client.connect():
        print("Neo4j连接失败，跳过测试")
        return False
    
    try:
        query = GraphQuery(client)
        
        # 测试1: 查询所有Sheet
        print("\n[查询1] 所有Sheet:")
        sheets = query.get_all_sheets()
        for sheet in sheets[:5]:
            print(f"  {sheet}")
        
        # 测试2: 查询Entity
        print("\n[查询2] Entity搜索（关键词: 建设）:")
        entities = query.find_entity_by_name("建设")
        for entity in entities[:3]:
            print(f"  {entity.get('name', 'N/A')}: {entity.get('value', 'N/A')}")
        
        # 测试3: 查询公式依赖
        print("\n[查询3] 公式依赖:")
        deps = query.find_all_formula_deps()[:5]
        for dep in deps:
            print(f"  {dep.get('source_id', 'N/A')} -> {dep.get('target_id', 'N/A')}")
        
        # 测试4: 查询Sheet概览
        if sheets:
            print(f"\n[查询4] Sheet概览 ({sheets[0]}):")
            overview = query.get_sheet_overview(sheets[0])
            print(f"  Business: {overview.get('business_name', 'N/A')}")
            print(f"  Entity数: {overview.get('entity_count', 'N/A')}")
            print(f"  Cell数: {overview.get('cell_count', 'N/A')}")
        
        # 测试5: 查询节点数量
        print("\n[查询5] 节点统计:")
        cell_count = client.get_node_count("Cell")
        entity_count = client.get_node_count("Entity")
        business_count = client.get_node_count("Business")
        
        print(f"  Cell节点: {cell_count}")
        print(f"  Entity节点: {entity_count}")
        print(f"  Business节点: {business_count}")
        
        client.close()
        return True
        
    except Exception as e:
        print(f"\n查询错误: {e}")
        import traceback
        traceback.print_exc()
        client.close()
        return False


def test_update_operations():
    """
    测试更新操作
    """
    print("=" * 60)
    print("测试4: 更新操作")
    print("=" * 60)
    
    client = Neo4jClient()
    
    if not client.connect():
        print("Neo4j连接失败，跳过测试")
        return False
    
    try:
        writer = GraphWriter(client)
        
        # 找一个Cell节点进行更新测试
        query = GraphQuery(client)
        cells = query.search_cells_by_sheet("参数输入表", row_start=4, row_end=10)
        
        if cells:
            test_cell = cells[0]
            cell_id = test_cell['c.id']
            old_value = test_cell['c.value']
            
            print(f"\n测试Cell: {cell_id}")
            print(f"  原值: {old_value}")
            
            # 更新值
            new_value = 100.0
            writer.update_cell_value(cell_id, new_value)
            
            # 验证更新
            verify_query = """
            MATCH (c:Cell {id: $cell_id})
            RETURN c.value AS value
            """
            result = client.execute_query(verify_query, {"cell_id": cell_id})
            
            if result:
                actual_value = result[0]['value']
                print(f"  新值: {actual_value}")
                
                if actual_value == new_value:
                    print("  更新成功!")
                    client.close()
                    return True
                else:
                    print("  更新失败!")
                    client.close()
                    return False
        else:
            print("未找到测试Cell")
            client.close()
            return False
        
    except Exception as e:
        print(f"\n更新错误: {e}")
        import traceback
        traceback.print_exc()
        client.close()
        return False


def run_all_tests():
    """
    运行所有第三阶段测试
    """
    print("\n" + "=" * 60)
    print("第三阶段测试套件")
    print("=" * 60 + "\n")
    
    # 首先测试连接
    connection_ok = test_neo4j_connection()
    
    if not connection_ok:
        print("\nNeo4j连接失败，后续测试无法执行")
        print("\n请先确保Neo4j服务运行:")
        print("  1. 安装Neo4j: https://neo4j.com/download/")
        print("  2. 启动服务: neo4j console")
        print("  3. 配置连接: config/settings.py")
        return False
    
    results = {
        "Neo4j连接": connection_ok,
        "图谱写入": test_graph_write(),
        "图谱查询": test_graph_query(),
        "更新操作": test_update_operations()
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
        print("\n[OK] 第三阶段测试全部通过!")
    else:
        print("\n[WARN] 第三阶段测试有失败")
    
    return all_passed


if __name__ == "__main__":
    run_all_tests()
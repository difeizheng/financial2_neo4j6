"""
导入完整图谱到Neo4j
"""

import sys
import os
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.neo4j_client import Neo4jClient
from core.graph_writer import GraphWriter
from config.settings import settings


def import_full_graph():
    """
    导入完整图谱数据
    """
    print("=" * 60)
    print("导入完整图谱到Neo4j")
    print("=" * 60)
    
    # 加载JSON数据
    json_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "data/json/full_system_test.json"
    )
    
    if not os.path.exists(json_path):
        print(f"JSON文件不存在: {json_path}")
        return False
    
    print(f"\n加载JSON数据: {json_path}")
    
    with open(json_path, 'r', encoding='utf-8') as f:
        graph_data = json.load(f)
    
    print(f"  Cell节点: {graph_data['metadata']['total_cells']}")
    print(f"  Entity节点: {graph_data['metadata']['total_entities']}")
    print(f"  Business节点: {graph_data['metadata']['total_businesses']}")
    print(f"  关系边: {graph_data['metadata']['total_edges']}")
    
    # 连接Neo4j
    client = Neo4jClient(settings.NEO4J_URI, settings.NEO4J_USER, settings.NEO4J_PASSWORD)
    
    if not client.connect():
        print("Neo4j连接失败")
        return False
    
    print("\nNeo4j连接成功")
    
    # 使用部分数据进行测试（完整数据58k个Cell太慢）
    # 分批导入：先导入5000个Cell测试
    test_size = 5000
    
    print(f"\n导入测试数据: {test_size}个Cell, 200个Entity")
    
    test_data = {
        "cells": graph_data['cells'][:test_size],
        "entities": graph_data['entities'][:200],
        "businesses": graph_data['businesses'],
        "edges": graph_data['edges'][:10000],
        "metadata": {
            "total_cells": test_size,
            "total_entities": 200,
            "total_businesses": len(graph_data['businesses'])
        }
    }
    
    # 写入图谱
    writer = GraphWriter(client)
    writer.write_full_graph(test_data, clear_existing=True)
    
    # 检查最终统计
    stats = client.get_graph_stats()
    
    print("\n最终统计:")
    print(f"  Cell节点: {stats.get('cell_count', 0)}")
    print(f"  Entity节点: {stats.get('entity_count', 0)}")
    print(f"  Business节点: {stats.get('business_count', 0)}")
    print(f"  关系边: {stats.get('total_edges', 0)}")
    
    client.close()
    
    print("\n[OK] 导入完成")
    return True


def import_formula_deps():
    """
    导入公式依赖关系（FORMULA_DEP）
    
    从Cell节点的formula_parsed提取依赖关系
    """
    print("\n" + "=" * 60)
    print("导入公式依赖关系")
    print("=" * 60)
    
    client = Neo4jClient(settings.NEO4J_URI, settings.NEO4J_USER, settings.NEO4J_PASSWORD)
    
    if not client.connect():
        print("Neo4j连接失败")
        return False
    
    print("Neo4j连接成功")
    
    # 查找有公式的Cell
    query = """
    MATCH (c:Cell)
    WHERE c.formula_raw IS NOT NULL AND c.formula_raw STARTS WITH '='
    RETURN c.id AS id, c.formula_parsed AS formula_parsed, c.formula_raw AS formula_raw
    LIMIT 1000
    """
    
    cells = client.execute_query(query)
    print(f"\n找到公式Cell: {len(cells)}个")
    
    if not cells:
        print("未找到公式Cell")
        client.close()
        return False
    
    # 提取依赖关系
    import json
    
    deps_created = 0
    
    for cell in cells:
        cell_id = cell['id']
        formula_parsed = cell.get('formula_parsed')
        
        if not formula_parsed:
            continue
        
        # 解析formula_parsed（可能是JSON字符串）
        try:
            if isinstance(formula_parsed, str):
                parsed = json.loads(formula_parsed)
            else:
                parsed = formula_parsed
            
            refs = parsed.get('refs', [])
            
            for ref in refs:
                target_id = ref.get('cell_id')
                
                if target_id:
                    # 创建依赖关系
                    dep_query = """
                    MATCH (source:Cell {id: $source_id})
                    MATCH (target:Cell {id: $target_id})
                    MERGE (source)-[r:FORMULA_DEP]->(target)
                    """
                    
                    try:
                        client.execute_write(dep_query, {
                            "source_id": cell_id,
                            "target_id": target_id
                        })
                        deps_created += 1
                    except Exception:
                        pass
                        
        except Exception:
            continue
    
    print(f"\n创建依赖关系: {deps_created}条")
    
    # 验证
    verify_query = """
    MATCH ()-[r:FORMULA_DEP]->()
    RETURN count(r) AS count
    """
    
    result = client.execute_query(verify_query)
    actual_count = result[0]['count'] if result else 0
    
    print(f"实际依赖关系数: {actual_count}")
    
    client.close()
    
    print("\n[OK] 依赖关系导入完成")
    return deps_created > 0


if __name__ == "__main__":
    print("\n图谱导入测试\n")
    
    results = {
        "图谱导入": import_full_graph(),
        "依赖关系": import_formula_deps()
    }
    
    print("\n" + "=" * 60)
    print("导入总结")
    print("=" * 60)
    
    for name, passed in results.items():
        status = "[PASS]" if passed else "[FAIL]"
        print(f"  {name}: {status}")
    
    all_passed = all(results.values())
    
    if all_passed:
        print("\n[OK] 所有导入完成!")
    else:
        print("\n[WARN] 有导入失败")
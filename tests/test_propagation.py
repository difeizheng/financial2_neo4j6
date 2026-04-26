"""
变化传播功能测试
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.neo4j_client import Neo4jClient
from core.change_propagator import ChangePropagator
from config.settings import settings


def test_change_propagation():
    """
    测试变化传播功能
    """
    print("=" * 60)
    print("变化传播功能测试")
    print("=" * 60)
    
    # 连接Neo4j
    client = Neo4jClient(settings.NEO4J_URI, settings.NEO4J_USER, settings.NEO4J_PASSWORD)
    
    if not client.connect():
        print("Neo4j连接失败")
        return False
    
    print("Neo4j连接成功")
    
    # 检查图谱统计
    stats = client.get_graph_stats()
    print("\n图谱统计:")
    print(f"  Cell节点: {stats.get('cell_count', 0)}")
    print(f"  Entity节点: {stats.get('entity_count', 0)}")
    print(f"  Business节点: {stats.get('business_count', 0)}")
    print(f"  关系边: {stats.get('total_edges', 0)}")
    
    # 创建传播器
    propagator = ChangePropagator(client)
    print("\n变化传播器初始化完成")
    
    # 查找公式Cell
    query = """
    MATCH (c:Cell)
    WHERE c.formula_raw IS NOT NULL AND c.formula_raw STARTS WITH '='
    RETURN c.id AS id, c.sheet AS sheet, c.formula_raw AS formula, c.value AS value
    LIMIT 10
    """
    
    results = client.execute_query(query)
    print(f"\n找到公式Cell: {len(results)}个")
    
    if not results:
        print("未找到公式Cell，跳过传播测试")
        client.close()
        return False
    
    for i, r in enumerate(results[:5]):
        formula_preview = r.get('formula', 'N/A')
        if formula_preview and len(formula_preview) > 40:
            formula_preview = formula_preview[:40] + "..."
        print(f"  [{i+1}] {r['id']}: {formula_preview}")
    
    # 选择一个Cell进行传播测试
    test_cell = results[0]
    cell_id = test_cell['id']
    old_value = test_cell.get('value')
    
    print(f"\n传播测试:")
    print(f"  目标Cell: {cell_id}")
    print(f"  原始值: {old_value}")
    
    # 模拟变化
    if old_value is None or not isinstance(old_value, (int, float)):
        new_value = 100.0
    else:
        new_value = float(old_value) * 1.1
    
    print(f"  新值: {new_value}")
    
    # 执行传播
    print("\n执行变化传播...")
    
    try:
        propagation_result = propagator.propagate_change(cell_id, new_value)
        
        print("\n传播结果:")
        changed_cells = propagation_result.get('changed_cells', [])
        print(f"  影响Cell数: {len(changed_cells)}")
        print(f"  传播深度: {propagation_result.get('depth', 0)}")
        print(f"  状态: {propagation_result.get('status', 'unknown')}")
        
        # 显示部分影响的Cell
        if changed_cells:
            print("\n  受影响的Cell (前5个):")
            for i, cc in enumerate(changed_cells[:5]):
                print(f"    [{i+1}] {cc.get('id', 'N/A')}: {cc.get('old_value', 'N/A')} -> {cc.get('new_value', 'N/A')}")
        
        print("\n[OK] 传播测试完成")
        client.close()
        return True
        
    except Exception as e:
        print(f"\n传播错误: {str(e)}")
        import traceback
        traceback.print_exc()
        client.close()
        return False


def test_dependency_chain():
    """
    测试依赖链查询
    """
    print("\n" + "=" * 60)
    print("依赖链查询测试")
    print("=" * 60)
    
    client = Neo4jClient(settings.NEO4J_URI, settings.NEO4J_USER, settings.NEO4J_PASSWORD)
    
    if not client.connect():
        print("Neo4j连接失败")
        return False
    
    # 查询依赖关系
    query = """
    MATCH (source:Cell)-[r:FORMULA_DEP]->(target:Cell)
    RETURN source.id AS source_id, target.id AS target_id,
           source.formula_raw AS formula
    LIMIT 20
    """
    
    results = client.execute_query(query)
    print(f"\n找到依赖关系: {len(results)}条")
    
    if results:
        print("\n依赖关系示例 (前5条):")
        for i, r in enumerate(results[:5]):
            print(f"  [{i+1}] {r['source_id']} -> {r['target_id']}")
    
    client.close()
    return len(results) > 0


if __name__ == "__main__":
    print("\n变化传播测试套件\n")
    
    results = {
        "变化传播": test_change_propagation(),
        "依赖链查询": test_dependency_chain()
    }
    
    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)
    
    for name, passed in results.items():
        status = "[PASS]" if passed else "[FAIL]"
        print(f"  {name}: {status}")
    
    all_passed = all(results.values())
    
    if all_passed:
        print("\n[OK] 所有传播测试通过!")
    else:
        print("\n[WARN] 有测试失败")
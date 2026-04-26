"""
完整系统测试：验证所有模块协同工作

测试流程：
1. Excel解析 → Cell节点
2. 图谱构建 → Entity/Business节点
3. JSON导出
4. 问答引擎测试
"""

import sys
import os
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import settings
from core.excel_parser import ExcelParser
from core.graph_builder import GraphBuilder
from core.qa_engine import QAEngine, LocalQAEngine


def test_full_pipeline():
    """
    测试完整流程
    """
    print("=" * 60)
    print("完整系统测试")
    print("=" * 60)
    
    # Excel文件路径（优先查找项目根目录）
    possible_paths = [
        # 项目根目录
        os.path.join(os.path.dirname(os.path.dirname(__file__)), 
                     "数字化系统财务模型边界【抽水蓄能】v15(亏损弥补+分红预提税+净资产税+折旧摊销优化）.xlsx"),
        # data/excel目录
        os.path.join(os.path.dirname(os.path.dirname(__file__)), "data/excel",
                     "数字化系统财务模型边界【抽水蓄能】v15(亏损弥补+分红预提税+净资产税+折旧摊销优化）.xlsx"),
        # 原始路径
        os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            "数字化系统财务模型边界【抽水蓄能】v15(亏损弥补+分红预提税+净资产税+折旧摊销优化）.xlsx"
        )
    ]
    
    excel_file = None
    for path in possible_paths:
        if os.path.exists(path):
            excel_file = path
            break
    
    if not excel_file:
        print(f"Excel文件不存在，尝试的路径:")
        for p in possible_paths:
            print(f"  {p}")
        return False
    
    print(f"Excel文件位置: {excel_file}")
    
    try:
        # Phase 1: Excel解析
        print("\n[Phase 1] Excel解析...")
        parser = ExcelParser()
        
        # 快速解析（测试用）
        print("  快速解析（前100行）...")
        cells = parser.quick_parse(excel_file, max_rows=100)
        
        print(f"  Cell节点数: {len(cells)}")
        
        # Phase 2: 图谱构建
        print("\n[Phase 2] 图谱构建...")
        builder = GraphBuilder()
        
        # 完整解析
        print("  完整解析Excel...")
        full_cells = parser.parse_excel(excel_file, parse_formula=True)
        
        print("  构建图谱...")
        graph = builder.build_full_graph(full_cells)
        
        print(f"  Cell节点: {graph['metadata']['total_cells']}")
        print(f"  Entity节点: {graph['metadata']['total_entities']}")
        print(f"  Business节点: {graph['metadata']['total_businesses']}")
        print(f"  关系边: {graph['metadata']['total_edges']}")
        
        # Phase 3: JSON导出
        print("\n[Phase 3] JSON导出...")
        
        output_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "data/json/full_system_test.json"
        )
        
        builder.export_to_json(graph, output_path)
        
        if os.path.exists(output_path):
            file_size = os.path.getsize(output_path) / 1024 / 1024
            print(f"  导出成功: {file_size:.2f} MB")
        
        # Phase 4: 问答引擎
        print("\n[Phase 4] 问答引擎...")
        
        qa = QAEngine(graph_data=graph)
        
        test_questions = [
            "建设期是多少？",
            "总投资的值是多少？",
            "有哪些财务报表？"
        ]
        
        print("\n问答测试:")
        for q in test_questions:
            response = qa.answer_question(q)
            print(f"\n  Q: {q}")
            # 安全输出：处理特殊字符
            answer = response['answer']
            safe_answer = answer.encode('gbk', errors='replace').decode('gbk') if isinstance(answer, str) else str(answer)
            print(f"  A: {safe_answer}")
            print(f"  Intent: {response['intent']['type']}")
        
        # 总结
        print("\n" + "=" * 60)
        print("测试结果: PASS")
        print("=" * 60)
        
        return True
        
    except Exception as e:
        print(f"\n测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_local_qa():
    """
    测试本地问答引擎（无LLM）
    """
    print("=" * 60)
    print("本地问答引擎测试")
    print("=" * 60)
    
    qa = LocalQAEngine()
    
    test_questions = [
        "建设期是什么意思？",
        "总投资是什么？",
        "贷款利率是什么？"
    ]
    
    print("\n问答测试:")
    for q in test_questions:
        answer = qa.answer(q)
        print(f"\n  Q: {q}")
        print(f"  A: {answer}")
    
    return True


def test_module_imports():
    """
    测试模块导入
    """
    print("=" * 60)
    print("模块导入测试")
    print("=" * 60)
    
    try:
        from config.settings import settings
        print("  [OK] config.settings")
        
        from core.excel_parser import ExcelParser
        print("  [OK] core.excel_parser")
        
        from core.formula_parser import FormulaParser
        print("  [OK] core.formula_parser")
        
        from core.graph_builder import GraphBuilder
        print("  [OK] core.graph_builder")
        
        from core.qa_engine import QAEngine
        print("  [OK] core.qa_engine")
        
        from models.cell_node import CellNode
        print("  [OK] models.cell_node")
        
        from models.entity_node import EntityNode
        print("  [OK] models.entity_node")
        
        from models.business_node import BusinessNode
        print("  [OK] models.business_node")
        
        from utils.neo4j_client import Neo4jClient
        print("  [OK] utils.neo4j_client")
        
        print("\n模块导入测试: PASS")
        return True
        
    except Exception as e:
        print(f"\n模块导入失败: {e}")
        return False


def run_all_system_tests():
    """
    运行所有系统测试
    """
    print("\n" + "=" * 60)
    print("系统测试套件")
    print("=" * 60 + "\n")
    
    results = {
        "模块导入": test_module_imports(),
        "本地问答": test_local_qa(),
        "完整流程": test_full_pipeline()
    }
    
    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)
    
    for name, passed in results.items():
        status = "[PASS]" if passed else "[FAIL]"
        print(f"  {name}: {status}")
    
    all_passed = all(results.values())
    
    if all_passed:
        print("\n[OK] 所有系统测试通过!")
    else:
        print("\n[WARN] 有测试失败")
    
    return all_passed


if __name__ == "__main__":
    run_all_system_tests()
"""
变化传播器：当Cell值变化时，触发依赖Cell的重新计算

功能：
1. 更新源Cell值
2. 查找受影响的Cell
3. 按拓扑排序计算
4. 记录传播链路
5. 保存变更日志
"""

from typing import List, Dict, Optional
import json
import os
from datetime import datetime

from utils.neo4j_client import Neo4jClient
from core.graph_query import GraphQuery
from core.formula_parser import FormulaParser
from config.settings import settings


class ChangePropagator:
    """
    变化传播器
    
    实现Excel风格的公式依赖计算和传播
    """
    
    def __init__(self, neo4j_client: Neo4jClient):
        """
        初始化变化传播器
        
        Args:
            neo4j_client: Neo4j客户端
        """
        self.client = neo4j_client
        self.query = GraphQuery(neo4j_client)
        self.formula_parser = FormulaParser()
    
    def propagate_change(self, cell_id: str, new_value: float) -> Dict:
        """
        执行变化传播
        
        流程：
        1. 记录旧值
        2. 更新源Cell值
        3. 找出受影响的Cell
        4. 按拓扑排序计算
        5. 记录传播链路
        6. 返回变更报告
        
        Args:
            cell_id: Cell节点ID
            new_value: 新值
        
        Returns:
            变更报告
        """
        print(f"\n开始变化传播: {cell_id} -> {new_value}")
        
        # Step 1: 记录旧值
        old_value = self._get_cell_value(cell_id)
        
        # Step 2: 更新Cell值
        self._update_cell_value(cell_id, new_value)
        
        # Step 3: 找出受影响的Cell
        affected_cells = self._find_all_affected(cell_id)
        
        print(f"  受影响Cell数量: {len(affected_cells)}")
        
        # Step 4: 拓扑排序并计算
        propagation_chain = self._calculate_affected(
            affected_cells, cell_id, new_value
        )
        
        # Step 5: 生成变更报告
        report = {
            "source_cell": cell_id,
            "old_value": old_value,
            "new_value": new_value,
            "affected_count": len(affected_cells),
            "propagation_chain": propagation_chain,
            "timestamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
            "success": True
        }
        
        # Step 6: 保存变更日志
        self._save_change_log(report)
        
        return report
    
    def _get_cell_value(self, cell_id: str) -> Optional[float]:
        """
        获取Cell当前值
        
        Args:
            cell_id: Cell节点ID
        
        Returns:
            当前值
        """
        query_str = """
        MATCH (c:Cell {id: $cell_id})
        RETURN c.value AS value
        """
        
        result = self.client.execute_query(query_str, {"cell_id": cell_id})
        
        return result[0]['value'] if result else None
    
    def _update_cell_value(self, cell_id: str, value: float):
        """
        更新Cell值
        
        Args:
            cell_id: Cell节点ID
            value: 新值
        """
        query_str = """
        MATCH (c:Cell {id: $cell_id})
        SET c.value = $value, c.last_updated = timestamp()
        """
        
        self.client.execute_write(query_str, {
            "cell_id": cell_id,
            "value": value
        })
    
    def _find_all_affected(self, cell_id: str) -> List[Dict]:
        """
        递归查找所有受影响的Cell
        
        Args:
            cell_id: 源Cell ID
        
        Returns:
            受影响Cell列表
        """
        # 使用Cypher递归查询
        query_str = """
        MATCH (start:Cell {id: $cell_id})
        MATCH (affected:Cell)-[r:FORMULA_DEP*]->(start)
        RETURN DISTINCT affected.id AS cell_id,
                       affected.formula_raw AS formula,
                       affected.value AS current_value,
                       affected.sheet AS sheet
        """
        
        return self.client.execute_query(query_str, {"cell_id": cell_id})
    
    def _calculate_affected(self, affected_cells: List[Dict],
                           source_cell_id: str,
                           source_new_value: float) -> List[Dict]:
        """
        计算受影响Cell的新值
        
        Args:
            affected_cells: 受影响Cell列表
            source_cell_id: 源Cell ID
            source_new_value: 源新值
        
        Returns:
            传播链路
        """
        if not affected_cells:
            return []
        
        # 拓扑排序（简化实现）
        sorted_cells = self._topological_sort(affected_cells)
        
        propagation_chain = []
        value_map = {source_cell_id: source_new_value}
        
        for cell_info in sorted_cells:
            cell_id = cell_info['cell_id']
            formula = cell_info['formula']
            old_value = cell_info['current_value']
            
            if formula:
                # 解析公式并计算新值
                sheet = cell_info['sheet']
                parsed = self.formula_parser.parse_formula(formula, sheet)
                
                # 计算新值（简化：只处理简单加法）
                new_value = self._evaluate_formula(parsed, value_map)
                
                if new_value is not None:
                    # 更新图谱
                    self._update_cell_value(cell_id, new_value)
                    
                    # 记录传播链
                    propagation_chain.append({
                        "cell_id": cell_id,
                        "old_value": old_value,
                        "new_value": new_value,
                        "formula": formula,
                        "dependencies": parsed['refs'][:5]  # 只记录前5个
                    })
                    
                    value_map[cell_id] = new_value
        
        return propagation_chain
    
    def _topological_sort(self, affected_cells: List[Dict]) -> List[Dict]:
        """
        拓扑排序：确保先计算依赖少的Cell
        
        Args:
            affected_cells: 受影响Cell列表
        
        Returns:
            排序后的Cell列表
        """
        # 简化实现：按依赖深度排序
        # 实际应使用完整的拓扑排序算法
        
        # 这里简单返回原列表（假设顺序已正确）
        return affected_cells
    
    def _evaluate_formula(self, parsed_formula: Dict, value_map: Dict) -> Optional[float]:
        """
        计算公式值
        
        Args:
            parsed_formula: 解析后的公式
            value_map: 已知值映射
        
        Returns:
            计算结果
        """
        refs = parsed_formula.get('refs', [])
        operators = parsed_formula.get('operators', [])
        
        if not refs:
            return None
        
        # 获取依赖值
        values = []
        for ref in refs:
            cell_id = ref.get('cell_id')
            
            if cell_id in value_map:
                values.append(value_map[cell_id])
            else:
                # 从图谱获取
                val = self._get_cell_value(cell_id)
                if val is not None:
                    values.append(val)
                    value_map[cell_id] = val
        
        # 简化计算：假设是加法
        # 实际应根据operators和函数完整计算
        if values:
            try:
                # 简单求和（演示）
                result = sum(v for v in values if isinstance(v, (int, float)))
                return result
            except:
                return None
        
        return None
    
    def _save_change_log(self, report: Dict):
        """
        保存变更日志
        
        Args:
            report: 变更报告
        """
        log_dir = settings.LOG_PATH
        os.makedirs(log_dir, exist_ok=True)
        
        log_path = os.path.join(log_dir, f"change_log_{report['timestamp']}.json")
        
        with open(log_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        print(f"  变更日志已保存: {log_path}")
    
    def get_change_history(self, limit: int = 10) -> List[Dict]:
        """
        获取变更历史
        
        Args:
            limit: 最大数量
        
        Returns:
            变更历史列表
        """
        log_dir = settings.LOG_PATH
        
        if not os.path.exists(log_dir):
            return []
        
        log_files = [f for f in os.listdir(log_dir) if f.startswith("change_log")]
        log_files.sort(reverse=True)  # 最新在前
        
        history = []
        
        for log_file in log_files[:limit]:
            log_path = os.path.join(log_dir, log_file)
            
            with open(log_path, 'r', encoding='utf-8') as f:
                history.append(json.load(f))
        
        return history


# 测试代码
if __name__ == "__main__":
    from utils.neo4j_client import Neo4jClient
    
    client = Neo4jClient()
    
    if client.connect():
        propagator = ChangePropagator(client)
        
        print("=" * 60)
        print("变化传播测试")
        print("=" * 60)
        
        # 查找一个有公式的Cell进行测试
        query = GraphQuery(client)
        deps = query.find_all_formula_deps()[:1]
        
        if deps:
            source_cell = deps[0]['target_id']  # 被依赖的Cell
            
            print(f"\n测试Cell: {source_cell}")
            
            # 执行变化传播
            report = propagator.propagate_change(source_cell, 100.0)
            
            print("\n变更报告:")
            print(f"  源Cell: {report['source_cell']}")
            print(f"  原值: {report['old_value']}")
            print(f"  新值: {report['new_value']}")
            print(f"  影响数: {report['affected_count']}")
            
            if report['propagation_chain']:
                print("\n传播链路:")
                for chain in report['propagation_chain'][:3]:
                    print(f"  {chain['cell_id']}: {chain['old_value']} -> {chain['new_value']}")
        
        client.close()
    else:
        print("Neo4j连接失败")
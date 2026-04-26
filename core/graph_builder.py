"""
图谱构建器：整合三层节点和关系

功能：
1. 从Cell节点生成Entity节点
2. 从Entity节点生成Business节点
3. 整合所有节点和关系
4. 导出完整图谱JSON
"""

from typing import List, Dict, Tuple
import json
import os

from models.cell_node import CellNode
from models.entity_node import EntityNode
from models.business_node import BusinessNode, get_business_type
from models.graph_edge import GraphEdge, EdgeType
from core.entity_extractor import EntityExtractor


class GraphBuilder:
    """
    图谱构建器
    
    整合Cell → Entity → Business三层节点和关系
    """
    
    def __init__(self):
        self.entity_extractor = EntityExtractor()
    
    def build_full_graph(self, cell_nodes: List[CellNode]) -> Dict:
        """
        构建完整图谱
        
        Args:
            cell_nodes: CellNode列表
        
        Returns:
            {
                "cells": Cell节点列表,
                "entities": Entity节点列表,
                "businesses": Business节点列表,
                "edges": 关系列表,
                "metadata": 统计信息
            }
        """
        # Step 1: 提取Entity节点和Cell→Entity关系
        entities, entity_edges = self.entity_extractor.extract_entities(cell_nodes)
        
        # Step 2: 提取Business节点和Entity→Business关系
        businesses, business_edges = self._extract_businesses(entities)
        
        # Step 3: 提取公式依赖关系（Cell→Cell）
        formula_edges = self._extract_formula_edges(cell_nodes)
        
        # 整合所有节点和关系
        graph = {
            "cells": [c.to_dict() for c in cell_nodes],
            "entities": [e.to_dict() for e in entities],
            "businesses": [b.to_dict() for b in businesses],
            "edges": [e.to_dict() for e in entity_edges + business_edges + formula_edges],
            "metadata": {
                "total_cells": len(cell_nodes),
                "total_entities": len(entities),
                "total_businesses": len(businesses),
                "total_edges": len(entity_edges) + len(business_edges) + len(formula_edges),
                "formula_edges": len(formula_edges),
                "entity_edges": len(entity_edges),
                "business_edges": len(business_edges)
            }
        }
        
        return graph
    
    def _extract_businesses(self, entities: List[EntityNode]) -> Tuple[List[BusinessNode], List[GraphEdge]]:
        """
        从Entity节点提取Business节点
        
        Args:
            entities: EntityNode列表
        
        Returns:
            (BusinessNode列表, GraphEdge列表)
        """
        businesses = []
        edges = []
        
        # 按sheet分组Entity
        sheet_entities = self._group_entities_by_sheet(entities)
        
        for sheet_name, entity_list in sheet_entities.items():
            # 推断业务类型
            business_type = get_business_type(sheet_name)
            
            # 创建Business节点
            business = BusinessNode.from_sheet(sheet_name, business_type)
            
            # 添加Entity
            for entity in entity_list:
                business.add_entity(entity.id)
                entity.business_id = business.id
                
                # 创建Entity→Business关系
                edge = GraphEdge.create_part_of(entity.id, business.id)
                edges.append(edge)
            
            # 计算指标（简化实现）
            business.update_metrics(self._calculate_metrics(entity_list))
            
            # 设置行数信息
            if entity_list:
                business.total_rows = len(entity_list)
            
            businesses.append(business)
        
        return businesses, edges
    
    def _group_entities_by_sheet(self, entities: List[EntityNode]) -> Dict[str, List[EntityNode]]:
        """
        按Sheet分组Entity
        
        Args:
            entities: EntityNode列表
        
        Returns:
            {sheet_name: [EntityNode列表]}
        """
        groups = {}
        for entity in entities:
            if entity.sheet not in groups:
                groups[entity.sheet] = []
            groups[entity.sheet].append(entity)
        return groups
    
    def _calculate_metrics(self, entities: List[EntityNode]) -> Dict:
        """
        计算业务指标汇总
        
        Args:
            entities: EntityNode列表
        
        Returns:
            指标字典
        """
        metrics = {}
        
        # 提取关键指标
        for entity in entities:
            # 简化：只提取名称包含关键字的指标
            key_names = ["总投资", "建设期", "利润", "利率", "现金流"]
            
            for key_name in key_names:
                if key_name in entity.name:
                    metric_key = entity.name
                    metric_value = entity.total_value
                    
                    if metric_value is not None:
                        metrics[metric_key] = {
                            "value": metric_value,
                            "unit": entity.unit or ""
                        }
        
        return metrics
    
    def _extract_formula_edges(self, cell_nodes: List[CellNode]) -> List[GraphEdge]:
        """
        从Cell节点的公式解析结果中提取公式依赖关系
        
        Args:
            cell_nodes: CellNode列表
        
        Returns:
            GraphEdge列表
        """
        edges = []
        
        for cell in cell_nodes:
            if cell.formula_parsed and cell.formula_parsed.get("refs"):
                for ref in cell.formula_parsed["refs"]:
                    ref_cell_id = ref.get("cell_id")
                    
                    if ref_cell_id:
                        edge = GraphEdge.create_formula_dep(
                            cell.id, ref_cell_id, cell.formula_raw
                        )
                        edges.append(edge)
        
        return edges
    
    def export_to_json(self, graph: Dict, output_path: str) -> str:
        """
        导出完整图谱到JSON
        
        Args:
            graph: 图谱数据
            output_path: 输出路径
        
        Returns:
            输出路径
        """
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(graph, f, ensure_ascii=False, indent=2)
        
        return output_path
    
    def load_from_json(self, json_path: str) -> Dict:
        """
        从JSON加载图谱
        
        Args:
            json_path: JSON文件路径
        
        Returns:
            图谱数据
        """
        with open(json_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def get_graph_summary(self, graph: Dict) -> Dict:
        """
        获取图谱摘要
        
        Args:
            graph: 图谱数据
        
        Returns:
            摘要信息
        """
        return {
            "cells": graph["metadata"]["total_cells"],
            "entities": graph["metadata"]["total_entities"],
            "businesses": graph["metadata"]["total_businesses"],
            "edges": graph["metadata"]["total_edges"],
            "sheets": len(graph["businesses"])
        }


# 测试代码
if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    from core.excel_parser import ExcelParser
    
    parser = ExcelParser()
    builder = GraphBuilder()
    
    # Excel文件路径
    excel_file = "../数字化系统财务模型边界【抽水蓄能】v15(亏损弥补+分红预提税+净资产税+折旧摊销优化）.xlsx"
    
    if os.path.exists(excel_file):
        print("Step 1: 解析Excel...")
        cells = parser.parse_excel(excel_file, parse_formula=True)
        print(f"  Cell节点: {len(cells)}")
        
        print("\nStep 2: 构建完整图谱...")
        graph = builder.build_full_graph(cells)
        
        print("\n图谱统计:")
        print(f"  Cell节点: {graph['metadata']['total_cells']}")
        print(f"  Entity节点: {graph['metadata']['total_entities']}")
        print(f"  Business节点: {graph['metadata']['total_businesses']}")
        print(f"  关系边: {graph['metadata']['total_edges']}")
        
        # 显示示例
        print("\nBusiness示例:")
        for business in graph['businesses'][:3]:
            print(f"  {business['id']}: {business['name']} ({len(business['entity_ids'])} entities)")
        
        print("\nEntity示例:")
        for entity in graph['entities'][:5]:
            print(f"  {entity['id']}: {entity['name']}")
        
        # 导出JSON
        print("\n导出图谱...")
        output_path = "../data/json/full_graph.json"
        builder.export_to_json(graph, output_path)
        print(f"  已导出: {output_path}")
        
        # 文件大小
        file_size = os.path.getsize(output_path)
        print(f"  文件大小: {file_size / 1024 / 1024:.2f} MB")
    else:
        print(f"Excel文件不存在: {excel_file}")
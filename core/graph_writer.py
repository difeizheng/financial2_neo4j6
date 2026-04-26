"""
Graph写入器：批量写入节点和关系到Neo4j

功能：
1. 批量写入Cell节点
2. 批量写入Entity节点
3. 批量写入Business节点
4. 批量写入关系边
5. 支持更新操作
"""

from typing import List, Dict
import time
import json

from utils.neo4j_client import Neo4jClient


class GraphWriter:
    """
    图谱写入器
    
    批量写入图谱数据到Neo4j
    """
    
    def __init__(self, neo4j_client: Neo4jClient):
        """
        初始化写入器
        
        Args:
            neo4j_client: Neo4j客户端
        """
        self.client = neo4j_client
    
    def write_full_graph(self, graph_data: Dict, 
                         clear_existing: bool = False,
                         batch_size: int = 5000):
        """
        写入完整图谱数据
        
        Args:
            graph_data: 图谱数据（包含cells, entities, businesses, edges）
            clear_existing: 是否清空现有数据
            batch_size: 批量写入大小
        """
        print("=" * 60)
        print("写入图谱到Neo4j")
        print("=" * 60)
        
        # 清空现有数据（可选）
        if clear_existing:
            self.client.clear_graph()
        
        # 创建索引
        self.client.create_indexes()
        
        start_time = time.time()
        
        # Step 1: 写入Cell节点
        print("\n[1/4] 写入Cell节点...")
        cells = graph_data.get('cells', [])
        self._write_cell_nodes(cells, batch_size)
        
        # Step 2: 写入Entity节点
        print("\n[2/4] 写入Entity节点...")
        entities = graph_data.get('entities', [])
        self._write_entity_nodes(entities, batch_size)
        
        # Step 3: 写入Business节点
        print("\n[3/4] 写入Business节点...")
        businesses = graph_data.get('businesses', [])
        self._write_business_nodes(businesses, batch_size)
        
        # Step 4: 写入关系边
        print("\n[4/4] 写入关系边...")
        edges = graph_data.get('edges', [])
        self._write_edges(edges, batch_size)
        
        # 统计
        elapsed_time = time.time() - start_time
        
        print("\n" + "=" * 60)
        print("写入完成")
        print("=" * 60)
        print(f"  Cell节点: {len(cells)}")
        print(f"  Entity节点: {len(entities)}")
        print(f"  Business节点: {len(businesses)}")
        print(f"  关系边: {len(edges)}")
        print(f"  耗时: {elapsed_time:.2f}秒")
        
        # 验证
        self._verify_write(graph_data)
    
    def _write_cell_nodes(self, cells: List[Dict], batch_size: int):
        """
        批量写入Cell节点
        
        Args:
            cells: Cell节点列表
            batch_size: 批量大小
        """
        # 处理formula_parsed字段：字典转为JSON字符串
        processed_cells = []
        for cell in cells:
            processed_cell = cell.copy()
            
            # formula_parsed处理
            if processed_cell.get('formula_parsed') and isinstance(processed_cell['formula_parsed'], dict):
                processed_cell['formula_parsed'] = json.dumps(processed_cell['formula_parsed'], ensure_ascii=False)
            
            processed_cells.append(processed_cell)
        
        query = """
        UNWIND $batch AS cell
        MERGE (c:Cell {id: cell.id})
        SET c.sheet = cell.sheet,
            c.row = cell.row,
            c.col = cell.col,
            c.value = cell.value,
            c.value_type = cell.value_type,
            c.formula_raw = cell.formula_raw,
            c.formula_parsed = cell.formula_parsed,
            c.is_head = cell.is_head,
            c.cell_type = cell.cell_type
        """
        
        self.client.execute_batch(query, processed_cells, batch_size)
    
    def _write_entity_nodes(self, entities: List[Dict], batch_size: int):
        """
        批量写入Entity节点
        
        Args:
            entities: Entity节点列表
            batch_size: 批量大小
        """
        # 处理time_series字段：字典转为JSON字符串
        processed_entities = []
        for entity in entities:
            processed_entity = entity.copy()
            
            # time_series处理
            if processed_entity.get('time_series') and isinstance(processed_entity['time_series'], dict):
                processed_entity['time_series'] = json.dumps(processed_entity['time_series'], ensure_ascii=False)
            
            processed_entities.append(processed_entity)
        
        query = """
        UNWIND $batch AS entity
        MERGE (e:Entity {id: entity.id})
        SET e.name = entity.name,
            e.entity_type = entity.entity_type,
            e.sheet = entity.sheet,
            e.row = entity.row,
            e.unit = entity.unit,
            e.total_value = entity.total_value,
            e.total_formula = entity.total_formula,
            e.time_series = entity.time_series,
            e.category = entity.category
        """
        
        self.client.execute_batch(query, processed_entities, batch_size)
    
    def _write_business_nodes(self, businesses: List[Dict], batch_size: int):
        """
        批量写入Business节点
        
        Args:
            businesses: Business节点列表
            batch_size: 批量大小
        """
        # 处理metrics字段：字典转为JSON字符串，空字典转为None
        processed_businesses = []
        for business in businesses:
            processed_business = business.copy()
            
            # metrics处理 - 空字典转为None
            metrics = processed_business.get('metrics')
            if metrics and isinstance(metrics, dict) and len(metrics) > 0:
                processed_business['metrics'] = json.dumps(metrics, ensure_ascii=False)
            else:
                processed_business['metrics'] = None
            
            processed_businesses.append(processed_business)
        
        query = """
        UNWIND $batch AS business
        MERGE (b:Business {id: business.id})
        SET b.name = business.name,
            b.business_type = business.business_type,
            b.sheet = business.sheet,
            b.metrics = business.metrics,
            b.description = business.description
        """
        
        self.client.execute_batch(query, processed_businesses, batch_size)
    
    def _write_edges(self, edges: List[Dict], batch_size: int):
        """
        批量写入关系边
        
        按关系类型分批写入
        
        Args:
            edges: 关系边列表
            batch_size: 批量大小
        """
        # 按关系类型分组
        edge_types = ['FORMULA_DEP', 'BELONGS_TO_ROW', 'TIME_POINT', 'PART_OF']
        
        for edge_type in edge_types:
            type_edges = [e for e in edges if e['type'] == edge_type]
            
            if not type_edges:
                continue
            
            print(f"  写入 {edge_type} 关系: {len(type_edges)}条")
            
            # 处理properties字段：字典转为JSON字符串
            processed_edges = []
            for edge in type_edges:
                processed_edge = edge.copy()
                
                # properties处理
                if processed_edge.get('properties') and isinstance(processed_edge['properties'], dict):
                    processed_edge['properties'] = json.dumps(processed_edge['properties'], ensure_ascii=False)
                elif not processed_edge.get('properties'):
                    processed_edge['properties'] = None
                
                processed_edges.append(processed_edge)
            
            # 构建动态Cypher
            query = f"""
            UNWIND $batch AS edge
            MATCH (source {{id: edge.source}})
            MATCH (target {{id: edge.target}})
            MERGE (source)-[r:{edge_type}]->(target)
            SET r.properties = edge.properties
            """
            
            self.client.execute_batch(query, processed_edges, batch_size)
    
    def _verify_write(self, graph_data: Dict):
        """
        验证写入结果
        
        Args:
            graph_data: 原始图谱数据
        """
        print("\n验证写入...")
        
        expected_cells = graph_data['metadata']['total_cells']
        expected_entities = graph_data['metadata']['total_entities']
        expected_businesses = graph_data['metadata']['total_businesses']
        
        actual_cells = self.client.get_node_count("Cell")
        actual_entities = self.client.get_node_count("Entity")
        actual_businesses = self.client.get_node_count("Business")
        
        print(f"  Cell节点: 预期 {expected_cells}, 实际 {actual_cells}")
        print(f"  Entity节点: 预期 {expected_entities}, 实际 {actual_entities}")
        print(f"  Business节点: 预期 {expected_businesses}, 实际 {actual_businesses}")
        
        if actual_cells == expected_cells and \
           actual_entities == expected_entities and \
           actual_businesses == expected_businesses:
            print("  验证结果: OK")
        else:
            print("  验证结果: 存在差异，请检查")
    
    def update_cell_value(self, cell_id: str, new_value: float):
        """
        更新单个Cell节点的值
        
        Args:
            cell_id: Cell节点ID
            new_value: 新值
        """
        query = """
        MATCH (c:Cell {id: $cell_id})
        SET c.value = $new_value,
            c.last_updated = timestamp()
        """
        
        self.client.execute_write(query, {
            "cell_id": cell_id,
            "new_value": new_value
        })
    
    def update_entity_value(self, entity_id: str, new_value: float):
        """
        更新Entity节点的合计值
        
        Args:
            entity_id: Entity节点ID
            new_value: 新值
        """
        query = """
        MATCH (e:Entity {id: $entity_id})
        SET e.total_value = $new_value,
            e.last_updated = timestamp()
        """
        
        self.client.execute_write(query, {
            "entity_id": entity_id,
            "new_value": new_value
        })
    
    def delete_cell_node(self, cell_id: str):
        """
        删除Cell节点及其关系
        
        Args:
            cell_id: Cell节点ID
        """
        query = """
        MATCH (c:Cell {id: $cell_id})
        DETACH DELETE c
        """
        
        self.client.execute_write(query, {"cell_id": cell_id})


# 测试代码
if __name__ == "__main__":
    import json
    import os
    
    from utils.neo4j_client import Neo4jClient
    
    client = Neo4jClient()
    
    if client.connect():
        writer = GraphWriter(client)
        
        # 加载图谱数据
        json_path = "../data/json/full_graph_test.json"
        
        if os.path.exists(json_path):
            print(f"\n加载图谱数据: {json_path}")
            
            with open(json_path, 'r', encoding='utf-8') as f:
                graph_data = json.load(f)
            
            print(f"  Cell节点: {graph_data['metadata']['total_cells']}")
            print(f"  Entity节点: {graph_data['metadata']['total_entities']}")
            print(f"  Business节点: {graph_data['metadata']['total_businesses']}")
            
            # 写入图谱（小批量测试）
            # 注意：完整数据量大，建议分批写入或只写入部分数据测试
            test_data = {
                "cells": graph_data['cells'][:1000],
                "entities": graph_data['entities'][:100],
                "businesses": graph_data['businesses'],
                "edges": graph_data['edges'][:5000],
                "metadata": {
                    "total_cells": 1000,
                    "total_entities": 100,
                    "total_businesses": len(graph_data['businesses'])
                }
            }
            
            print("\n写入测试数据（1000个Cell, 100个Entity）...")
            writer.write_full_graph(test_data, clear_existing=True)
        else:
            print(f"图谱数据文件不存在: {json_path}")
        
        client.close()
    else:
        print("Neo4j连接失败")
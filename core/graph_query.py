"""
Graph查询接口：提供各种图谱查询功能

功能：
1. 查询Cell依赖关系
2. 查询Entity信息
3. 查询Business信息
4. 时间序列查询
5. 公式链路查询
"""

from typing import List, Dict, Optional
from utils.neo4j_client import Neo4jClient


class GraphQuery:
    """
    图谱查询接口
    
    提供各种图谱查询场景的接口
    """
    
    def __init__(self, neo4j_client: Neo4jClient):
        """
        初始化查询接口
        
        Args:
            neo4j_client: Neo4j客户端
        """
        self.client = neo4j_client
    
    def find_cell_dependencies(self, cell_id: str) -> List[Dict]:
        """
        查找Cell节点的公式依赖（哪些Cell影响它）
        
        Args:
            cell_id: Cell节点ID
        
        Returns:
            依赖Cell列表
        """
        query = """
        MATCH (c:Cell {id: $cell_id})-[r:FORMULA_DEP]->(dep:Cell)
        RETURN dep.id AS dependency_id,
               dep.value AS dependency_value,
               dep.sheet AS dependency_sheet,
               r.properties.formula AS formula
        """
        
        return self.client.execute_query(query, {"cell_id": cell_id})
    
    def find_cell_dependents(self, cell_id: str) -> List[Dict]:
        """
        查找哪些Cell依赖当前Cell（当前Cell变化会影响哪些Cell）
        
        Args:
            cell_id: Cell节点ID
        
        Returns:
            受影响Cell列表
        """
        query = """
        MATCH (source:Cell {id: $cell_id})
        MATCH (target:Cell)-[r:FORMULA_DEP]->(source)
        RETURN target.id AS affected_id,
               target.value AS affected_value,
               target.formula_raw AS formula,
               target.sheet AS sheet
        """
        
        return self.client.execute_query(query, {"cell_id": cell_id})
    
    def find_entity_by_name(self, entity_name: str, sheet: str = None) -> List[Dict]:
        """
        根据名称查找Entity节点
        
        Args:
            entity_name: Entity名称（模糊匹配）
            sheet: Sheet名称（可选过滤）
        
        Returns:
            Entity列表
        """
        if sheet:
            query = """
            MATCH (e:Entity)
            WHERE e.name CONTAINS $entity_name AND e.sheet = $sheet
            RETURN e.id AS id, e.name AS name, e.total_value AS value, 
                   e.unit AS unit, e.sheet AS sheet, e.row AS row
            """
            params = {"entity_name": entity_name, "sheet": sheet}
        else:
            query = """
            MATCH (e:Entity)
            WHERE e.name CONTAINS $entity_name
            RETURN e.id AS id, e.name AS name, e.total_value AS value,
                   e.unit AS unit, e.sheet AS sheet, e.row AS row
            LIMIT 20
            """
            params = {"entity_name": entity_name}
        
        return self.client.execute_query(query, params)
    
    def find_entity_cells(self, entity_id: str) -> List[Dict]:
        """
        查找Entity节点关联的所有Cell节点
        
        Args:
            entity_id: Entity节点ID
        
        Returns:
            Cell列表
        """
        query = """
        MATCH (e:Entity {id: $entity_id})
        MATCH (c:Cell)-[r:BELONGS_TO_ROW]->(e)
        RETURN c.id AS id, c.value AS value, c.col AS col, 
               c.row AS row, c.formula_raw AS formula,
               r.properties.position AS position
        ORDER BY c.col
        """
        
        return self.client.execute_query(query, {"entity_id": entity_id})
    
    def find_time_series_values(self, entity_id: str,
                                start_time: str = None,
                                end_time: str = None) -> List[Dict]:
        """
        查找Entity的时间序列数据
        
        Args:
            entity_id: Entity节点ID
            start_time: 开始时间（可选）
            end_time: 结束时间（可选）
        
        Returns:
            时间序列数据
        """
        query = """
        MATCH (e:Entity {id: $entity_id})
        MATCH (c:Cell)-[r:TIME_POINT]->(e)
        RETURN c.id AS cell_id, c.value AS value, c.col AS col,
               r.properties.time AS time_point
        ORDER BY c.col
        """
        
        return self.client.execute_query(query, {"entity_id": entity_id})
    
    def find_business_entities(self, business_id: str) -> List[Dict]:
        """
        查找Business节点包含的所有Entity节点
        
        Args:
            business_id: Business节点ID
        
        Returns:
            Entity列表
        """
        query = """
        MATCH (b:Business {id: $business_id})
        MATCH (e:Entity)-[r:PART_OF]->(b)
        RETURN e.id AS id, e.name AS name, 
               e.total_value AS value, e.unit AS unit
        ORDER BY e.row
        """
        
        return self.client.execute_query(query, {"business_id": business_id})
    
    def find_formula_chain(self, cell_id: str, max_depth: int = 10) -> List[Dict]:
        """
        查找公式依赖链（递归查询）
        
        Args:
            cell_id: Cell节点ID
            max_depth: 最大深度
        
        Returns:
            依赖链
        """
        query = """
        MATCH path = (start:Cell {id: $cell_id})-[r:FORMULA_DEP*1..$max_depth]->(end:Cell)
        RETURN 
            [node in nodes(path) | node.id] AS chain_ids,
            [node in nodes(path) | node.value] AS chain_values,
            length(path) AS depth
        ORDER BY depth
        LIMIT 50
        """
        
        return self.client.execute_query(query, {
            "cell_id": cell_id,
            "max_depth": max_depth
        })
    
    def find_all_formula_deps(self) -> List[Dict]:
        """
        查找所有公式依赖关系
        
        Returns:
            公式依赖列表
        """
        query = """
        MATCH (source:Cell)-[r:FORMULA_DEP]->(target:Cell)
        RETURN source.id AS source_id, target.id AS target_id,
               source.formula_raw AS formula,
               source.value AS source_value, target.value AS target_value
        LIMIT 1000
        """
        
        return self.client.execute_query(query)
    
    def get_sheet_overview(self, sheet_name: str) -> Dict:
        """
        获取Sheet的整体概览
        
        Args:
            sheet_name: Sheet名称
        
        Returns:
            概览信息
        """
        query = """
        MATCH (b:Business {sheet: $sheet_name})
        OPTIONAL MATCH (e:Entity)-[:PART_OF]->(b)
        OPTIONAL MATCH (c:Cell) WHERE c.sheet = $sheet_name
        RETURN b.name AS business_name,
               b.metrics AS metrics,
               count(DISTINCT e) AS entity_count,
               count(DISTINCT c) AS cell_count
        """
        
        result = self.client.execute_query(query, {"sheet_name": sheet_name})
        return result[0] if result else {}
    
    def search_cells_by_sheet(self, sheet: str, 
                              row_start: int = None, 
                              row_end: int = None) -> List[Dict]:
        """
        按Sheet和行范围搜索Cell
        
        Args:
            sheet: Sheet名称
            row_start: 开始行（可选）
            row_end: 结束行（可选）
        
        Returns:
            Cell列表
        """
        if row_start and row_end:
            query = """
            MATCH (c:Cell)
            WHERE c.sheet = $sheet AND c.row >= $row_start AND c.row <= $row_end
            RETURN c.id, c.value, c.col, c.row, c.formula_raw
            ORDER BY c.row, c.col
            """
            params = {"sheet": sheet, "row_start": row_start, "row_end": row_end}
        else:
            query = """
            MATCH (c:Cell)
            WHERE c.sheet = $sheet
            RETURN c.id, c.value, c.col, c.row, c.formula_raw
            ORDER BY c.row, c.col
            LIMIT 100
            """
            params = {"sheet": sheet}
        
        return self.client.execute_query(query, params)
    
    def get_value_at_time(self, entity_name: str, time_point: str) -> Optional[float]:
        """
        获取特定时间的Entity值
        
        Args:
            entity_name: Entity名称
            time_point: 时间点
        
        Returns:
            值或None
        """
        query = """
        MATCH (e:Entity)
        WHERE e.name CONTAINS $entity_name
        MATCH (c:Cell)-[r:TIME_POINT]->(e)
        WHERE r.properties.time = $time_point
        RETURN c.value AS value
        LIMIT 1
        """
        
        result = self.client.execute_query(query, {
            "entity_name": entity_name,
            "time_point": time_point
        })
        
        return result[0]['value'] if result else None
    
    def get_all_sheets(self) -> List[str]:
        """
        获取所有Sheet名称
        
        Returns:
            Sheet名称列表
        """
        query = """
        MATCH (b:Business)
        RETURN b.sheet AS sheet
        ORDER BY b.sheet
        """
        
        result = self.client.execute_query(query)
        return [r['sheet'] for r in result]


# 测试代码
if __name__ == "__main__":
    from utils.neo4j_client import Neo4jClient
    
    client = Neo4jClient()
    
    if client.connect():
        query = GraphQuery(client)
        
        print("=" * 60)
        print("Graph查询测试")
        print("=" * 60)
        
        # 查询所有Sheet
        print("\n查询所有Sheet:")
        sheets = query.get_all_sheets()
        for sheet in sheets[:5]:
            print(f"  {sheet}")
        
        # 查询Entity示例
        print("\n查询Entity（'建设'）:")
        entities = query.find_entity_by_name("建设")
        for entity in entities[:3]:
            print(f"  {entity['name']}: {entity['value']} {entity['unit']}")
        
        # 查询公式依赖示例
        print("\n查询公式依赖:")
        deps = query.find_all_formula_deps()[:5]
        for dep in deps:
            print(f"  {dep['source_id']} -> {dep['target_id']}")
        
        client.close()
    else:
        print("Neo4j连接失败")
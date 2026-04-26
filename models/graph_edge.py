"""
关系模型：定义图谱中的各种关系类型

关系类型：
- FORMULA_DEP: 公式依赖关系（Cell→Cell）
- BELONGS_TO_ROW: Cell属于Entity（Cell→Entity）
- TIME_POINT: Cell是时间序列点（Cell→Entity）
- PART_OF: Entity属于Business（Entity→Business）
- AGGREGATES: Entity聚合Cell（Entity→Cell）
- CHANGE_PROPAGATE: 变化传播路径
"""

from dataclasses import dataclass
from typing import Dict, Any


# 关系类型常量
class EdgeType:
    """关系类型枚举"""
    
    # Cell之间的关系
    FORMULA_DEP = "FORMULA_DEP"  # 公式依赖：Cell → Cell
    
    # Cell与Entity的关系
    BELONGS_TO_ROW = "BELONGS_TO_ROW"  # Cell属于行Entity
    BELONGS_TO_COL = "BELONGS_TO_COL"  # Cell属于列Entity
    TIME_POINT = "TIME_POINT"  # Cell是时间序列点
    
    # Entity与Business的关系
    PART_OF = "PART_OF"  # Entity属于Business
    
    # Entity与Cell的关系
    AGGREGATES = "AGGREGATES"  # Entity聚合Cell
    
    # 变化传播关系
    CHANGE_PROPAGATE = "CHANGE_PROPAGATE"  # 变化传播路径
    
    # 业务关系
    RELATED_TO = "RELATED_TO"  # 业务相关性


@dataclass
class GraphEdge:
    """
    图谱关系：连接两个节点
    
    属性：
    - source_id: 源节点ID
    - target_id: 目标节点ID
    - edge_type: 关系类型
    - properties: 关系属性
    """
    
    source_id: str
    target_id: str
    edge_type: str
    properties: Dict = None
    
    def __post_init__(self):
        """
        初始化属性字典
        """
        if self.properties is None:
            self.properties = {}
    
    def to_dict(self) -> Dict:
        """
        转换为字典格式
        """
        return {
            "source": self.source_id,
            "target": self.target_id,
            "type": self.edge_type,
            "properties": self.properties
        }
    
    @classmethod
    def create_formula_dep(cls, source_cell: str, target_cell: str, 
                           formula: str = None) -> 'GraphEdge':
        """
        创建公式依赖关系
        
        Args:
            source_cell: 源Cell（公式所在Cell）
            target_cell: 目标Cell（被依赖的Cell）
            formula: 公式字符串
        
        Returns:
            GraphEdge实例
        """
        return cls(
            source_id=source_cell,
            target_id=target_cell,
            edge_type=EdgeType.FORMULA_DEP,
            properties={
                "formula": formula,
                "ref_type": "direct"
            }
        )
    
    @classmethod
    def create_belongs_to_row(cls, cell_id: str, entity_id: str, 
                              position: str = "data") -> 'GraphEdge':
        """
        创建Cell属于Entity的关系
        
        Args:
            cell_id: Cell节点ID
            entity_id: Entity节点ID
            position: 位置类型 (name/value/unit/data)
        
        Returns:
            GraphEdge实例
        """
        return cls(
            source_id=cell_id,
            target_id=entity_id,
            edge_type=EdgeType.BELONGS_TO_ROW,
            properties={
                "position": position
            }
        )
    
    @classmethod
    def create_time_point(cls, cell_id: str, entity_id: str, 
                          time_value: str) -> 'GraphEdge':
        """
        创建时间序列点关系
        
        Args:
            cell_id: Cell节点ID
            entity_id: Entity节点ID（时间序列Entity）
            time_value: 时间值（如"2023-03"）
        
        Returns:
            GraphEdge实例
        """
        return cls(
            source_id=cell_id,
            target_id=entity_id,
            edge_type=EdgeType.TIME_POINT,
            properties={
                "time": time_value
            }
        )
    
    @classmethod
    def create_part_of(cls, entity_id: str, business_id: str) -> 'GraphEdge':
        """
        创建Entity属于Business的关系
        
        Args:
            entity_id: Entity节点ID
            business_id: Business节点ID
        
        Returns:
            GraphEdge实例
        """
        return cls(
            source_id=entity_id,
            target_id=business_id,
            edge_type=EdgeType.PART_OF,
            properties={}
        )
    
    @classmethod
    def create_aggregates(cls, entity_id: str, cell_id: str) -> 'GraphEdge':
        """
        创建Entity聚合Cell的关系
        
        Args:
            entity_id: Entity节点ID
            cell_id: Cell节点ID
        
        Returns:
            GraphEdge实例
        """
        return cls(
            source_id=entity_id,
            target_id=cell_id,
            edge_type=EdgeType.AGGREGATES,
            properties={}
        )
    
    def __repr__(self) -> str:
        """
        字符串表示
        """
        return f"GraphEdge({self.source_id} → {self.target_id}, {self.edge_type})"


# 测试代码
if __name__ == "__main__":
    # 创建各种关系示例
    edge1 = GraphEdge.create_formula_dep("Cell_利润表_10_D", "Cell_利润表_8_D", "=D8+D9")
    edge2 = GraphEdge.create_belongs_to_row("Cell_参数输入表_5_D", "Entity_参数输入表_5", "value")
    edge3 = GraphEdge.create_part_of("Entity_参数输入表_5", "Business_参数输入表")
    
    print(edge1)
    print(edge2)
    print(edge3)
    
    print(edge1.to_dict())
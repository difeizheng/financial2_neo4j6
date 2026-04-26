"""
Entity节点模型：财务项目/指标的聚合层

Entity节点从Cell节点聚合生成，代表具有业务语义的财务项目
例如：动态总投资、建设期、贷款利率、净利润等
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
import json


@dataclass
class EntityNode:
    """
    Entity节点：图谱的聚合语义层
    
    属性：
    - id: 唯一标识符，格式为 "Entity_{sheet}_{row}_{col}"
    - name: 项目名称（从同行cell提取）
    - entity_type: 实体类型 (FinancialItem/TimeSeries/HeaderRow)
    - sheet: 所属Sheet名称
    - row: 所在行号
    - unit: 单位（如万元、%、年）
    - total_value: 合计值（如果有）
    - total_formula: 合计公式（如果有）
    - time_series: 时间序列信息（如果是时间序列数据）
    - cell_ids: 关联的Cell节点ID列表
    - business_id: 所属Business节点ID
    """
    
    id: str
    name: str
    entity_type: str  # FinancialItem / TimeSeries / HeaderRow
    sheet: str
    row: Optional[int] = None
    unit: Optional[str] = None
    total_value: Optional[float] = None
    total_formula: Optional[str] = None
    
    # 时间序列属性
    time_series: Optional[Dict] = None
    
    # 关联的Cell节点
    cell_ids: List[str] = field(default_factory=list)
    
    # 所属Business节点
    business_id: Optional[str] = None
    
    # 扩展属性
    category: Optional[str] = None  # 类别（如工程计划、财务参数）
    description: Optional[str] = None  # 描述说明
    
    def to_dict(self) -> Dict:
        """
        转换为字典格式
        
        Neo4j只支持primitive类型，字典需要转为JSON字符串
        """
        # 处理time_series：字典转为JSON字符串
        time_series_str = None
        if self.time_series:
            time_series_str = json.dumps(self.time_series, ensure_ascii=False)
        
        return {
            "id": self.id,
            "name": self.name,
            "entity_type": self.entity_type,
            "sheet": self.sheet,
            "row": self.row,
            "unit": self.unit,
            "total_value": self.total_value,
            "total_formula": self.total_formula,
            "time_series": time_series_str,  # JSON字符串
            "cell_ids": self.cell_ids,  # 列表Neo4j支持
            "business_id": self.business_id,
            "category": self.category,
            "description": self.description
        }
    
    @classmethod
    def from_row(cls, sheet: str, row: int, name: str, 
                 entity_type: str = "FinancialItem") -> 'EntityNode':
        """
        从行数据创建Entity节点
        
        Args:
            sheet: Sheet名称
            row: 行号
            name: 项目名称
            entity_type: 实体类型
        
        Returns:
            EntityNode实例
        """
        entity_id = f"Entity_{sheet}_{row}"
        
        return cls(
            id=entity_id,
            name=name,
            entity_type=entity_type,
            sheet=sheet,
            row=row
        )
    
    def add_cell(self, cell_id: str, cell_value: Any = None, 
                 cell_col: str = None):
        """
        添加关联的Cell节点
        
        Args:
            cell_id: Cell节点ID
            cell_value: Cell值（可选）
            cell_col: Cell列字母（可选）
        """
        if cell_id not in self.cell_ids:
            self.cell_ids.append(cell_id)
        
        # 如果是数值且在D/E列附近，可能是合计值
        if cell_col in ['D', 'E', 'C'] and isinstance(cell_value, (int, float)):
            if self.total_value is None:
                self.total_value = cell_value
    
    def set_time_series(self, start_time: str, end_time: str, 
                        col_range: List[str], length: int):
        """
        设置时间序列信息
        
        Args:
            start_time: 开始时间
            end_time: 结束时间
            col_range: 列范围 [起始列, 结束列]
            length: 时间点数量
        """
        self.time_series = {
            "start": start_time,
            "end": end_time,
            "col_range": col_range,
            "length": length
        }
        
        # 更新entity_type
        if self.entity_type == "FinancialItem":
            self.entity_type = "FinancialItem_TimeSeries"
    
    def get_time_series_cells(self) -> List[str]:
        """
        获取时间序列相关的Cell节点ID
        
        Returns:
            时间序列Cell ID列表
        """
        if not self.time_series:
            return []
        
        # 根据列范围筛选Cell
        start_col = self.time_series.get('col_range', ['F', 'BE'])[0]
        end_col = self.time_series.get('col_range', ['F', 'BE'])[1]
        
        # 简化：返回所有cell_ids（后续可根据列筛选）
        return self.cell_ids
    
    def __repr__(self) -> str:
        """
        字符串表示
        """
        if self.total_value:
            return f"EntityNode({self.id}, {self.name}, {self.total_value} {self.unit or ''})"
        else:
            return f"EntityNode({self.id}, {self.name})"


# 测试代码
if __name__ == "__main__":
    # 创建示例Entity节点
    entity = EntityNode.from_row("参数输入表", 5, "建设期")
    entity.unit = "年"
    entity.total_value = 3
    
    print(entity)
    print(entity.to_dict())
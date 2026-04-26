"""
Cell节点模型：存储Excel单元格的数据和公式信息
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from datetime import datetime, date
import json


@dataclass
class CellNode:
    """
    Cell节点：图谱的精确数据层，对应Excel中的单个单元格
    
    属性：
    - id: 唯一标识符，格式为 "{sheet}_{row}_{col}"
    - sheet: 所属Sheet名称
    - row: 行号
    - col: 列字母
    - value: 单元格值
    - value_type: 值类型 (number/text/formula/error)
    - formula_raw: 原始公式字符串（如果单元格包含公式）
    - formula_parsed: 解析后的公式结构（包含依赖引用）
    - is_head: 是否为表头单元格
    - cell_type: 单元格类型 (header/data/time_series/formula)
    """
    
    id: str
    sheet: str
    row: int
    col: str
    value: Any
    value_type: str
    formula_raw: Optional[str] = None
    formula_parsed: Optional[Dict] = None
    is_head: bool = False
    cell_type: str = "data"
    
    # 扩展属性
    row_category: Optional[str] = None  # 行分类（从左侧cell推断）
    col_category: Optional[str] = None  # 列分类（从表头推断）
    time_point: Optional[str] = None    # 时间点（如果属于时间序列）
    
    def to_dict(self) -> Dict:
        """
        转换为字典格式，用于JSON导出和Neo4j存储
        
        处理datetime等特殊类型的序列化
        Neo4j只支持primitive类型，字典需要转为JSON字符串
        """
        # 处理value的序列化
        serializable_value = self._serialize_value(self.value)
        
        # 处理formula_parsed：字典转为JSON字符串
        formula_parsed_str = None
        if self.formula_parsed:
            formula_parsed_str = json.dumps(self.formula_parsed, ensure_ascii=False)
        
        return {
            "id": self.id,
            "sheet": self.sheet,
            "row": self.row,
            "col": self.col,
            "value": serializable_value,
            "value_type": self.value_type,
            "formula_raw": self.formula_raw,
            "formula_parsed": formula_parsed_str,  # JSON字符串
            "is_head": self.is_head,
            "cell_type": self.cell_type,
            "row_category": self.row_category,
            "col_category": self.col_category,
            "time_point": self.time_point
        }
    
    def _serialize_value(self, value: Any) -> Any:
        """
        序列化值，处理特殊类型
        
        Args:
            value: 原始值
        
        Returns:
            可JSON序列化的值
        """
        if value is None:
            return None
        
        # 处理datetime和date类型
        if isinstance(value, datetime):
            return value.strftime("%Y-%m-%d %H:%M:%S")
        if isinstance(value, date):
            return value.strftime("%Y-%m-%d")
        
        # 其他类型直接返回
        return value
    
    @classmethod
    def from_excel(cls, sheet_name: str, row: int, col: str, 
                   value: Any, formula: Optional[str] = None) -> 'CellNode':
        """
        从Excel数据创建Cell节点
        
        Args:
            sheet_name: Sheet名称
            row: 行号
            col: 列字母
            value: 单元格值
            formula: 公式字符串（可选）
        
        Returns:
            CellNode实例
        """
        cell_id = f"{sheet_name}_{row}_{col}"
        
        # 判断值类型
        if formula:
            value_type = "formula"
        elif isinstance(value, (int, float)) and value is not None:
            value_type = "number"
        elif isinstance(value, str):
            value_type = "text"
        else:
            value_type = "unknown"
        
        # 判断单元格类型
        cell_type = "data"
        if formula:
            cell_type = "formula"
        
        return cls(
            id=cell_id,
            sheet=sheet_name,
            row=row,
            col=col,
            value=value,
            value_type=value_type,
            formula_raw=formula,
            cell_type=cell_type
        )
    
    def update_value(self, new_value: Any):
        """
        更新单元格值
        
        Args:
            new_value: 新值
        """
        self.value = new_value
        
        # 更新值类型
        if isinstance(new_value, (int, float)):
            self.value_type = "number"
        elif isinstance(new_value, str):
            self.value_type = "text"
    
    def get_dependencies(self) -> List[str]:
        """
        获取公式依赖的Cell ID列表
        
        Returns:
            依赖Cell ID列表
        """
        if not self.formula_parsed:
            return []
        
        refs = self.formula_parsed.get("refs", [])
        return [ref.get("cell_id") for ref in refs if ref.get("cell_id")]
    
    def __repr__(self) -> str:
        """
        字符串表示
        """
        if self.formula_raw:
            return f"CellNode({self.id}, formula={self.formula_raw})"
        else:
            return f"CellNode({self.id}, value={self.value})"


# 测试代码
if __name__ == "__main__":
    # 创建示例Cell节点
    cell1 = CellNode.from_excel("参数输入表", 4, "D", "建设期")
    cell2 = CellNode.from_excel("参数输入表", 5, "D", 3)
    cell3 = CellNode.from_excel("利润表", 10, "E", None, formula="=D8+D9")
    
    print(cell1)
    print(cell2)
    print(cell3)
    
    # 测试导出
    print(cell1.to_dict())
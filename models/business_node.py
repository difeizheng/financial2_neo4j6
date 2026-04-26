"""
Business节点模型：高层业务概念

Business节点代表财务报表或业务概念
例如：资金筹措表、利润表、资产负债表等
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
import json


@dataclass
class BusinessNode:
    """
    Business节点：图谱的高层业务层
    
    属性：
    - id: 唯一标识符，格式为 "Business_{sheet}"
    - name: 业务名称
    - business_type: 业务类型 (FinancialReport/BusinessConcept)
    - sheet: 所属Sheet名称
    - entity_ids: 包含的Entity节点ID列表
    - metrics: 业务指标汇总
    """
    
    id: str
    name: str
    business_type: str  # FinancialReport / BusinessConcept / ParameterInput
    sheet: str
    
    # 包含的Entity节点
    entity_ids: List[str] = field(default_factory=list)
    
    # 业务指标汇总
    metrics: Dict = field(default_factory=dict)
    
    # 扩展属性
    description: Optional[str] = None
    total_rows: Optional[int] = None
    total_cols: Optional[int] = None
    
    def to_dict(self) -> Dict:
        """
        转换为字典格式
        
        Neo4j只支持primitive类型，字典需要转为JSON字符串
        """
        # 处理metrics：字典转为JSON字符串
        metrics_str = None
        if self.metrics:
            metrics_str = json.dumps(self.metrics, ensure_ascii=False)
        
        return {
            "id": self.id,
            "name": self.name,
            "business_type": self.business_type,
            "sheet": self.sheet,
            "entity_ids": self.entity_ids,  # 列表Neo4j支持
            "metrics": metrics_str,  # JSON字符串
            "description": self.description,
            "total_rows": self.total_rows,
            "total_cols": self.total_cols
        }
    
    @classmethod
    def from_sheet(cls, sheet: str, business_type: str = "FinancialReport") -> 'BusinessNode':
        """
        从Sheet创建Business节点
        
        Args:
            sheet: Sheet名称
            business_type: 业务类型
        
        Returns:
            BusinessNode实例
        """
        # 提取业务名称（去掉表前缀）
        name = sheet
        if "表1-" in name:
            name = name.replace("表1-", "")
        elif "表2-" in name:
            name = name.replace("表2-", "")
        elif "表3-" in name:
            name = name.replace("表3-", "")
        
        business_id = f"Business_{sheet}"
        
        return cls(
            id=business_id,
            name=name,
            business_type=business_type,
            sheet=sheet
        )
    
    def add_entity(self, entity_id: str):
        """
        添加关联的Entity节点
        
        Args:
            entity_id: Entity节点ID
        """
        if entity_id not in self.entity_ids:
            self.entity_ids.append(entity_id)
    
    def update_metrics(self, metrics: Dict):
        """
        更新业务指标
        
        Args:
            metrics: 指标字典
        """
        self.metrics.update(metrics)
    
    def get_entity_count(self) -> int:
        """
        获取Entity节点数量
        
        Returns:
            Entity数量
        """
        return len(self.entity_ids)
    
    def __repr__(self) -> str:
        """
        字符串表示
        """
        return f"BusinessNode({self.id}, {self.name}, {len(self.entity_ids)} entities)"


# 业务类型映射
BUSINESS_TYPE_MAP = {
    "参数输入表": "ParameterInput",
    "利润表": "IncomeStatement",
    "现金流量表": "CashFlowStatement",
    "资产负债表": "BalanceSheet",
    "成本费用表": "CostExpenseStatement",
    "资金筹措": "FundingStatement",
    "还本付息": "DebtRepayment"
}


def get_business_type(sheet_name: str) -> str:
    """
    根据Sheet名称推断业务类型
    
    Args:
        sheet_name: Sheet名称
    
    Returns:
        业务类型
    """
    for keyword, business_type in BUSINESS_TYPE_MAP.items():
        if keyword in sheet_name:
            return business_type
    
    return "FinancialReport"


# 测试代码
if __name__ == "__main__":
    # 创建示例Business节点
    business = BusinessNode.from_sheet("参数输入表", "ParameterInput")
    business.add_entity("Entity_参数输入表_5")
    business.update_metrics({"建设期": 3})
    
    print(business)
    print(business.to_dict())
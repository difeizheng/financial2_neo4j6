"""
Entity提取器：从Cell节点聚合生成Entity节点

功能：
1. 检测财务项目行（左侧文本为项目名称，右侧数值为数据）
2. 提取时间序列数据
3. 识别表头行作为Entity
4. 创建Cell→Entity关系
"""

from typing import List, Dict, Tuple, Optional
import re

from models.cell_node import CellNode
from models.entity_node import EntityNode
from models.graph_edge import GraphEdge, EdgeType


class EntityExtractor:
    """
    Entity节点提取器
    
    从Cell节点聚合生成Entity节点，保留业务语义
    """
    
    # 单位关键词
    UNIT_KEYWORDS = ["万元", "元", "%", "年", "月", "天", "千瓦", "兆瓦", "亿", "元/kWh"]
    
    # 时间格式正则
    TIME_PATTERN = re.compile(r'(20\d{2}年\d{1,2}月|\d{4}[/-]\d{1,2}|年份|月份)')
    
    def extract_entities(self, cell_nodes: List[CellNode]) -> Tuple[List[EntityNode], List[GraphEdge]]:
        """
        从Cell节点提取Entity节点和关系
        
        Args:
            cell_nodes: CellNode列表
        
        Returns:
            (EntityNode列表, GraphEdge列表)
        """
        entities = []
        edges = []
        
        # 按sheet分组
        sheet_cells = self._group_by_sheet(cell_nodes)
        
        for sheet_name, cells in sheet_cells.items():
            # 按行分组
            row_cells = self._group_by_row(cells)
            
            for row_idx, row_cells_list in row_cells.items():
                # 提取行Entity（财务项目）
                entity = self._extract_row_entity(sheet_name, row_idx, row_cells_list)
                
                if entity:
                    entities.append(entity)
                    
                    # 创建Cell→Entity关系
                    for cell in row_cells_list:
                        edge = GraphEdge.create_belongs_to_row(
                            cell.id, entity.id,
                            self._determine_position(cell, entity)
                        )
                        edges.append(edge)
        
        return entities, edges
    
    def _group_by_sheet(self, nodes: List[CellNode]) -> Dict[str, List[CellNode]]:
        """
        按Sheet分组
        
        Args:
            nodes: CellNode列表
        
        Returns:
            {sheet_name: [CellNode列表]}
        """
        groups = {}
        for node in nodes:
            if node.sheet not in groups:
                groups[node.sheet] = []
            groups[node.sheet].append(node)
        return groups
    
    def _group_by_row(self, nodes: List[CellNode]) -> Dict[int, List[CellNode]]:
        """
        按行分组并按列排序
        
        Args:
            nodes: CellNode列表
        
        Returns:
            {row_idx: [CellNode列表]}
        """
        groups = {}
        for node in nodes:
            if node.row not in groups:
                groups[node.row] = []
            groups[node.row].append(node)
        
        # 每行按列排序
        for row_idx in groups:
            groups[row_idx].sort(key=lambda x: self._col_to_num(x.col))
        
        return groups
    
    def _extract_row_entity(self, sheet: str, row: int, 
                            cells: List[CellNode]) -> Optional[EntityNode]:
        """
        提取行Entity（财务项目）
        
        规则：
        - 第一个文本Cell为项目名称（通常是D列）
        - 数值Cell为数据值
        - 检测单位Cell
        
        Args:
            sheet: Sheet名称
            row: 行号
            cells: 该行的Cell列表
        
        Returns:
            EntityNode实例或None
        """
        if len(cells) < 2:
            return None
        
        # 过滤掉表头行
        header_cells = [c for c in cells if c.is_head]
        if len(header_cells) >= 3:
            # 表头行，创建HeaderRow Entity
            return self._create_header_entity(sheet, row, cells)
        
        # 找项目名称（第一个非空文本Cell，通常是D列）
        name_cell = None
        name_col_idx = None
        
        for idx, cell in enumerate(cells):
            if cell.value_type == "text" and cell.value and not cell.is_head:
                # 排除单位Cell
                if not self._is_unit(str(cell.value)):
                    name_cell = cell
                    name_col_idx = idx
                    break
        
        if not name_cell:
            return None
        
        # 创建Entity
        entity_name = str(name_cell.value).strip()
        entity = EntityNode.from_row(sheet, row, entity_name, "FinancialItem")
        
        # 找单位
        for cell in cells:
            if cell.value_type == "text" and self._is_unit(str(cell.value)):
                entity.unit = str(cell.value).strip()
                break
        
        # 找合计值（D/E列附近的数值）
        for cell in cells:
            col_num = self._col_to_num(cell.col)
            if col_num <= 5 and cell.value_type == "number":
                if entity.total_value is None:
                    entity.total_value = cell.value
                    if cell.formula_raw:
                        entity.total_formula = cell.formula_raw
        
        # 收集Cell IDs
        entity.cell_ids = [c.id for c in cells]
        
        # 检测时间序列（F列之后的数值Cell）
        time_cells = [c for c in cells if self._col_to_num(c.col) >= 6 and c.value_type == "number"]
        
        if len(time_cells) >= 3:
            # 设置时间序列信息
            start_col = time_cells[0].col
            end_col = time_cells[-1].col
            
            entity.set_time_series(
                start_time="2023-03",  # 推测起始时间
                end_time=self._estimate_end_time(len(time_cells)),
                col_range=[start_col, end_col],
                length=len(time_cells)
            )
        
        return entity
    
    def _create_header_entity(self, sheet: str, row: int, 
                              cells: List[CellNode]) -> EntityNode:
        """
        创建表头Entity
        
        Args:
            sheet: Sheet名称
            row: 行号
            cells: Cell列表
        
        Returns:
            EntityNode实例
        """
        # 提取表头关键词
        header_texts = [str(c.value) for c in cells if c.value_type == "text"]
        name = "/".join(header_texts[:3]) if header_texts else f"表头行{row}"
        
        entity = EntityNode.from_row(sheet, row, name, "HeaderRow")
        entity.cell_ids = [c.id for c in cells]
        
        return entity
    
    def _determine_position(self, cell: CellNode, entity: EntityNode) -> str:
        """
        确定Cell在Entity中的位置
        
        Args:
            cell: Cell节点
            entity: Entity节点
        
        Returns:
            位置类型 (name/value/unit/time_series)
        """
        if cell.value_type == "text":
            if self._is_unit(str(cell.value)):
                return "unit"
            else:
                return "name"
        
        elif cell.value_type == "number":
            col_num = self._col_to_num(cell.col)
            if col_num <= 5:
                return "value"
            else:
                return "time_series"
        
        return "data"
    
    def _is_unit(self, value: str) -> bool:
        """
        检测是否是单位
        
        Args:
            value: 字符串值
        
        Returns:
            是否为单位
        """
        return any(unit in value for unit in self.UNIT_KEYWORDS)
    
    def _col_to_num(self, col: str) -> int:
        """
        列字母转数字
        
        Args:
            col: 列字母
        
        Returns:
            列号
        """
        num = 0
        for char in col.upper():
            num = num * 26 + (ord(char) - ord('A') + 1)
        return num
    
    def _estimate_end_time(self, length: int) -> str:
        """
        推测结束时间
        
        Args:
            length: 时间点数量
        
        Returns:
            结束时间字符串
        """
        # 假设从2023年3月开始，按月计算
        start_year = 2023
        start_month = 3
        
        end_month = start_month + length - 1
        end_year = start_year + (end_month - 1) // 12
        end_month = (end_month - 1) % 12 + 1
        
        return f"{end_year}-{end_month:02d}"


# 测试代码
if __name__ == "__main__":
    from core.excel_parser import ExcelParser
    
    parser = ExcelParser()
    extractor = EntityExtractor()
    
    # 解析Excel
    excel_file = "../数字化系统财务模型边界【抽水蓄能】v15(亏损弥补+分红预提税+净资产税+折旧摊销优化）.xlsx"
    
    if os.path.exists(excel_file):
        print("解析Excel...")
        cells = parser.parse_excel(excel_file)
        
        print(f"Cell节点数: {len(cells)}")
        
        print("\n提取Entity节点...")
        entities, edges = extractor.extract_entities(cells)
        
        print(f"Entity节点数: {len(entities)}")
        print(f"关系数: {len(edges)}")
        
        # 显示示例
        print("\nEntity示例:")
        for entity in entities[:5]:
            print(f"  {entity}")
        
        print("\n关系示例:")
        for edge in edges[:5]:
            print(f"  {edge}")
"""
Excel解析器：将Excel文件解析为CellNode列表

功能：
1. 读取Excel文件（支持.xlsx格式）
2. 遍历所有Sheet和单元格
3. 提取值和公式
4. 识别表头和数据区域
5. 导出为JSON格式
"""

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from typing import List, Dict, Optional, Tuple
import json
import os

from models.cell_node import CellNode
from core.formula_parser import FormulaParser
from config.settings import settings


class ExcelParser:
    """
    Excel解析器
    
    将Excel财务模型转换为CellNode节点列表，保留所有数据和公式关系
    """
    
    def __init__(self):
        self.formula_parser = FormulaParser()
        self.head_rows_cache = {}  # 缓存各Sheet的表头行
    
    def parse_excel(self, file_path: str, parse_formula: bool = True) -> List[CellNode]:
        """
        解析Excel文件
        
        Args:
            file_path: Excel文件路径
            parse_formula: 是否解析公式依赖
        
        Returns:
            CellNode列表
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Excel文件不存在: {file_path}")
        
        # 加载Excel（保留公式，不计算值）
        wb = load_workbook(file_path, data_only=False)
        
        nodes = []
        
        # 遍历所有Sheet
        for sheet_name in wb.sheetnames:
            sheet = wb[sheet_name]
            sheet_nodes = self._parse_sheet(sheet, sheet_name, parse_formula)
            nodes.extend(sheet_nodes)
            
            # 缓存表头信息
            self.head_rows_cache[sheet_name] = self._detect_head_rows(sheet)
        
        wb.close()
        
        return nodes
    
    def _parse_sheet(self, sheet, sheet_name: str, parse_formula: bool) -> List[CellNode]:
        """
        解析单个Sheet
        
        Args:
            sheet: openpyxl Sheet对象
            sheet_name: Sheet名称
            parse_formula: 是否解析公式
        
        Returns:
            CellNode列表
        """
        nodes = []
        
        # 检测表头行
        head_rows = self._detect_head_rows(sheet)
        
        # 遍历所有单元格
        for row_idx in range(1, sheet.max_row + 1):
            for col_idx in range(1, sheet.max_column + 1):
                cell = sheet.cell(row=row_idx, column=col_idx)
                
                # 只解析非空单元格
                if cell.value is not None:
                    node = self._create_cell_node(
                        sheet_name, row_idx, col_idx, 
                        cell, head_rows, parse_formula
                    )
                    
                    if node:
                        nodes.append(node)
        
        return nodes
    
    def _detect_head_rows(self, sheet) -> List[int]:
        """
        检测表头行
        
        启发式规则：
        - 前10行中，包含多个文本单元格的行可能是表头
        - 表头行通常包含"类别"、"序号"、"参数"等关键词
        
        Args:
            sheet: openpyxl Sheet对象
        
        Returns:
            表头行号列表
        """
        head_rows = []
        
        # 检查前10行
        for row_idx in range(1, min(11, sheet.max_row + 1)):
            text_count = 0
            has_header_keywords = False
            
            for col_idx in range(1, min(10, sheet.max_column + 1)):
                cell = sheet.cell(row=row_idx, column=col_idx)
                value = cell.value
                
                if isinstance(value, str) and value.strip():
                    text_count += 1
                    
                    # 检查关键词
                    keywords = ["类别", "序号", "参数", "项目", "名称", "单位", "年份", "合计"]
                    if any(kw in value for kw in keywords):
                        has_header_keywords = True
            
            # 判断是否为表头行
            if text_count >= 3 or has_header_keywords:
                head_rows.append(row_idx)
        
        return head_rows
    
    def _create_cell_node(self, sheet_name: str, row: int, col: int,
                          cell, head_rows: List[int], 
                          parse_formula: bool) -> Optional[CellNode]:
        """
        创建Cell节点
        
        Args:
            sheet_name: Sheet名称
            row: 行号
            col: 列号
            cell: openpyxl Cell对象
            head_rows: 表头行列表
            parse_formula: 是否解析公式
        
        Returns:
            CellNode实例
        """
        # 获取列字母
        col_letter = get_column_letter(col)
        
        # 获取值
        value = cell.value
        
        # 判断是否为公式
        formula = None
        if isinstance(value, str) and value.startswith('='):
            formula = value
            # 公式单元格的值需要后续计算，这里暂时设为None
            value = None
        
        # 创建Cell节点
        node = CellNode.from_excel(sheet_name, row, col_letter, value, formula)
        
        # 标记是否为表头
        if row in head_rows:
            node.is_head = True
            node.cell_type = "header"
        
        # 解析公式依赖
        if parse_formula and formula:
            parsed = self.formula_parser.parse_formula(formula, sheet_name)
            node.formula_parsed = parsed
        
        return node
    
    def parse_to_json(self, file_path: str, output_path: str, 
                      parse_formula: bool = True) -> Dict:
        """
        解析Excel并导出为JSON
        
        Args:
            file_path: Excel文件路径
            output_path: JSON输出路径
            parse_formula: 是否解析公式
        
        Returns:
            {
                "cells": CellNode列表（字典格式）,
                "metadata": 解析统计信息
            }
        """
        # 解析Excel
        nodes = self.parse_excel(file_path, parse_formula)
        
        # 转换为字典
        cells_data = [node.to_dict() for node in nodes]
        
        # 统计信息
        formula_count = sum(1 for node in nodes if node.formula_raw)
        header_count = sum(1 for node in nodes if node.is_head)
        sheets = list(set(node.sheet for node in nodes))
        
        result = {
            "cells": cells_data,
            "metadata": {
                "source_file": os.path.basename(file_path),
                "total_cells": len(nodes),
                "formula_cells": formula_count,
                "header_cells": header_count,
                "sheets": sheets,
                "sheet_count": len(sheets),
                "parse_formula": parse_formula
            }
        }
        
        # 导出JSON
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        return result
    
    def get_sheet_summary(self, nodes: List[CellNode], sheet_name: str) -> Dict:
        """
        获取Sheet摘要信息
        
        Args:
            nodes: CellNode列表
            sheet_name: Sheet名称
        
        Returns:
            Sheet摘要
        """
        sheet_nodes = [n for n in nodes if n.sheet == sheet_name]
        
        if not sheet_nodes:
            return {"sheet": sheet_name, "exists": False}
        
        max_row = max(n.row for n in sheet_nodes)
        max_col_letter = max(n.col for n in sheet_nodes)
        max_col_num = self.formula_parser._col_to_num(max_col_letter)
        
        formula_nodes = [n for n in sheet_nodes if n.formula_raw]
        
        return {
            "sheet": sheet_name,
            "exists": True,
            "cell_count": len(sheet_nodes),
            "max_row": max_row,
            "max_col": max_col_letter,
            "max_col_num": max_col_num,
            "formula_count": len(formula_nodes),
            "has_time_series": self._detect_time_series(sheet_nodes)
        }
    
    def _detect_time_series(self, nodes: List[CellNode]) -> bool:
        """
        检测是否存在时间序列数据
        
        简化规则：检查是否有连续的数值列（F列之后）
        """
        col_counts = {}
        
        for node in nodes:
            col_num = self.formula_parser._col_to_num(node.col)
            if col_num >= 6:  # F列之后
                if node.value_type == "number":
                    col_counts[node.col] = col_counts.get(node.col, 0) + 1
        
        # 如果有多个连续数值列，可能是时间序列
        if len(col_counts) >= 3:
            return True
        
        return False
    
    def quick_parse(self, file_path: str, max_rows: int = 50) -> List[CellNode]:
        """
        快速解析（只解析前几行，用于预览）
        
        Args:
            file_path: Excel文件路径
            max_rows: 最大行数
        
        Returns:
            CellNode列表
        """
        wb = load_workbook(file_path, data_only=False)
        
        nodes = []
        
        for sheet_name in wb.sheetnames[:3]:  # 只解析前3个Sheet
            sheet = wb[sheet_name]
            
            for row_idx in range(1, min(max_rows + 1, sheet.max_row + 1)):
                for col_idx in range(1, min(20, sheet.max_column + 1)):
                    cell = sheet.cell(row=row_idx, column=col_idx)
                    
                    if cell.value is not None:
                        col_letter = get_column_letter(col_idx)
                        node = CellNode.from_excel(
                            sheet_name, row_idx, col_letter, cell.value
                        )
                        nodes.append(node)
        
        wb.close()
        
        return nodes


# 测试代码
if __name__ == "__main__":
    parser = ExcelParser()
    
    # 测试快速解析
    print("=" * 60)
    print("Excel解析器测试")
    print("=" * 60)
    
    # 检查是否有Excel文件
    test_file = "../数字化系统财务模型边界【抽水蓄能】v15(亏损弥补+分红预提税+净资产税+折旧摊销优化）.xlsx"
    
    if os.path.exists(test_file):
        print(f"\n解析文件: {test_file}")
        
        # 快速预览
        nodes = parser.quick_parse(test_file, max_rows=20)
        
        print(f"\n预览解析结果（前20行）:")
        print(f"  Cell数量: {len(nodes)}")
        
        # 显示前5个节点
        for node in nodes[:5]:
            print(f"  {node}")
        
        # 完整解析并导出JSON
        print(f"\n完整解析并导出...")
        result = parser.parse_to_json(
            test_file,
            "../data/json/cell_nodes_test.json"
        )
        
        print(f"\n解析统计:")
        print(f"  总Cell数: {result['metadata']['total_cells']}")
        print(f"  公式Cell数: {result['metadata']['formula_cells']}")
        print(f"  表头Cell数: {result['metadata']['header_cells']}")
        print(f"  Sheet数: {result['metadata']['sheet_count']}")
        print(f"  Sheet列表: {result['metadata']['sheets']}")
        
        # Sheet摘要
        print(f"\nSheet摘要:")
        for sheet_name in result['metadata']['sheets'][:3]:
            summary = parser.get_sheet_summary(nodes, sheet_name)
            print(f"  {sheet_name}: {summary.get('cell_count', 0)}个Cell")
    else:
        print(f"测试文件不存在: {test_file}")
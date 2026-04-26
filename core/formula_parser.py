"""
公式解析器：解析Excel公式中的单元格引用关系

支持的公式格式：
- 本地引用：$I$250, $I250, I$250, I250
- 跨Sheet引用：参数输入表!$I$250
- 范围引用：参数输入表!$I$250:$I$260
- 函数引用：SUM(A1:A10), IF(A1>B1, A1, B1)
"""

import re
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass


@dataclass
class CellReference:
    """
    单元格引用结构
    """
    cell_id: str          # 标准化ID：sheet_row_col
    sheet: str            # Sheet名称
    col: str              # 列字母
    row: int              # 行号
    col_absolute: bool    # 列是否绝对引用
    row_absolute: bool    # 行是否绝对引用
    ref_type: str         # 引用类型：single/range_start/range_end


class FormulaParser:
    """
    公式解析器
    
    功能：
    1. 解析公式中的单元格引用
    2. 处理跨Sheet引用
    3. 展开范围引用（如A1:A10）
    4. 识别公式运算符和函数
    """
    
    # 单元格引用正则表达式
    # 格式：(Sheet!)(Col)(Row)，支持$绝对引用
    CELL_REF_PATTERN = re.compile(
        r"(?:([^!]+)!)?(\$?[A-Z]+\$?\d+)"
    )
    
    # 列字母正则
    COL_PATTERN = re.compile(r"(\$?[A-Z]+)")
    
    # 行号正则
    ROW_PATTERN = re.compile(r"(\$?\d+)")
    
    def parse_formula(self, formula: str, current_sheet: str) -> Dict:
        """
        解析公式，返回结构化结果
        
        Args:
            formula: 公式字符串（如 "=D8+D9"）
            current_sheet: 当前Sheet名称（用于无Sheet前缀的引用）
        
        Returns:
            {
                "refs": [CellReference结构列表],
                "operators": ["+", "-", "*", "/"],
                "functions": ["SUM", "IF", ...],
                "is_cross_sheet": bool,
                "original": formula,
                "parsed_text": 解析后的文本描述
            }
        """
        if not formula:
            return {"refs": [], "operators": [], "functions": [], "is_cross_sheet": False}
        
        # 移除等号
        formula_body = formula.strip()
        if formula_body.startswith('='):
            formula_body = formula_body[1:]
        
        refs = []
        operators = []
        functions = []
        is_cross_sheet = False
        
        # 提取函数名
        functions = self._extract_functions(formula_body)
        
        # 提取单元格引用（包括范围）
        range_refs = self._extract_range_refs(formula_body, current_sheet)
        single_refs = self._extract_single_refs(formula_body, current_sheet)
        
        # 合并引用
        all_refs = range_refs + single_refs
        
        # 去重并标准化
        unique_refs = []
        seen_ids = set()
        
        for ref in all_refs:
            if ref.cell_id not in seen_ids:
                unique_refs.append({
                    "cell_id": ref.cell_id,
                    "sheet": ref.sheet,
                    "col": ref.col,
                    "row": ref.row,
                    "col_absolute": ref.col_absolute,
                    "row_absolute": ref.row_absolute
                })
                seen_ids.add(ref.cell_id)
                
                if ref.sheet != current_sheet:
                    is_cross_sheet = True
        
        # 提取运算符
        operators = self._extract_operators(formula_body)
        
        return {
            "refs": unique_refs,
            "operators": operators,
            "functions": functions,
            "is_cross_sheet": is_cross_sheet,
            "original": formula,
            "ref_count": len(unique_refs)
        }
    
    def _extract_single_refs(self, formula: str, current_sheet: str) -> List[CellReference]:
        """
        提取单个单元格引用
        
        处理格式：
        - I250
        - $I$250
        - $I250
        - I$250
        - 参数输入表!I250
        """
        refs = []
        
        # 匹配所有单元格引用
        matches = self.CELL_REF_PATTERN.finditer(formula)
        
        for match in matches:
            sheet_ref = match.group(1)  # Sheet部分（可能为None）
            cell_ref = match.group(2)   # 单元格部分
            
            # 确定Sheet
            sheet = sheet_ref if sheet_ref else current_sheet
            
            # 解析单元格引用
            parsed = self._parse_cell_ref(cell_ref, sheet)
            
            if parsed:
                refs.append(parsed)
        
        return refs
    
    def _extract_range_refs(self, formula: str, current_sheet: str) -> List[CellReference]:
        """
        提取范围引用并展开
        
        处理格式：
        - A1:A10
        - $A$1:$A$10
        - Sheet!A1:A10
        - Sheet!$A$1:$A$10
        
        Returns:
            展开后的单个Cell引用列表
        """
        refs = []
        
        # 范围引用正则：(Sheet!)(Cell1):(Cell2)
        range_pattern = re.compile(
            r"(?:([^!]+)!)?(\$?[A-Z]+\$?\d+):(\$?[A-Z]+\$?\d+)"
        )
        
        matches = range_pattern.finditer(formula)
        
        for match in matches:
            sheet_ref = match.group(1)
            start_cell = match.group(2)
            end_cell = match.group(3)
            
            sheet = sheet_ref if sheet_ref else current_sheet
            
            # 解析起始和结束单元格
            start_parsed = self._parse_cell_ref(start_cell, sheet)
            end_parsed = self._parse_cell_ref(end_cell, sheet)
            
            if start_parsed and end_parsed:
                # 展开范围
                expanded_refs = self._expand_range(start_parsed, end_parsed)
                refs.extend(expanded_refs)
        
        return refs
    
    def _parse_cell_ref(self, cell_ref: str, sheet: str) -> Optional[CellReference]:
        """
        解析单个单元格引用
        
        Args:
            cell_ref: 单元格引用（如 "$I$250", "I250"）
            sheet: Sheet名称
        
        Returns:
            CellReference结构
        """
        # 处理绝对引用符号
        col_absolute = False
        row_absolute = False
        
        # 移除$符号并记录绝对引用
        cleaned_ref = cell_ref
        
        if cleaned_ref.startswith('$'):
            col_absolute = True
            cleaned_ref = cleaned_ref[1:]
        
        # 分离列和行
        col_match = re.match(r"([A-Z]+)", cleaned_ref)
        row_match = re.search(r"(\d+)", cleaned_ref)
        
        if not col_match or not row_match:
            return None
        
        col = col_match.group(1)
        
        # 检查行是否绝对引用（如 I$250）
        row_str = row_match.group(1)
        if '$' in cleaned_ref:
            row_absolute = True
        
        row = int(row_str)
        
        # 创建标准化ID
        cell_id = f"{sheet}_{row}_{col}"
        
        return CellReference(
            cell_id=cell_id,
            sheet=sheet,
            col=col,
            row=row,
            col_absolute=col_absolute,
            row_absolute=row_absolute,
            ref_type="single"
        )
    
    def _expand_range(self, start: CellReference, end: CellReference) -> List[CellReference]:
        """
        展开范围引用
        
        例如：A1:A10 → [A1, A2, A3, ..., A10]
        
        Args:
            start: 范围起始单元格
            end: 范围结束单元格
        
        Returns:
            展开后的Cell引用列表
        """
        refs = []
        
        # 列转数字
        start_col_num = self._col_to_num(start.col)
        end_col_num = self._col_to_num(end.col)
        
        # 确保范围有效
        if start_col_num > end_col_num or start.row > end.row:
            return refs
        
        # 展开范围
        for row in range(start.row, end.row + 1):
            for col_num in range(start_col_num, end_col_num + 1):
                col_letter = self._num_to_col(col_num)
                cell_id = f"{start.sheet}_{row}_{col_letter}"
                
                refs.append(CellReference(
                    cell_id=cell_id,
                    sheet=start.sheet,
                    col=col_letter,
                    row=row,
                    col_absolute=False,
                    row_absolute=False,
                    ref_type="range_expanded"
                ))
        
        return refs
    
    def _col_to_num(self, col: str) -> int:
        """
        列字母转数字
        
        A→1, B→2, ..., Z→26, AA→27, AB→28
        
        Args:
            col: 列字母（不含$符号）
        
        Returns:
            列号
        """
        num = 0
        for char in col.upper():
            num = num * 26 + (ord(char) - ord('A') + 1)
        return num
    
    def _num_to_col(self, num: int) -> str:
        """
        数字转列字母
        
        1→A, 26→Z, 27→AA
        
        Args:
            num: 列号
        
        Returns:
            列字母
        """
        col = ""
        while num > 0:
            num, remainder = divmod(num - 1, 26)
            col = chr(65 + remainder) + col
        return col
    
    def _extract_operators(self, formula: str) -> List[str]:
        """
        提取公式中的运算符
        
        运算符：+ - * / ^ < > = <= >= <>
        """
        operators = []
        
        # 常见运算符
        op_pattern = re.compile(r'[+\-*/^<>=]+')
        matches = op_pattern.finditer(formula)
        
        for match in matches:
            op = match.group()
            # 过滤掉可能误识别的部分（如 <= 中的 <）
            if op in ['+', '-', '*', '/', '^', '<', '>', '=', '<=', '>=', '<>']:
                operators.append(op)
        
        return operators
    
    def _extract_functions(self, formula: str) -> List[str]:
        """
        提取公式中的函数名
        
        常见函数：SUM, IF, VLOOKUP, INDEX, MATCH, MAX, MIN, AVERAGE
        """
        functions = []
        
        # 函数名正则（大写字母开头，后跟字母数字）
        func_pattern = re.compile(r'([A-Z][A-Z0-9]*)\(')
        matches = func_pattern.finditer(formula)
        
        for match in matches:
            func_name = match.group(1)
            functions.append(func_name)
        
        return functions
    
    def validate_formula(self, formula: str) -> Dict:
        """
        验证公式语法
        
        Returns:
            {
                "is_valid": bool,
                "errors": [],
                "warnings": []
            }
        """
        result = {
            "is_valid": True,
            "errors": [],
            "warnings": []
        }
        
        if not formula:
            result["errors"].append("公式为空")
            result["is_valid"] = False
            return result
        
        # 检查括号匹配
        open_count = formula.count('(')
        close_count = formula.count(')')
        
        if open_count != close_count:
            result["errors"].append(f"括号不匹配：{open_count}个开括号，{close_count}个闭括号")
            result["is_valid"] = False
        
        # 检查引用数量
        parsed = self.parse_formula(formula, "temp")
        if parsed["ref_count"] > 100:
            result["warnings"].append(f"引用数量过多：{parsed['ref_count']}个")
        
        return result
    
    def generate_dependency_list(self, formula: str, current_sheet: str) -> List[str]:
        """
        生成依赖列表（仅Cell ID）
        
        Args:
            formula: 公式字符串
            current_sheet: 当前Sheet
        
        Returns:
            依赖Cell ID列表
        """
        parsed = self.parse_formula(formula, current_sheet)
        return [ref["cell_id"] for ref in parsed["refs"]]
    
    def reconstruct_formula(self, parsed: Dict, cell_mapping: Dict = None) -> str:
        """
        重构公式（可能用于替换引用）
        
        Args:
            parsed: 解析后的公式结构
            cell_mapping: Cell ID映射表（可选）
        
        Returns:
            重构后的公式字符串
        """
        # 简化实现：返回原始公式
        return parsed.get("original", "")


# 测试代码
if __name__ == "__main__":
    parser = FormulaParser()
    
    # 测试各种公式格式
    test_cases = [
        ("=D8+D9", "参数输入表"),
        ("=$I$250", "参数输入表"),
        ("=参数输入表!$I$250", "利润表"),
        ("=参数输入表!$I$250:$I$260", "利润表"),
        ("=SUM(A1:A10)", "利润表"),
        ("=IF(A1>B1,A1,B1)", "利润表"),
        ("=利润表!D10+参数输入表!E5", "现金流量表"),
    ]
    
    print("=" * 60)
    print("公式解析测试")
    print("=" * 60)
    
    for formula, sheet in test_cases:
        print(f"\n公式: {formula}")
        print(f"Sheet: {sheet}")
        
        parsed = parser.parse_formula(formula, sheet)
        
        print(f"引用数: {parsed['ref_count']}")
        print(f"跨Sheet: {parsed['is_cross_sheet']}")
        print(f"依赖列表: {parser.generate_dependency_list(formula, sheet)}")
        
        if parsed['functions']:
            print(f"函数: {parsed['functions']}")
        
        if parsed['operators']:
            print(f"运算符: {parsed['operators']}")
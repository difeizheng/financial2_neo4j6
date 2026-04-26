"""
可视化组件：用于Streamlit界面的图谱可视化

功能：
1. pyvis交互式图谱
2. Plotly图表
3. 数据表格渲染
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from typing import Dict, List
import os
import tempfile


class GraphVisualizer:
    """
    图谱可视化组件
    
    使用pyvis生成交互式图谱
    """
    
    def render_dependency_graph_html(self, graph_data: Dict,
                                      sheet_filter: List[str] = None,
                                      node_limit: int = 100) -> str:
        """
        生成依赖关系图HTML
        
        Args:
            graph_data: 图谱数据
            sheet_filter: Sheet过滤（可选）
            node_limit: 节点数量限制
        
        Returns:
            HTML文件路径
        """
        try:
            from pyvis.network import Network
        except ImportError:
            return None
        
        net = Network(height="500px", width="100%", directed=True)
        
        # 添加节点
        cells = graph_data.get('cells', [])
        
        if sheet_filter:
            cells = [c for c in cells if c['sheet'] in sheet_filter]
        
        cells = cells[:node_limit]
        
        for cell in cells:
            # 节点颜色
            color = "#97c2fc"  # 默认蓝色
            if cell.get('formula_raw'):
                color = "#ff9999"  # 公式Cell红色
            if cell.get('is_head'):
                color = "#ffcc00"  # 表头黄色
            
            net.add_node(
                cell['id'],
                label=f"{cell['col']}{cell['row']}",
                title=f"{cell['id']}\n值: {cell['value']}",
                color=color,
                size=15
            )
        
        # 添加边
        edges = [e for e in graph_data.get('edges', []) 
                if e['type'] == 'FORMULA_DEP'][:node_limit]
        
        for edge in edges:
            try:
                net.add_edge(edge['source'], edge['target'], color="#888")
            except:
                pass
        
        # 保存HTML
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.html')
        net.save_graph(temp_file.name)
        
        return temp_file.name
    
    def render_entity_bar_chart(self, entities: List[Dict]) -> go.Figure:
        """
        渲染Entity柱状图
        
        Args:
            entities: Entity列表
        
        Returns:
            Plotly图表对象
        """
        # 准备数据
        data = []
        for entity in entities[:20]:
            if entity.get('total_value') is not None:
                data.append({
                    "name": entity.get('name', 'Unknown')[:20],
                    "value": entity.get('total_value', 0)
                })
        
        if not data:
            return go.Figure()
        
        df = pd.DataFrame(data)
        
        fig = go.Figure(data=[
            go.Bar(
                x=df['name'],
                y=df['value'],
                marker_color='#00ccff'
            )
        ])
        
        fig.update_layout(
            title="Entity数值分布",
            xaxis_title="Entity名称",
            yaxis_title="数值",
            height=400
        )
        
        return fig
    
    def render_edge_type_pie(self, edges: List[Dict]) -> go.Figure:
        """
        渲染关系类型饼图
        
        Args:
            edges: 关系列表
        
        Returns:
            Plotly图表对象
        """
        # 统计关系类型
        type_counts = {}
        for edge in edges:
            type_counts[edge['type']] = type_counts.get(edge['type'], 0) + 1
        
        if not type_counts:
            return go.Figure()
        
        fig = go.Figure(data=[
            go.Pie(
                labels=list(type_counts.keys()),
                values=list(type_counts.values()),
                marker_colors=['#00ccff', '#ffcc00', '#ff9999', '#ccffcc']
            )
        ])
        
        fig.update_layout(
            title="关系类型分布",
            height=400
        )
        
        return fig
    
    def render_sheet_heatmap(self, cells: List[Dict], sheet: str) -> go.Figure:
        """
        渲染Sheet热力图
        
        Args:
            cells: Cell列表
            sheet: Sheet名称
        
        Returns:
            Plotly图表对象
        """
        # 筛选该Sheet的Cell
        sheet_cells = [c for c in cells if c['sheet'] == sheet][:100]
        
        if not sheet_cells:
            return go.Figure()
        
        # 创建矩阵数据
        rows = sorted(set(c['row'] for c in sheet_cells))
        cols = sorted(set(c['col'] for c in sheet_cells))
        
        # 构建Z矩阵
        z_matrix = [[0 for _ in cols] for _ in rows]
        
        for cell in sheet_cells:
            row_idx = rows.index(cell['row'])
            col_idx = cols.index(cell['col'])
            
            value = cell.get('value')
            if isinstance(value, (int, float)):
                z_matrix[row_idx][col_idx] = value
        
        fig = go.Figure(data=go.Heatmap(
            z=z_matrix,
            x=cols,
            y=rows,
            colorscale='Blues'
        ))
        
        fig.update_layout(
            title=f"{sheet} 数据分布",
            xaxis_title="列",
            yaxis_title="行",
            height=500
        )
        
        return fig


class TableRenderer:
    """
    表格渲染组件
    """
    
    def render_cells_table(self, cells: List[Dict], limit: int = 50):
        """
        渲染Cell表格
        
        Args:
            cells: Cell列表
            limit: 显示数量限制
        """
        df = pd.DataFrame(cells[:limit])
        
        # 选择显示列
        display_cols = ['id', 'sheet', 'row', 'col', 'value', 'value_type', 'formula_raw']
        
        available_cols = [c for c in display_cols if c in df.columns]
        
        st.dataframe(df[available_cols], use_container_width=True)
    
    def render_entities_table(self, entities: List[Dict], limit: int = 30):
        """
        渲染Entity表格
        
        Args:
            entities: Entity列表
            limit: 显示数量限制
        """
        df = pd.DataFrame(entities[:limit])
        
        display_cols = ['id', 'name', 'sheet', 'row', 'unit', 'total_value', 'entity_type']
        
        available_cols = [c for c in display_cols if c in df.columns]
        
        st.dataframe(df[available_cols], use_container_width=True)
    
    def render_businesses_table(self, businesses: List[Dict]):
        """
        渲染Business表格
        
        Args:
            businesses: Business列表
        """
        df = pd.DataFrame(businesses)
        
        # 计算Entity数量
        df['entity_count'] = df['entity_ids'].apply(lambda x: len(x) if isinstance(x, list) else 0)
        
        display_cols = ['id', 'name', 'sheet', 'business_type', 'entity_count']
        
        available_cols = [c for c in display_cols if c in df.columns]
        
        st.dataframe(df[available_cols], use_container_width=True)


# 测试代码
if __name__ == "__main__":
    print("可视化组件模块加载成功")
    print("  - GraphVisualizer: pyvis图谱 + Plotly图表")
    print("  - TableRenderer: Streamlit表格渲染")
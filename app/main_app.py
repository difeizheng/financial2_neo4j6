"""
Streamlit主应用：财务模型知识图谱系统

功能页面：
1. Excel上传与解析
2. 图谱可视化
3. 变化传播分析
4. 智能问答（基础版）
5. 数据管理
"""

import streamlit as st
import os
import json
import sys

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import settings
from core.excel_parser import ExcelParser
from core.graph_builder import GraphBuilder
from core.graph_writer import GraphWriter
from core.qa_engine import QAEngine
from utils.neo4j_client import Neo4jClient

# 页面配置
st.set_page_config(
    page_title="财务模型知识图谱系统",
    page_icon=":bar_chart:",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 侧边栏标题
st.sidebar.title("财务模型知识图谱系统")
st.sidebar.markdown("---")


def main():
    """主函数"""
    
    # 导航选择
    page = st.sidebar.radio(
        "功能导航",
        ["Excel上传解析", "图谱可视化", "智能问答", "变化分析", "数据管理"]
    )
    
    # 根据选择显示页面
    if page == "Excel上传解析":
        show_upload_page()
    elif page == "图谱可视化":
        show_graph_page()
    elif page == "智能问答":
        show_qa_page()
    elif page == "变化分析":
        show_change_page()
    elif page == "数据管理":
        show_data_page()
    
    # 底部信息
    st.sidebar.markdown("---")
    st.sidebar.info(f"系统版本: v1.0")


def show_upload_page():
    """Excel上传解析页面"""
    st.title("Excel上传与解析")
    
    # 文件上传
    uploaded_file = st.file_uploader(
        "上传财务模型Excel文件",
        type=["xlsx"],
        help="支持.xlsx格式，解析后生成知识图谱"
    )
    
    if uploaded_file:
        st.success(f"已上传: {uploaded_file.name}")
        
        # 解析选项
        col1, col2, col3 = st.columns(3)
        parse_formula = col1.checkbox("解析公式依赖", value=True)
        export_json = col2.checkbox("导出JSON文件", value=True)
        import_neo4j = col3.checkbox("导入Neo4j", value=False,
                                     help="需要Neo4j服务已启动")
        
        # 解析按钮
        if st.button("开始解析", type="primary"):
            with st.spinner("解析中..."):
                try:
                    # 保存上传文件
                    save_path = os.path.join(settings.EXCEL_PATH, uploaded_file.name)
                    os.makedirs(settings.EXCEL_PATH, exist_ok=True)
                    
                    with open(save_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())
                    
                    # 执行解析
                    parser = ExcelParser()
                    cell_nodes = parser.parse_excel(save_path, parse_formula)
                    
                    # 构建图谱
                    builder = GraphBuilder()
                    graph_data = builder.build_full_graph(cell_nodes)
                    
                    # 导出JSON
                    if export_json:
                        json_path = os.path.join(
                            settings.JSON_EXPORT_PATH,
                            uploaded_file.name.replace('.xlsx', '.json')
                        )
                        builder.export_to_json(graph_data, json_path)
                        
                        # 保存到session state
                        st.session_state['graph_data'] = graph_data
                        st.session_state['json_path'] = json_path
                    
                    # 显示统计
                    st.subheader("解析结果统计")
                    col1, col2, col3, col4 = st.columns(4)
                    
                    col1.metric("Cell节点", graph_data['metadata']['total_cells'])
                    col2.metric("Entity节点", graph_data['metadata']['total_entities'])
                    col3.metric("Business节点", graph_data['metadata']['total_businesses'])
                    col4.metric("关系边", graph_data['metadata']['total_edges'])
                    
                    # 导入Neo4j
                    if import_neo4j:
                        st.subheader("导入Neo4j")
                        
                        try:
                            # 初始化Neo4j客户端
                            neo4j_client = Neo4jClient()
                            
                            # 尝试连接
                            if neo4j_client.connect():
                                st.success("Neo4j连接成功")
                                
                                # 导入选项
                                clear_existing = st.checkbox("清空现有数据", value=True,
                                                           help="导入前清空Neo4j中的现有图谱数据")
                                
                                if st.button("执行导入", type="primary"):
                                    with st.spinner("导入中..."):
                                        # 创建写入器
                                        writer = GraphWriter(neo4j_client)
                                        
                                        # 执行导入
                                        writer.write_full_graph(
                                            graph_data,
                                            clear_existing=clear_existing,
                                            batch_size=5000
                                        )
                                        
                                        # 获取最终统计
                                        stats = neo4j_client.get_graph_stats()
                                        
                                        st.success("导入完成！")
                                        
                                        # 显示Neo4j统计
                                        st.subheader("Neo4j统计")
                                        col1, col2, col3, col4 = st.columns(4)
                                        col1.metric("Cell节点", stats.get('cells', 0))
                                        col2.metric("Entity节点", stats.get('entities', 0))
                                        col3.metric("Business节点", stats.get('businesses', 0))
                                        col4.metric("关系边", stats.get('edges', 0))
                                        
                                        # 保存导入状态
                                        st.session_state['neo4j_imported'] = True
                                        
                                # 关闭连接（在页面离开时）
                                # neo4j_client.close()
                                
                            else:
                                st.error("Neo4j连接失败，请检查服务是否启动")
                                st.info(f"Neo4j URI: {settings.NEO4J_URI}")
                                
                        except Exception as e:
                            st.error(f"Neo4j导入失败: {e}")
                            import traceback
                            st.text(traceback.format_exc())
                    
                    # 数据预览
                    st.subheader("数据预览")
                    
                    tab1, tab2, tab3 = st.tabs(["Cell节点", "Entity节点", "Business节点"])
                    
                    with tab1:
                        # 显示前20个Cell
                        import pandas as pd
                        df_cells = pd.DataFrame(graph_data['cells'][:20])
                        st.dataframe(df_cells, use_container_width=True)
                    
                    with tab2:
                        df_entities = pd.DataFrame(graph_data['entities'][:20])
                        st.dataframe(df_entities, use_container_width=True)
                    
                    with tab3:
                        df_businesses = pd.DataFrame(graph_data['businesses'])
                        st.dataframe(df_businesses, use_container_width=True)
                    
                    st.success("解析完成！")
                    
                except Exception as e:
                    st.error(f"解析失败: {e}")
                    import traceback
                    st.text(traceback.format_exc())


def show_graph_page():
    """图谱可视化页面"""
    st.title("图谱可视化")
    
    # 检查是否有图谱数据
    if 'graph_data' not in st.session_state:
        # 从文件加载
        json_files = [f for f in os.listdir(settings.JSON_EXPORT_PATH) 
                     if f.endswith('.json')] if os.path.exists(settings.JSON_EXPORT_PATH) else []
        
        if not json_files:
            st.warning("请先上传并解析Excel文件")
            return
        
        selected_file = st.selectbox("选择图谱数据", json_files)
        
        if selected_file:
            json_path = os.path.join(settings.JSON_EXPORT_PATH, selected_file)
            
            with open(json_path, 'r', encoding='utf-8') as f:
                st.session_state['graph_data'] = json.load(f)
    
    graph_data = st.session_state.get('graph_data')
    
    if graph_data:
        # 显示统计
        st.subheader("图谱统计")
        col1, col2, col3, col4 = st.columns(4)
        
        col1.metric("Cell节点", graph_data['metadata']['total_cells'])
        col2.metric("Entity节点", graph_data['metadata']['total_entities'])
        col3.metric("Business节点", graph_data['metadata']['total_businesses'])
        col4.metric("关系边", graph_data['metadata']['total_edges'])
        
        # 可视化选项
        st.subheader("可视化选项")
        
        view_type = st.radio("视图类型", ["表格视图", "关系统计", "Sheet概览"])
        
        if view_type == "表格视图":
            # 按Sheet筛选
            sheets = list(set(c['sheet'] for c in graph_data['cells']))
            selected_sheet = st.selectbox("选择Sheet", sheets)
            
            # 显示该Sheet的数据
            sheet_cells = [c for c in graph_data['cells'] if c['sheet'] == selected_sheet][:50]
            sheet_entities = [e for e in graph_data['entities'] if e['sheet'] == selected_sheet][:20]
            
            st.subheader(f"{selected_sheet} - Cell节点")
            import pandas as pd
            df = pd.DataFrame(sheet_cells)
            st.dataframe(df, use_container_width=True)
            
            st.subheader(f"{selected_sheet} - Entity节点")
            df_entities = pd.DataFrame(sheet_entities)
            st.dataframe(df_entities, use_container_width=True)
        
        elif view_type == "关系统计":
            # 统计关系类型
            edge_types = {}
            for edge in graph_data['edges']:
                edge_types[edge['type']] = edge_types.get(edge['type'], 0) + 1
            
            st.subheader("关系类型统计")
            for type_name, count in edge_types.items():
                st.write(f"**{type_name}**: {count}")
            
            # 公式依赖示例
            formula_edges = [e for e in graph_data['edges'] if e['type'] == 'FORMULA_DEP'][:10]
            
            st.subheader("公式依赖示例")
            for edge in formula_edges:
                st.write(f"{edge['source']} -> {edge['target']}")
        
        elif view_type == "Sheet概览":
            # 显示每个Sheet的概览
            businesses = graph_data['businesses']
            
            for business in businesses:
                with st.expander(f"{business['name']} ({len(business['entity_ids'])} entities)"):
                    st.write(f"**类型**: {business['business_type']}")
                    st.write(f"**Sheet**: {business['sheet']}")
                    
                    if business['metrics']:
                        st.write("**关键指标**:")
                        for metric_name, metric_info in business['metrics'].items():
                            st.write(f"  {metric_name}: {metric_info.get('value', 'N/A')}")


def show_qa_page():
    """智能问答页面"""
    st.title("智能问答")
    
    # 初始化问答引擎
    qa_engine = None
    
    # 检查是否有图谱数据
    if 'graph_data' in st.session_state:
        qa_engine = QAEngine(graph_data=st.session_state['graph_data'])
        st.success("图谱数据已加载，可进行精准问答")
    else:
        st.warning("请先上传并解析Excel文件以获得更好的问答效果")
        qa_engine = QAEngine()
    
    # 说明
    st.info("当前使用本地规则匹配模式。配置LLM API可获得更智能的回答。")
    
    # 对话历史
    if 'qa_history' not in st.session_state:
        st.session_state['qa_history'] = []
    
    # 显示历史对话
    for turn in st.session_state['qa_history']:
        with st.chat_message(turn['role']):
            st.write(turn['content'])
    
    # 用户输入
    user_input = st.chat_input("输入你的财务问题...")
    
    if user_input:
        # 添加用户消息
        st.session_state['qa_history'].append({
            "role": "user",
            "content": user_input
        })
        
        with st.chat_message("user"):
            st.write(user_input)
        
        # 生成回答
        with st.chat_message("assistant"):
            with st.spinner("思考中..."):
                response = qa_engine.answer_question(user_input)
                
                st.write(response['answer'])
                
                # 显示详情
                with st.expander("查看详情"):
                    st.write("**意图类型**:", response['intent']['type'])
                    st.write("**目标**:", response['intent']['target'] or '未识别')
                    st.write("**数据来源**:", response['source'])
                    st.write("**置信度**:", response['confidence'])
        
        # 添加助手消息到历史
        st.session_state['qa_history'].append({
            "role": "assistant",
            "content": response['answer']
        })
    
    # 清空对话
    if st.button("清空对话"):
        st.session_state['qa_history'] = []
        st.rerun()


def show_change_page():
    """变化分析页面"""
    st.title("变化传播分析")
    
    st.info("此功能需要Neo4j数据库连接，请确保服务已启动")
    
    # 检查图谱数据
    if 'graph_data' not in st.session_state:
        st.warning("请先上传并解析Excel文件")
        return
    
    graph_data = st.session_state['graph_data']
    
    st.subheader("模拟Cell值变化")
    
    col1, col2, col3 = st.columns(3)
    
    # 选择Sheet
    sheets = list(set(c['sheet'] for c in graph_data['cells']))
    selected_sheet = col1.selectbox("选择Sheet", sheets)
    
    # 筛选该Sheet的Cell
    sheet_cells = [c for c in graph_data['cells'] if c['sheet'] == selected_sheet]
    
    # 选择Cell
    cell_options = [c['id'] for c in sheet_cells if c['value_type'] == 'number'][:50]
    selected_cell = col2.selectbox("选择Cell", cell_options)
    
    # 输入新值
    current_value = next((c['value'] for c in sheet_cells if c['id'] == selected_cell), 0)
    new_value = col3.number_input("新值", value=float(current_value) if current_value else 0.0)
    
    # 显示依赖信息
    if selected_cell:
        # 查找公式依赖
        deps = [e for e in graph_data['edges'] 
               if e['source'] == selected_cell and e['type'] == 'FORMULA_DEP']
        
        affected = [e for e in graph_data['edges'] 
                   if e['target'] == selected_cell and e['type'] == 'FORMULA_DEP']
        
        st.subheader("依赖关系")
        col1, col2 = st.columns(2)
        
        col1.write(f"**依赖的Cell**（{len(deps)}个）:")
        for dep in deps[:5]:
            col1.write(f"  {dep['target']}")
        
        col2.write(f"**被依赖的Cell**（{len(affected)}个）:")
        for aff in affected[:5]:
            col2.write(f"  {aff['source']}")
    
    # 执行按钮
    if st.button("模拟变化传播", type="primary"):
        st.info("变化传播功能需要Neo4j连接，演示模式仅显示预估影响")
        
        # 计算预估影响
        affected_count = len([e for e in graph_data['edges'] 
                             if e['target'] == selected_cell and e['type'] == 'FORMULA_DEP'])
        
        st.write(f"\n**预估影响**: {affected_count}个Cell可能需要重新计算")


def show_data_page():
    """数据管理页面"""
    st.title("数据管理")
    
    # 文件列表
    st.subheader("已上传文件")
    
    excel_files = [f for f in os.listdir(settings.EXCEL_PATH) 
                  if f.endswith('.xlsx')] if os.path.exists(settings.EXCEL_PATH) else []
    
    if excel_files:
        st.write(f"Excel文件 ({len(excel_files)}个):")
        for f in excel_files:
            st.write(f"  {f}")
    else:
        st.write("暂无Excel文件")
    
    # JSON文件列表
    st.subheader("已生成图谱")
    
    json_files = [f for f in os.listdir(settings.JSON_EXPORT_PATH) 
                 if f.endswith('.json')] if os.path.exists(settings.JSON_EXPORT_PATH) else []
    
    if json_files:
        import pandas as pd
        file_info = []
        
        for f in json_files:
            path = os.path.join(settings.JSON_EXPORT_PATH, f)
            size = os.path.getsize(path) / 1024 / 1024  # MB
            
            file_info.append({
                "文件名": f,
                "大小(MB)": round(size, 2)
            })
        
        df = pd.DataFrame(file_info)
        st.dataframe(df, use_container_width=True)
    else:
        st.write("暂无图谱数据")
    
    # 数据导出
    st.subheader("数据导出")
    
    export_type = st.radio("导出格式", ["JSON", "CSV"])
    
    if st.button("导出当前图谱数据"):
        if 'graph_data' in st.session_state:
            graph_data = st.session_state['graph_data']
            
            # 导出
            import pandas as pd
            
            if export_type == "CSV":
                # 导出Cell节点
                df_cells = pd.DataFrame(graph_data['cells'])
                csv_path = os.path.join(settings.JSON_EXPORT_PATH, "cells_export.csv")
                df_cells.to_csv(csv_path, index=False, encoding='utf-8-sig')
                
                st.success(f"已导出: {csv_path}")
            else:
                st.info("JSON文件已在生成时自动保存")
    
    # Neo4j导入
    st.subheader("导入到Neo4j")
    
    st.info("选择已生成的JSON文件，导入到Neo4j数据库")
    
    # 选择JSON文件
    if json_files:
        selected_json = st.selectbox("选择JSON文件", json_files)
        
        if st.button("导入到Neo4j", type="primary"):
            try:
                # 加载JSON
                json_path = os.path.join(settings.JSON_EXPORT_PATH, selected_json)
                
                with open(json_path, 'r', encoding='utf-8') as f:
                    graph_data = json.load(f)
                
                # 连接Neo4j
                neo4j_client = Neo4jClient()
                
                if neo4j_client.connect():
                    st.success("Neo4j连接成功")
                    
                    with st.spinner("导入中..."):
                        # 创建写入器
                        writer = GraphWriter(neo4j_client)
                        
                        # 执行导入
                        writer.write_full_graph(
                            graph_data,
                            clear_existing=True,
                            batch_size=5000
                        )
                        
                        # 获取统计
                        stats = neo4j_client.get_graph_stats()
                        
                        st.success("导入完成！")
                        
                        # 显示统计
                        col1, col2, col3, col4 = st.columns(4)
                        col1.metric("Cell节点", stats.get('cells', 0))
                        col2.metric("Entity节点", stats.get('entities', 0))
                        col3.metric("Business节点", stats.get('businesses', 0))
                        col4.metric("关系边", stats.get('edges', 0))
                        
                        # 保存状态
                        st.session_state['graph_data'] = graph_data
                        st.session_state['neo4j_imported'] = True
                        
                else:
                    st.error("Neo4j连接失败")
                    st.info(f"请确保Neo4j服务已启动: {settings.NEO4J_URI}")
                    
            except Exception as e:
                st.error(f"导入失败: {e}")
                import traceback
                st.text(traceback.format_exc())
    else:
        st.warning("没有可导入的JSON文件")


# 运行应用
if __name__ == "__main__":
    main()
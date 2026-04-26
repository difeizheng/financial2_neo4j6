"""
问答引擎：整合LLM和图谱查询，实现智能问答

功能：
1. 问题意图解析
2. 图谱数据查询
3. 自然语言回答生成
4. 多轮对话支持
"""

import json
from typing import Dict, List, Optional
import os

from utils.neo4j_client import Neo4jClient
from utils.llm_client import LLMClient, LocalQAEngine
from core.graph_query import GraphQuery


class QAEngine:
    """
    问答引擎
    
    整合LLM和图谱查询能力
    """
    
    def __init__(self, neo4j_client: Neo4jClient = None, 
                 llm_client: LLMClient = None,
                 graph_data: Dict = None):
        """
        初始化问答引擎
        
        Args:
            neo4j_client: Neo4j客户端（可选）
            llm_client: LLM客户端（可选）
            graph_data: 图谱数据（可选，用于JSON模式）
        """
        self.neo4j = neo4j_client
        self.llm = llm_client or LLMClient()
        self.local_qa = LocalQAEngine()
        self.graph_data = graph_data
        
        if neo4j_client:
            self.query = GraphQuery(neo4j_client)
    
    def answer_question(self, question: str,
                        conversation_history: List[Dict] = None) -> Dict:
        """
        回答用户问题
        
        Args:
            question: 用户问题
            conversation_history: 多轮对话历史
        
        Returns:
            {
                "question": 问题,
                "answer": 回答,
                "intent": 意图,
                "source": 数据来源,
                "confidence": 置信度
            }
        """
        # Step 1: 解析问题意图
        intent = self._parse_intent(question)
        
        # Step 2: 获取相关数据
        data = self._fetch_data(intent)
        
        # Step 3: 生成回答
        answer = self._generate_answer(question, intent, data)
        
        # Step 4: 构建响应
        response = {
            "question": question,
            "answer": answer,
            "intent": intent,
            "source": data.get("source", "unknown"),
            "confidence": intent.get("confidence", 0.8)
        }
        
        return response
    
    def _parse_intent(self, question: str) -> Dict:
        """
        解析问题意图
        
        Args:
            question: 用户问题
        
        Returns:
            意图结构
        """
        # 简化意图解析（基于关键词）
        intent = {
            "type": "VALUE_QUERY",
            "target": None,
            "time_range": None,
            "confidence": 0.8
        }
        
        # 时间关键词
        time_keywords = ["2030", "2025", "2023", "2024", "今年", "明年"]
        for kw in time_keywords:
            if kw in question:
                intent["time_range"] = kw
        
        # 查询类型关键词
        if any(kw in question for kw in ["是多少", "多少", "值"]):
            intent["type"] = "VALUE_QUERY"
        elif any(kw in question for kw in ["变化", "趋势", "历年"]):
            intent["type"] = "TIME_SERIES"
        elif any(kw in question for kw in ["对比", "比较", "差别"]):
            intent["type"] = "COMPARISON"
        elif any(kw in question for kw in ["什么意思", "定义", "解释"]):
            intent["type"] = "EXPLANATION"
        elif any(kw in question for kw in ["公式", "怎么计算", "依赖"]):
            intent["type"] = "DEPENDENCY"
        elif any(kw in question for kw in ["有哪些", "列表", "全部"]):
            intent["type"] = "LIST_QUERY"
        
        # 提取目标关键词
        target_keywords = [
            "建设期", "总投资", "动态投资", "静态投资",
            "贷款利率", "折旧率", "利润", "现金流",
            "资产负债", "成本", "收入", "费用"
        ]
        
        for kw in target_keywords:
            if kw in question:
                intent["target"] = kw
                break
        
        return intent
    
    def _fetch_data(self, intent: Dict) -> Dict:
        """
        获取相关数据
        
        Args:
            intent: 问题意图
        
        Returns:
            数据字典
        """
        data = {"source": "none", "values": []}
        
        # 如果有图谱数据（JSON模式）
        if self.graph_data:
            entities = self.graph_data.get('entities', [])
            
            target = intent.get('target')
            
            if target:
                # 查找匹配的Entity
                for entity in entities:
                    name = entity.get('name', '')
                    
                    if target in name:
                        value = entity.get('total_value', 'N/A')
                        unit = entity.get('unit', '')
                        
                        data["values"].append({
                            "name": name,
                            "value": value,
                            "unit": unit,
                            "entity_id": entity.get('id')
                        })
                        
                        data["source"] = "graph_json"
        
        # 如果有Neo4j连接
        elif self.neo4j and self.neo4j.connected:
            target = intent.get('target')
            
            if target:
                entities = self.query.find_entity_by_name(target)
                
                for entity in entities:
                    data["values"].append({
                        "name": entity.get('name', ''),
                        "value": entity.get('value', 'N/A'),
                        "unit": entity.get('unit', '')
                    })
                
                data["source"] = "neo4j"
        
        return data
    
    def _generate_answer(self, question: str, intent: Dict, data: Dict) -> str:
        """
        生成回答
        
        Args:
            question: 用户问题
            intent: 意图
            data: 数据
        
        Returns:
            回答文本
        """
        intent_type = intent.get('type', 'VALUE_QUERY')
        
        # 如果有数据，基于数据回答
        if data.get('values'):
            values = data['values']
            
            if intent_type == 'VALUE_QUERY':
                first_value = values[0]
                
                return f"{first_value['name']}的值是 {first_value['value']} {first_value['unit']}"
            
            elif intent_type == 'LIST_QUERY':
                items = [f"{v['name']}: {v['value']} {v['unit']}" for v in values[:5]]
                
                return "找到以下相关项目:\n" + "\n".join(items)
            
            elif intent_type == 'EXPLANATION':
                # 解释类问题，使用LLM或本地模板
                if self.llm.is_available():
                    context = json.dumps(values[0], ensure_ascii=False)
                    return self.llm.simple_question(question, context)
                else:
                    return self.local_qa.answer(question, self.graph_data)
        
        # 无数据时，使用LLM或本地模板
        if self.llm.is_available():
            return self.llm.simple_question(question)
        else:
            return self.local_qa.answer(question, self.graph_data)
    
    def chat(self, user_input: str) -> str:
        """
        简单聊天接口
        
        Args:
            user_input: 用户输入
        
        Returns:
            回答文本
        """
        response = self.answer_question(user_input)
        return response['answer']


# Streamlit问答页面集成
def show_qa_page_streamlit():
    """
    Streamlit问答页面
    
    可直接集成到main_app.py中
    """
    import streamlit as st
    
    st.title("智能问答")
    
    # 初始化问答引擎
    qa_engine = None
    
    # 检查是否有图谱数据
    if 'graph_data' in st.session_state:
        qa_engine = QAEngine(graph_data=st.session_state['graph_data'])
    else:
        st.warning("请先上传并解析Excel文件以获得更好的问答效果")
        qa_engine = QAEngine()
    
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


# 测试代码
if __name__ == "__main__":
    print("=" * 60)
    print("问答引擎测试")
    print("=" * 60)
    
    # 加载测试图谱数据
    json_path = "../data/json/full_graph_test.json"
    
    if os.path.exists(json_path):
        with open(json_path, 'r', encoding='utf-8') as f:
            graph_data = json.load(f)
        
        qa = QAEngine(graph_data=graph_data)
        
        # 测试问答
        test_questions = [
            "建设期是多少？",
            "总投资是多少？",
            "贷款利率是什么意思？",
            "有哪些财务指标？"
        ]
        
        print("\n问答测试:")
        
        for q in test_questions:
            response = qa.answer_question(q)
            
            print(f"\n问题: {q}")
            print(f"回答: {response['answer']}")
            print(f"意图: {response['intent']['type']}")
            print(f"来源: {response['source']}")
    else:
        print("图谱数据文件不存在，请先运行第一阶段测试")
        
        # 使用本地问答测试
        qa = QAEngine()
        
        print("\n本地问答测试:")
        answer = qa.chat("建设期是什么意思？")
        print(f"回答: {answer}")
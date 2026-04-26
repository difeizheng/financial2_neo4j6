"""
LLM客户端：封装大模型API调用

支持服务：
1. SiliconFlow（硅基流动）
2. Kimi（月之暗面/Moonshot）
3. 百炼（阿里云DashScope）
4. 通义千问（阿里云DashScope）
5. Claude API
6. OpenAI GPT
7. 本地模型

结构化输出、上下文管理

注意：使用前需在.env文件中配置API_KEY
"""

import requests
import json
from typing import Dict, List, Optional
import os
import sys

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import settings


class LLMClient:
    """
    LLM客户端封装
    
    支持多种LLM服务提供商
    """
    
    # 各服务的默认配置
    SERVICE_CONFIGS = {
        "siliconflow": {
            "api_url": "https://api.siliconflow.cn/v1/chat/completions",
            "model": "Qwen/Qwen2.5-72B-Instruct",
            "models": [
                "Qwen/Qwen2.5-72B-Instruct",
                "Qwen/Qwen2.5-32B-Instruct",
                "deepseek-ai/DeepSeek-V2.5",
                "THUDM/glm-4-9b-chat"
            ]
        },
        "kimi": {
            "api_url": "https://api.moonshot.cn/v1/chat/completions",
            "model": "moonshot-v1-8k",
            "models": [
                "moonshot-v1-8k",
                "moonshot-v1-32k",
                "moonshot-v1-128k"
            ]
        },
        "bailian": {
            "api_url": "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
            "model": "qwen-plus",
            "models": [
                "qwen-plus",
                "qwen-turbo",
                "qwen-max",
                "qwen-max-longcontext"
            ]
        },
        "qwen": {
            "api_url": "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
            "model": "qwen-plus",
            "models": [
                "qwen-plus",
                "qwen-turbo",
                "qwen-max",
                "qwen-max-longcontext",
                "qwen2.5-72b-instruct",
                "qwen2.5-32b-instruct",
                "qwen2.5-14b-instruct",
                "qwen2.5-7b-instruct"
            ]
        },
        "claude": {
            "api_url": "https://api.anthropic.com/v1/messages",
            "model": "claude-3-opus-20240229",
            "models": [
                "claude-3-opus-20240229",
                "claude-3-sonnet-20240229",
                "claude-3-haiku-20240307"
            ]
        },
        "gpt": {
            "api_url": "https://api.openai.com/v1/chat/completions",
            "model": "gpt-4",
            "models": [
                "gpt-4",
                "gpt-4-turbo",
                "gpt-3.5-turbo"
            ]
        }
    }
    
    def __init__(self, service_type: str = None, api_key: str = None, 
                 api_url: str = None, model: str = None):
        """
        初始化LLM客户端
        
        Args:
            service_type: 服务类型 (siliconflow/kimi/bailian/qwen/claude/gpt)
            api_key: API密钥
            api_url: API地址
            model: 模型名称
        """
        # 从settings读取配置
        self.service_type = service_type or settings.LLM_API_TYPE or "siliconflow"
        self.api_key = api_key or settings.LLM_API_KEY
        self.api_url = api_url or settings.LLM_API_URL
        self.model = model or settings.LLM_MODEL
        
        if not self.api_key:
            print("警告: LLM API_KEY未配置，请在.env文件中设置")
        
        # 设置默认配置
        self._set_defaults()
        
        print(f"LLM客户端初始化: {self.service_type}")
        print(f"API地址: {self.api_url}")
        print(f"模型: {self.model}")
    
    def _set_defaults(self):
        """
        根据服务类型设置默认配置
        """
        if self.service_type in self.SERVICE_CONFIGS:
            config = self.SERVICE_CONFIGS[self.service_type]
            
            if not self.api_url:
                self.api_url = config["api_url"]
            
            if not self.model:
                self.model = config["model"]
    
    def chat(self, messages: List[Dict],
             system_prompt: str = None,
             temperature: float = 0.7,
             max_tokens: int = 1000) -> str:
        """
        发送聊天请求
        
        Args:
            messages: 消息列表 [{role: user/assistant, content: ...}]
            system_prompt: 系统提示（可选）
            temperature: 温度参数
            max_tokens: 最大输出token
        
        Returns:
            模型回复文本
        """
        if not self.api_key:
            return "LLM API未配置，无法生成回复"
        
        try:
            # 根据服务类型选择调用方式
            if self.service_type == "claude":
                return self._chat_claude(messages, system_prompt, temperature, max_tokens)
            else:
                # OpenAI兼容格式（siliconflow, kimi, bailian, gpt）
                return self._chat_openai_compatible(messages, system_prompt, temperature, max_tokens)
        except Exception as e:
            print(f"LLM调用失败: {e}")
            return f"LLM调用失败: {e}"
    
    def _chat_openai_compatible(self, messages: List[Dict],
                                 system_prompt: str,
                                 temperature: float,
                                 max_tokens: int) -> str:
        """
        OpenAI兼容格式API调用
        
        支持服务：SiliconFlow, Kimi, 百炼, GPT
        
        Args:
            messages: 消息列表
            system_prompt: 系统提示
            temperature: 温度
            max_tokens: 最大token
        
        Returns:
            回复文本
        """
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        # 构建消息列表
        full_messages = []
        
        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        
        full_messages.extend(messages)
        
        payload = {
            "model": self.model,
            "messages": full_messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        
        print(f"调用API: {self.api_url}")
        print(f"模型: {self.model}")
        
        response = requests.post(self.api_url, headers=headers, json=payload, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            return result['choices'][0]['message']['content']
        else:
            error_detail = response.text
            raise Exception(f"API错误: {response.status_code}, 详情: {error_detail}")
    
    def _chat_claude(self, messages: List[Dict],
                     system_prompt: str,
                     temperature: float,
                     max_tokens: int) -> str:
        """
        Claude API调用
        
        Args:
            messages: 消息列表
            system_prompt: 系统提示
            temperature: 温度
            max_tokens: 最大token
        
        Returns:
            回复文本
        """
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01"
        }
        
        payload = {
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": messages
        }
        
        if system_prompt:
            payload["system"] = system_prompt
        
        response = requests.post(self.api_url, headers=headers, json=payload, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            return result['content'][0]['text']
        else:
            raise Exception(f"API错误: {response.status_code}")
    
    def structured_output(self, messages: List[Dict],
                          output_format: Dict,
                          system_prompt: str = None) -> Dict:
        """
        结构化输出：让LLM返回JSON格式数据
        
        Args:
            messages: 消息列表
            output_format: 输出格式定义
            system_prompt: 系统提示
        
        Returns:
            解析后的JSON数据
        """
        # 构建格式提示
        format_prompt = f"""
        你必须按照以下JSON格式输出结果：
        {json.dumps(output_format, indent=2)}
        
        只返回JSON，不要包含其他文字或markdown标记。
        """
        
        full_system = (system_prompt or "") + "\n\n" + format_prompt
        
        response_text = self.chat(messages, full_system, temperature=0.3)
        
        # 解析JSON
        try:
            # 提取JSON部分
            if "```json" in response_text:
                json_str = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                json_str = response_text.split("```")[1].split("```")[0].strip()
            else:
                json_str = response_text.strip()
            
            return json.loads(json_str)
        except:
            return {"error": "JSON解析失败", "raw_response": response_text}
    
    def simple_question(self, question: str, context: str = None) -> str:
        """
        简单问答
        
        Args:
            question: 用户问题
            context: 上下文信息（可选）
        
        Returns:
            回答文本
        """
        messages = [{"role": "user", "content": question}]
        
        if context:
            system_prompt = f"参考以下上下文回答问题：\n{context}"
        else:
            system_prompt = None
        
        return self.chat(messages, system_prompt)
    
    def is_available(self) -> bool:
        """
        检查LLM是否可用
        
        Returns:
            是否可用
        """
        return bool(self.api_key)
    
    def get_available_models(self) -> List[str]:
        """
        获取当前服务支持的模型列表
        
        Returns:
            模型列表
        """
        if self.service_type in self.SERVICE_CONFIGS:
            return self.SERVICE_CONFIGS[self.service_type]["models"]
        return []


# 本地缓存问答（无LLM时的备选方案）
class LocalQAEngine:
    """
    本地问答引擎
    
    当LLM API不可用时，使用规则匹配回答简单问题
    """
    
    # 预定义问答模板
    QA_TEMPLATES = {
        "建设期": "建设期是指项目从开工到完工的时间周期。",
        "总投资": "总投资是指项目全部投资金额，包括建设投资、流动资金等。",
        "贷款利率": "贷款利率是银行贷款的年化利率。",
        "折旧": "折旧是固定资产在使用过程中逐渐转移的价值。",
        "现金流": "现金流是项目运营过程中现金的流入和流出。",
    }
    
    def answer(self, question: str, graph_data: Dict = None) -> str:
        """
        本地回答
        
        Args:
            question: 用户问题
            graph_data: 图谱数据（可选）
        
        Returns:
            回答文本
        """
        # 关键词匹配
        for keyword, answer in self.QA_TEMPLATES.items():
            if keyword in question:
                return answer
        
        # 如果有图谱数据，尝试查找相关信息
        if graph_data:
            entities = graph_data.get('entities', [])
            
            for entity in entities:
                name = entity.get('name', '')
                
                if any(word in question for word in name.split('/')):
                    value = entity.get('total_value', 'N/A')
                    unit = entity.get('unit', '')
                    
                    return f"{name}的值是 {value} {unit}"
        
        return "抱歉，无法回答这个问题。请配置LLM API以获得更好的问答体验。"


# 测试代码
if __name__ == "__main__":
    print("=" * 60)
    print("LLM客户端测试")
    print("=" * 60)
    
    # 测试LLM客户端
    llm = LLMClient()
    
    print(f"\n服务类型: {llm.service_type}")
    print(f"API地址: {llm.api_url}")
    print(f"模型: {llm.model}")
    print(f"API已配置: {llm.is_available()}")
    
    if llm.is_available():
        # 简单问答测试
        print("\n测试简单问答...")
        try:
            answer = llm.simple_question("什么是财务模型？")
            print(f"回答: {answer[:200]}...")
        except Exception as e:
            print(f"错误: {e}")
    else:
        print("\nLLM API未配置，使用本地问答引擎...")
        
        local_qa = LocalQAEngine()
        
        test_questions = [
            "建设期是什么意思？",
            "总投资是多少？"
        ]
        
        for q in test_questions:
            answer = local_qa.answer(q)
            print(f"\n问题: {q}")
            print(f"回答: {answer}")
"""
配置文件：从 .env 文件加载配置参数

配置优先级：
1. .env 文件中的配置（最高优先级）
2. 代码中的默认值（后备）

使用方法：
1. 复制 .env.example 为 .env
2. 在 .env 中填写你的实际配置值
3. 请勿将 .env 文件提交到Git仓库
"""

import os
from pathlib import Path


def load_env_file():
    """
    加载 .env 文件
    
    Returns:
        dict: 配置字典
    """
    # 查找 .env 文件路径
    possible_paths = [
        Path(__file__).parent.parent.parent / ".env",  # 根目录
        Path(__file__).parent.parent / ".env",           # config上级
        Path(__file__).parent / ".env",                 # 当前目录
        Path(".env"),                                    # 工作目录
    ]
    
    env_path = None
    for path in possible_paths:
        if path.exists():
            env_path = path
            break
    
    if not env_path:
        return {}
    
    # 读取 .env 文件
    env_config = {}
    with open(env_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            # 解析配置项
            if '=' in line:
                key, value = line.split('=', 1)
                key = key.strip()
                value = value.strip()
                
                # 处理布尔值
                if value.lower() == 'true':
                    value = True
                elif value.lower() == 'false':
                    value = False
                
                env_config[key] = value
    
    return env_config


class Settings:
    """
    系统配置类
    
    从 .env 文件加载配置，优先使用 .env 中的配置
    """
    
    def __init__(self):
        # 加载 .env 配置
        self._env_config = load_env_file()
        
        # Neo4j配置
        self.NEO4J_URI = self._get_config('NEO4J_URI', "bolt://localhost:7687")
        self.NEO4J_USER = self._get_config('NEO4J_USER', "neo4j")
        self.NEO4J_PASSWORD = self._get_config('NEO4J_PASSWORD', "password")
        
        # SQLite配置
        self.SQLITE_DB_PATH = self._get_config('SQLITE_DB_PATH', "data/financial_tasks.db")
        
        # 文件路径配置
        self.JSON_EXPORT_PATH = self._get_config('JSON_EXPORT_PATH', "data/json/")
        self.LOG_PATH = self._get_config('LOG_PATH', "data/logs/")
        self.EXCEL_PATH = self._get_config('EXCEL_PATH', "data/excel/")
        
        # LLM配置 - 默认使用SiliconFlow
        self.LLM_API_TYPE = self._get_config('LLM_API_TYPE', "siliconflow")
        self.LLM_API_URL = self._get_config('LLM_API_URL', "https://api.siliconflow.cn/v1/chat/completions")
        self.LLM_MODEL = self._get_config('LLM_MODEL', "Qwen/Qwen2.5-72B-Instruct")
        self.LLM_API_KEY = self._get_config('LLM_API_KEY', "")
        
        # Excel解析配置
        self.EXCEL_MAX_ROWS = self._get_config('EXCEL_MAX_ROWS', 10000)
        self.EXCEL_MAX_COLS = self._get_config('EXCEL_MAX_COLS', 100)
        self.EXCEL_PARSE_FORMULA = self._get_config('EXCEL_PARSE_FORMULA', True)
        
        # 图谱可视化配置
        self.GRAPH_NODE_LIMIT = self._get_config('GRAPH_NODE_LIMIT', 200)
        self.GRAPH_PHYSICS_ENABLED = self._get_config('GRAPH_PHYSICS_ENABLED', True)
        
        # 变化传播配置
        self.CHANGE_MAX_DEPTH = self._get_config('CHANGE_MAX_DEPTH', 10)
        self.CHANGE_RETRY_LIMIT = self._get_config('CHANGE_RETRY_LIMIT', 3)
    
    def _get_config(self, key: str, default_value):
        """
        获取配置值
        
        优先级： .env 文件 > 默认值
        
        Args:
            key: 配置键名
            default_value: 默认值
        
        Returns:
            配置值
        """
        # 优先使用 .env 中的配置
        if key in self._env_config:
            return self._env_config[key]
        return default_value
    
    def show_config(self):
        """
        显示当前配置（隐藏敏感信息）
        """
        print("=" * 60)
        print("系统配置")
        print("=" * 60)
        print(f"Neo4j URI: {self.NEO4J_URI}")
        print(f"Neo4j User: {self.NEO4J_USER}")
        if self.NEO4J_PASSWORD:
            print(f"Neo4j Password: {'*' * len(self.NEO4J_PASSWORD)}")
        else:
            print("Neo4j Password: Not Set")
        print(f"LLM API Type: {self.LLM_API_TYPE}")
        print(f"LLM API URL: {self.LLM_API_URL}")
        print(f"LLM Model: {self.LLM_MODEL}")
        if self.LLM_API_KEY:
            print(f"LLM API Key: {'*' * 8}")
        else:
            print("LLM API Key: Not Set")
        print(f"JSON Export Path: {self.JSON_EXPORT_PATH}")
        print(f"Log Path: {self.LOG_PATH}")
        print("=" * 60)
    
    def validate_config(self):
        """
        验证必要配置是否已设置
        
        Returns:
            bool: 配置是否有效
            list: 缺失的配置项
        """
        missing = []
        
        # 检查必要配置
        if not self.NEO4J_PASSWORD or self.NEO4J_PASSWORD == "password":
            missing.append("NEO4J_PASSWORD")
        
        if not self.LLM_API_KEY:
            missing.append("LLM_API_KEY")
        
        return len(missing) == 0, missing


# 创建全局配置实例
settings = Settings()


# 测试代码
if __name__ == "__main__":
    settings.show_config()
    
    is_valid, missing = settings.validate_config()
    
    if not is_valid:
        print(f"\n配置验证失败，缺失配置项: {missing}")
        print("\n请在 .env 文件中设置以下配置:")
        for item in missing:
            print(f"  {item}=your-value-here")
    else:
        print("\n配置验证通过！")
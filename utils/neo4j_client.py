"""
Neo4j客户端：连接和管理Neo4j数据库

功能：
1. 连接Neo4j数据库
2. 执行查询和写入操作
3. 批量导入节点和关系
4. 管理连接池
"""

from neo4j import GraphDatabase
from typing import List, Dict, Optional
import time

from config.settings import settings


class Neo4jClient:
    """
    Neo4j数据库客户端
    
    提供连接管理和查询执行功能
    """
    
    def __init__(self, uri: str = None, user: str = None, password: str = None):
        """
        初始化Neo4j客户端
        
        Args:
            uri: Neo4j连接URI（默认使用settings配置）
            user: 用户名
            password: 密码
        """
        self.uri = uri or settings.NEO4J_URI
        self.user = user or settings.NEO4J_USER
        self.password = password or settings.NEO4J_PASSWORD
        self.driver = None
        self.connected = False
    
    def connect(self) -> bool:
        """
        连接Neo4j数据库
        
        Returns:
            连接是否成功
        """
        try:
            self.driver = GraphDatabase.driver(
                self.uri,
                auth=(self.user, self.password)
            )
            
            # 验证连接
            with self.driver.session() as session:
                session.run("RETURN 1")
            
            self.connected = True
            print(f"Neo4j连接成功: {self.uri}")
            return True
            
        except Exception as e:
            print(f"Neo4j连接失败: {e}")
            self.connected = False
            return False
    
    def close(self):
        """
        关闭连接
        """
        if self.driver:
            self.driver.close()
            self.connected = False
            print("Neo4j连接已关闭")
    
    def execute_query(self, query: str, parameters: Dict = None) -> List[Dict]:
        """
        执行查询并返回结果
        
        Args:
            query: Cypher查询语句
            parameters: 查询参数
        
        Returns:
            查询结果列表
        """
        if not self.connected:
            raise Exception("Neo4j未连接")
        
        with self.driver.session() as session:
            result = session.run(query, parameters or {})
            return [record.data() for record in result]
    
    def execute_write(self, query: str, parameters: Dict = None):
        """
        执行写入操作
        
        Args:
            query: Cypher写入语句
            parameters: 写入参数
        """
        if not self.connected:
            raise Exception("Neo4j未连接")
        
        with self.driver.session() as session:
            session.run(query, parameters or {})
    
    def execute_batch(self, query: str, batch_data: List[Dict], 
                      batch_size: int = 1000):
        """
        批量执行写入操作
        
        Args:
            query: Cypher写入语句（使用UNWIND）
            batch_data: 数据列表
            batch_size: 每批次大小
        """
        if not self.connected:
            raise Exception("Neo4j未连接")
        
        total = len(batch_data)
        processed = 0
        
        for i in range(0, total, batch_size):
            batch = batch_data[i:i + batch_size]
            
            with self.driver.session() as session:
                session.run(query, {"batch": batch})
            
            processed += len(batch)
            
            # 显示进度
            if total > batch_size:
                progress = processed / total * 100
                print(f"  进度: {processed}/{total} ({progress:.1f}%)")
    
    def clear_graph(self):
        """
        清空图谱（谨慎使用）
        
        删除所有节点和关系
        """
        print("清空图谱...")
        
        query = """
        MATCH (n)
        DETACH DELETE n
        """
        
        self.execute_write(query)
        print("图谱已清空")
    
    def create_indexes(self):
        """
        创建索引以提高查询性能
        
        为常用属性创建索引
        """
        print("创建索引...")
        
        indexes = [
            "CREATE INDEX cell_id_index IF NOT EXISTS FOR (c:Cell) ON (c.id)",
            "CREATE INDEX cell_sheet_index IF NOT EXISTS FOR (c:Cell) ON (c.sheet)",
            "CREATE INDEX entity_id_index IF NOT EXISTS FOR (e:Entity) ON (e.id)",
            "CREATE INDEX entity_name_index IF NOT EXISTS FOR (e:Entity) ON (e.name)",
            "CREATE INDEX entity_sheet_index IF NOT EXISTS FOR (e:Entity) ON (e.sheet)",
            "CREATE INDEX business_id_index IF NOT EXISTS FOR (b:Business) ON (b.id)",
            "CREATE INDEX business_sheet_index IF NOT EXISTS FOR (b:Business) ON (b.sheet)"
        ]
        
        for index_query in indexes:
            try:
                self.execute_write(index_query)
            except Exception as e:
                print(f"  索引创建警告: {e}")
        
        print("索引创建完成")
    
    def get_node_count(self, label: str = None) -> int:
        """
        获取节点数量
        
        Args:
            label: 节点标签（可选）
        
        Returns:
            节点数量
        """
        if label:
            query = f"MATCH (n:{label}) RETURN count(n) AS count"
        else:
            query = "MATCH (n) RETURN count(n) AS count"
        
        result = self.execute_query(query)
        return result[0]['count'] if result else 0
    
    def get_edge_count(self, edge_type: str = None) -> int:
        """
        获取关系数量
        
        Args:
            edge_type: 关系类型（可选）
        
        Returns:
            关系数量
        """
        if edge_type:
            query = f"MATCH ()-[r:{edge_type}]->() RETURN count(r) AS count"
        else:
            query = "MATCH ()-[r]->() RETURN count(r) AS count"
        
        result = self.execute_query(query)
        return result[0]['count'] if result else 0
    
    def check_connection(self) -> bool:
        """
        检查连接状态
        
        Returns:
            连接是否正常
        """
        try:
            self.execute_query("RETURN 1")
            return True
        except:
            return False
    
    def get_database_info(self) -> Dict:
        """
        获取数据库信息
        
        Returns:
            数据库统计信息
        """
        info = {
            "connected": self.connected,
            "uri": self.uri
        }
        
        if self.connected:
            info["cell_count"] = self.get_node_count("Cell")
            info["entity_count"] = self.get_node_count("Entity")
            info["business_count"] = self.get_node_count("Business")
            info["total_nodes"] = self.get_node_count()
            info["total_edges"] = self.get_edge_count()
        
        return info
    
    def is_connected(self) -> bool:
        """
        检查是否已连接
        
        Returns:
            是否已连接
        """
        return self.connected
    
    def get_graph_stats(self) -> Dict:
        """
        获取图谱统计
        
        Returns:
            图谱节点和边的数量统计
        """
        if not self.connected:
            return {}
        
        return {
            "cells": self.get_node_count("Cell"),
            "entities": self.get_node_count("Entity"),
            "businesses": self.get_node_count("Business"),
            "edges": self.get_edge_count()
        }


# 测试代码
if __name__ == "__main__":
    client = Neo4jClient()
    
    print("=" * 60)
    print("Neo4j客户端测试")
    print("=" * 60)
    
    # 尝试连接
    print("\n尝试连接Neo4j...")
    
    if client.connect():
        print("\n数据库信息:")
        info = client.get_database_info()
        
        for key, value in info.items():
            print(f"  {key}: {value}")
        
        # 创建索引
        client.create_indexes()
        
        # 关闭连接
        client.close()
    else:
        print("\nNeo4j连接失败，请检查:")
        print("  1. Neo4j服务是否启动")
        print("  2. URI配置是否正确")
        print("  3. 用户名密码是否正确")
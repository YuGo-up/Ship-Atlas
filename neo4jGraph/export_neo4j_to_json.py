#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Neo4j数据导出脚本
功能：连接Neo4j数据库，将所有节点和关系导出为JSON格式
"""

import json
import os
from datetime import datetime
from py2neo import Graph
import types


def clean_value(value):
    """
    清理单个值，移除不可JSON序列化的对象
    
    Args:
        value: 要清理的值
    
    Returns:
        清理后的值
    """
    # 跳过函数、类、方法等不可序列化的对象
    if isinstance(value, (types.FunctionType, types.BuiltinFunctionType, types.MethodType, type)):
        return None
    # 处理字典
    elif isinstance(value, dict):
        cleaned = {}
        for k, v in value.items():
            cleaned_val = clean_value(v)
            if cleaned_val is not None:
                cleaned[k] = cleaned_val
        return cleaned
    # 处理列表
    elif isinstance(value, (list, tuple, set)):
        cleaned_list = []
        for item in value:
            cleaned_item = clean_value(item)
            if cleaned_item is not None:
                cleaned_list.append(cleaned_item)
        return cleaned_list
    # 处理基本类型
    else:
        try:
            # 尝试序列化以检查是否可序列化
            json.dumps(value)
            return value
        except (TypeError, ValueError):
            # 如果无法序列化，转换为字符串
            return str(value)


def clean_properties(props):
    """
    清理属性字典，移除不可JSON序列化的对象（如函数、类等）
    
    Args:
        props: 属性字典
    
    Returns:
        清理后的属性字典
    """
    cleaned = {}
    for key, value in props.items():
        cleaned_val = clean_value(value)
        if cleaned_val is not None:
            cleaned[key] = cleaned_val
    return cleaned


def connect_neo4j(uri="bolt://127.0.0.1:7687", username="neo4j", password="neo4jdeepke"):
    """
    连接Neo4j数据库
    
    Args:
        uri: Neo4j连接URI
        username: 用户名
        password: 密码
    
    Returns:
        Graph对象
    """
    try:
        graph = Graph(uri, auth=(username, password))
        # 测试连接
        graph.run("RETURN 1")
        print(f"成功连接到Neo4j数据库: {uri}")
        return graph
    except Exception as e:
        print(f"连接Neo4j数据库失败: {e}")
        raise


def export_all_nodes(graph, node_label=None):
    """
    导出所有节点
    
    Args:
        graph: Neo4j Graph对象
        node_label: 节点标签，如果为None则导出所有节点
    
    Returns:
        节点列表
    """
    if node_label:
        query = f"MATCH (n:{node_label}) RETURN n"
    else:
        query = "MATCH (n) RETURN n"
    
    result = graph.run(query)
    nodes = []
    
    for record in result:
        node = record['n']
        # 清理labels，确保都是字符串
        labels = [str(label) for label in node.labels]
        node_data = {
            'id': node.identity,
            'labels': labels,
            'properties': clean_properties(dict(node))
        }
        nodes.append(node_data)
    
    print(f"导出节点数量: {len(nodes)}")
    return nodes


def export_all_relationships(graph, rel_type=None):
    """
    导出所有关系
    
    Args:
        graph: Neo4j Graph对象
        rel_type: 关系类型，如果为None则导出所有关系
    
    Returns:
        关系列表
    """
    if rel_type:
        query = f"MATCH (a)-[r:{rel_type}]->(b) RETURN a, r, b"
    else:
        query = "MATCH (a)-[r]->(b) RETURN a, r, b"
    
    result = graph.run(query)
    relationships = []
    
    for record in result:
        start_node = record['a']
        rel = record['r']
        end_node = record['b']
        
        # 清理labels，确保都是字符串
        start_labels = [str(label) for label in start_node.labels]
        end_labels = [str(label) for label in end_node.labels]
        
        rel_data = {
            'id': rel.identity,
            'type': str(rel.type),
            'start_node': {
                'id': start_node.identity,
                'labels': start_labels,
                'properties': clean_properties(dict(start_node))
            },
            'end_node': {
                'id': end_node.identity,
                'labels': end_labels,
                'properties': clean_properties(dict(end_node))
            },
            'properties': clean_properties(dict(rel))
        }
        relationships.append(rel_data)
    
    print(f"导出关系数量: {len(relationships)}")
    return relationships


def export_to_json(graph, output_file=None, node_label=None, rel_type=None):
    """
    导出Neo4j数据到JSON文件
    
    Args:
        graph: Neo4j Graph对象
        output_file: 输出文件路径，如果为None则使用默认路径
        node_label: 节点标签过滤
        rel_type: 关系类型过滤
    """
    # 如果没有指定输出文件，使用默认路径
    if output_file is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            f"neo4j_export_{timestamp}.json"
        )
    
    # 确保输出目录存在
    output_dir = os.path.dirname(os.path.abspath(output_file))
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    print("开始导出数据...")
    
    # 导出节点
    nodes = export_all_nodes(graph, node_label)
    
    # 导出关系
    relationships = export_all_relationships(graph, rel_type)
    
    # 构建导出数据结构
    export_data = {
        'export_time': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        'node_count': len(nodes),
        'relationship_count': len(relationships),
        'nodes': nodes,
        'relationships': relationships
    }
    
    # 写入JSON文件
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(export_data, f, ensure_ascii=False, indent=2)
    
    print(f"数据已成功导出到: {output_file}")
    print(f"节点数量: {len(nodes)}")
    print(f"关系数量: {len(relationships)}")
    
    return output_file


def export_simple_format(graph, output_file=None):
    """
    导出为简化格式（仅三元组格式）
    
    Args:
        graph: Neo4j Graph对象
        output_file: 输出文件路径
    """
    if output_file is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            f"neo4j_triples_{timestamp}.json"
        )
    
    # 确保输出目录存在
    output_dir = os.path.dirname(os.path.abspath(output_file))
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    print("开始导出简化格式数据...")
    
    # 查询所有关系（包含节点信息）
    query = "MATCH (a)-[r]->(b) RETURN a, r, b"
    result = graph.run(query)
    
    triples = []
    for record in result:
        start_node = record['a']
        rel = record['r']
        end_node = record['b']
        
        # 获取节点名称（通常存储在name属性中）
        start_name = start_node.get('name', f"Node_{start_node.identity}")
        end_name = end_node.get('name', f"Node_{end_node.identity}")
        rel_type = rel.type
        
        triple = {
            'head': start_name,
            'relation': rel_type,
            'tail': end_name,
            'head_properties': clean_properties(dict(start_node)),
            'tail_properties': clean_properties(dict(end_node)),
            'relation_properties': clean_properties(dict(rel))
        }
        triples.append(triple)
    
    export_data = {
        'export_time': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        'triple_count': len(triples),
        'triples': triples
    }
    
    # 写入JSON文件
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(export_data, f, ensure_ascii=False, indent=2)
    
    print(f"简化格式数据已成功导出到: {output_file}")
    print(f"三元组数量: {len(triples)}")
    
    return output_file


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Neo4j数据导出工具')
    parser.add_argument('--uri', type=str, default='bolt://127.0.0.1:7687',
                        help='Neo4j连接URI (默认: bolt://127.0.0.1:7687)')
    parser.add_argument('--username', type=str, default='neo4j',
                        help='Neo4j用户名 (默认: neo4j)')
    parser.add_argument('--password', type=str, default='neo4jdeepke',
                        help='Neo4j密码 (默认: neo4jdeepke)')
    parser.add_argument('--output', type=str, default=None,
                        help='输出文件路径 (默认: neo4j_export_时间戳.json)')
    parser.add_argument('--node-label', type=str, default=None,
                        help='节点标签过滤 (例如: Entity)')
    parser.add_argument('--rel-type', type=str, default=None,
                        help='关系类型过滤 (例如: REL)')
    parser.add_argument('--format', type=str, choices=['full', 'simple'], default='full',
                        help='导出格式: full(完整格式) 或 simple(简化三元组格式)')
    
    args = parser.parse_args()
    
    try:
        # 连接数据库
        graph = connect_neo4j(args.uri, args.username, args.password)
        
        # 根据格式选择导出方式
        if args.format == 'simple':
            export_simple_format(graph, args.output)
        else:
            export_to_json(graph, args.output, args.node_label, args.rel_type)
        
        print("导出完成！")
        
    except Exception as e:
        print(f"导出过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()


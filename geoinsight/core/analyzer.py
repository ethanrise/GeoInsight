from typing import List, Dict
from ..db.database import CitationManager, RunManager
from collections import defaultdict

class Analyzer:
    """分析引用数据"""
    
    def __init__(self, run_id: str):
        self.run_id = run_id
    
    def get_domain_stats(self) -> List[Dict]:
        """
        获取域名统计
        
        Returns:
            [{domain, citation_count, models_used, model_list}]
        """
        return CitationManager.get_domain_stats(self.run_id)
    
    def get_model_stats(self) -> List[Dict]:
        """
        获取模型统计
        
        Returns:
            [{model_name, total_citations, unique_domains, total_results}]
        """
        return CitationManager.get_model_citation_stats(self.run_id)
    
    def get_citation_probability(self) -> List[Dict]:
        """
        计算每个模型对每个域名的引用概率
        
        算法：某模型 N 次查询返回 M 个引用源，每个域名出现次数 / M = 概率
        
        Returns:
            [{model_name, domain, citation_count, total_citations, probability}]
        """
        from ..db.database import get_connection
        
        conn = get_connection()
        
        # 每个模型 × 域名的引用次数
        query_citation = """
        SELECT 
            r.model_name,
            c.domain,
            COUNT(*) as citation_count
        FROM citations c
        JOIN results r ON c.result_id = r.result_id
        JOIN variants v ON r.variant_id = v.variant_id
        WHERE v.run_id = ?
        GROUP BY r.model_name, c.domain
        """
        
        # 每个模型的总引用源数量（不是查询次数！）
        query_total_citations = """
        SELECT 
            r.model_name,
            COUNT(c.citation_id) as total_citations
        FROM results r
        LEFT JOIN citations c ON r.result_id = c.result_id
        JOIN variants v ON r.variant_id = v.variant_id
        WHERE v.run_id = ?
        GROUP BY r.model_name
        """
        
        citation_rows = conn.execute(query_citation, (self.run_id,)).fetchall()
        total_rows = conn.execute(query_total_citations, (self.run_id,)).fetchall()
        conn.close()
        
        # 构建总引用源数字典
        total_citations_dict = {row['model_name']: row['total_citations'] for row in total_rows}
        
        # 计算概率
        results = []
        for row in citation_rows:
            model_name = row['model_name']
            total_citations = total_citations_dict.get(model_name, 1)
            
            # 避免除以 0
            if total_citations == 0:
                probability = 0.0
            else:
                probability = row['citation_count'] / total_citations
            
            results.append({
                'model_name': model_name,
                'domain': row['domain'],
                'citation_count': row['citation_count'],
                'total_citations': total_citations,
                'probability': round(probability, 4)
            })
        
        # 按概率排序
        results.sort(key=lambda x: x['probability'], reverse=True)
        
        return results
    
    def print_report(self):
        """打印分析报告"""
        print(f"\n{'='*60}")
        print(f"引用分析报告 - Run ID: {self.run_id}")
        print(f"{'='*60}\n")
        
        # 模型统计
        print("📊 模型引用统计:")
        print("-" * 40)
        for stat in self.get_model_stats():
            print(f"  {stat['model_name']}:")
            print(f"    总引用数：{stat['total_citations']}")
            print(f"    独立域名：{stat['unique_domains']}")
            print(f"    查询次数：{stat['total_results']}")
        print()
        
        # 域名统计（跨模型汇总）
        print("🌐 热门引用域名 (跨模型):")
        print("-" * 40)
        for stat in self.get_domain_stats()[:10]:
            print(f"  {stat['domain']}: {stat['citation_count']} 次")
            print(f"    使用模型：{stat['model_list']}")
        print()
        
        # 引用概率 - 按模型分开显示
        print("🎯 引用概率分布 (按模型):")
        print("-" * 40)
        
        all_probs = self.get_citation_probability()
        # 按模型分组
        by_model = defaultdict(list)
        for stat in all_probs:
            by_model[stat['model_name']].append(stat)
        
        for model_name in sorted(by_model.keys()):
            print(f"\n  【{model_name}】 (共 {by_model[model_name][0]['total_citations'] if by_model[model_name] else 0} 个引用)")
            print(f"  {'-'*50}")
            # 按概率排序，取 TOP15
            model_probs = sorted(by_model[model_name], key=lambda x: x['probability'], reverse=True)[:15]
            for stat in model_probs:
                bar = '█' * int(stat['probability'] * 20)  # 可视化条
                print(f"    {stat['probability']:6.2%}  {stat['domain']:<40} {bar} ({stat['citation_count']})")
        print()

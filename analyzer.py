"""
営業データ分析モジュール

スプレッドシートから取得した営業データを分析し、
達成率、GAP、トレンド、懸念点などを抽出します。
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional
from datetime import datetime
import logging
import re

# ロギング設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SalesAnalyzer:
    """営業データ分析クラス
    
    営業データを分析し、達成率、GAP、トレンド、懸念点などを抽出します。
    """
    
    def __init__(self, sales_data: Dict[str, pd.DataFrame]):
        """SalesAnalyzerの初期化
        
        Args:
            sales_data: シート名をキー、DataFrameを値とする辞書
        """
        self.sales_data = sales_data
        self.analysis_results = {}
    
    def _parse_currency(self, value: Any) -> float:
        """通貨文字列を数値に変換
        
        Args:
            value: 通貨文字列（例: "¥10,000,000"）
        
        Returns:
            数値（変換できない場合は0.0）
        """
        if pd.isna(value) or value == '':
            return 0.0
        
        if isinstance(value, (int, float)):
            return float(value)
        
        # 文字列の場合
        value_str = str(value)
        # ¥や,を除去
        value_str = re.sub(r'[¥,\s]', '', value_str)
        
        try:
            return float(value_str)
        except (ValueError, TypeError):
            logger.warning(f"通貨の変換に失敗: {value}")
            return 0.0
    
    def _parse_percentage(self, value: Any) -> float:
        """パーセンテージ文字列を数値に変換
        
        Args:
            value: パーセンテージ文字列（例: "85.8%"）
        
        Returns:
            数値（変換できない場合は0.0）
        """
        if pd.isna(value) or value == '':
            return 0.0
        
        if isinstance(value, (int, float)):
            return float(value)
        
        value_str = str(value)
        # %を除去
        value_str = re.sub(r'[%\s]', '', value_str)
        
        try:
            return float(value_str)
        except (ValueError, TypeError):
            logger.warning(f"パーセンテージの変換に失敗: {value}")
            return 0.0
    
    def analyze_sales_progress(self) -> Dict[str, Any]:
        """営業進捗データを分析
        
        目標受注額、受注実績、達成率、GAPなどを分析します。
        
        Returns:
            分析結果の辞書
        """
        logger.info("営業進捗データの分析を開始します")
        
        if "00_営業進捗" not in self.sales_data:
            logger.warning("営業進捗シートが見つかりません")
            return {}
        
        df = self.sales_data["00_営業進捗"]
        
        # データ構造を理解する
        # 行2が月のヘッダー、行3が目標受注額、行4が受注実績、行5が達成率、行6がGAP
        
        results = {
            "current_month": None,
            "target_amount": {},
            "actual_amount": {},
            "achievement_rate": {},
            "gap": {},
            "trends": {},
            "concerns": [],
            "highlights": []
        }
        
        try:
            # 月のヘッダーを取得（行2、列B以降）
            if len(df) < 2:
                logger.warning("データが不足しています")
                return results
            
            # ヘッダー行を探す
            header_row_idx = None
            for idx, row in df.iterrows():
                if "25年1月" in str(row.values) or "26年1月" in str(row.values):
                    header_row_idx = idx
                    break
            
            if header_row_idx is None:
                logger.warning("月のヘッダーが見つかりません")
                return results
            
            # 月の列を特定
            months = []
            month_cols = {}
            for col_idx, col_name in enumerate(df.columns):
                if "25年" in str(col_name) or "26年" in str(col_name):
                    months.append(col_name)
                    month_cols[col_name] = col_idx
            
            # 各行のデータを取得
            target_row = None
            actual_row = None
            achievement_row = None
            gap_row = None
            
            for idx, row in df.iterrows():
                row_label = str(row.iloc[0]) if len(row) > 0 else ""
                
                if "目標受注額" in row_label:
                    target_row = row
                elif "受注実績" in row_label and "A" not in row_label:
                    actual_row = row
                elif "達成率" in row_label and "A" not in row_label:
                    achievement_row = row
                elif "GAP" in row_label and row_label.count("GAP") == 1:
                    gap_row = row
            
            # 各月のデータを抽出
            for month in months:
                if month not in month_cols:
                    continue
                
                col_idx = month_cols[month]
                
                if target_row is not None and col_idx < len(target_row):
                    results["target_amount"][month] = self._parse_currency(target_row.iloc[col_idx])
                
                if actual_row is not None and col_idx < len(actual_row):
                    results["actual_amount"][month] = self._parse_currency(actual_row.iloc[col_idx])
                
                if achievement_row is not None and col_idx < len(achievement_row):
                    results["achievement_rate"][month] = self._parse_percentage(achievement_row.iloc[col_idx])
                
                if gap_row is not None and col_idx < len(gap_row):
                    results["gap"][month] = self._parse_currency(gap_row.iloc[col_idx])
            
            # 最新の月を特定
            if months:
                results["current_month"] = months[-1]
            
            # トレンド分析
            results["trends"] = self._analyze_trends(results)
            
            # 懸念点とハイライトを抽出
            results["concerns"], results["highlights"] = self._extract_concerns_and_highlights(results)
            
            logger.info("営業進捗データの分析が完了しました")
            
        except Exception as e:
            logger.error(f"営業進捗データの分析中にエラーが発生: {e}")
        
        return results
    
    def _analyze_trends(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """トレンド分析を実行
        
        Args:
            results: 分析結果の辞書
        
        Returns:
            トレンド分析結果
        """
        trends = {
            "achievement_trend": "stable",  # increasing, decreasing, stable
            "gap_trend": "stable",
            "recent_performance": []
        }
        
        # 達成率のトレンド
        achievement_rates = list(results["achievement_rate"].values())
        if len(achievement_rates) >= 3:
            recent = achievement_rates[-3:]
            if recent[2] > recent[0] + 5:
                trends["achievement_trend"] = "increasing"
            elif recent[2] < recent[0] - 5:
                trends["achievement_trend"] = "decreasing"
        
        # GAPのトレンド
        gaps = list(results["gap"].values())
        if len(gaps) >= 3:
            recent_gaps = gaps[-3:]
            if recent_gaps[2] > recent_gaps[0]:
                trends["gap_trend"] = "increasing"
            elif recent_gaps[2] < recent_gaps[0]:
                trends["gap_trend"] = "decreasing"
        
        # 直近のパフォーマンス
        months = list(results["achievement_rate"].keys())
        for month in months[-3:]:
            trends["recent_performance"].append({
                "month": month,
                "achievement_rate": results["achievement_rate"].get(month, 0),
                "gap": results["gap"].get(month, 0)
            })
        
        return trends
    
    def _extract_concerns_and_highlights(self, results: Dict[str, Any]) -> tuple[List[str], List[str]]:
        """懸念点とハイライトを抽出
        
        Args:
            results: 分析結果の辞書
        
        Returns:
            (懸念点のリスト, ハイライトのリスト)のタプル
        """
        concerns = []
        highlights = []
        
        # 達成率が低い月を検出
        for month, rate in results["achievement_rate"].items():
            if rate < 50 and rate > 0:
                concerns.append(f"{month}: 達成率が{rate:.1f}%と低い（目標未達）")
            elif rate == 0:
                concerns.append(f"{month}: 受注実績が0円（新規受注なし）")
        
        # 達成率が高い月を検出
        for month, rate in results["achievement_rate"].items():
            if rate >= 100:
                highlights.append(f"{month}: 達成率{rate:.1f}%で目標を達成")
            elif rate >= 85:
                highlights.append(f"{month}: 達成率{rate:.1f}%で目標に近い")
        
        # GAPが大きい月を検出
        for month, gap in results["gap"].items():
            if gap < -30000000:  # -3000万円以上
                concerns.append(f"{month}: GAPが{gap/1000000:.1f}百万円と大きい")
        
        # 連続して未達成の月を検出
        consecutive_failures = 0
        for month, rate in results["achievement_rate"].items():
            if rate < 100:
                consecutive_failures += 1
            else:
                consecutive_failures = 0
        
        if consecutive_failures >= 3:
            concerns.append(f"連続{consecutive_failures}ヶ月目標未達成")
        
        return concerns, highlights
    
    def analyze(self) -> Dict[str, Any]:
        """全データを分析
        
        Returns:
            全分析結果の辞書
        """
        logger.info("全データの分析を開始します")
        
        analysis = {
            "sales_progress": self.analyze_sales_progress(),
            "analysis_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        self.analysis_results = analysis
        logger.info("全データの分析が完了しました")
        
        return analysis


"""
レポート生成モジュール

LLM（OpenAIまたはGemini）を使用して営業状況レポートを生成します。
社長向けに懸念点、ツッコミポイント、改善提案などを含むレポートを作成します。
"""

import json
from typing import Dict, Any, Optional
import logging
from datetime import datetime

from config import settings

# ロギング設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ReportGenerator:
    """レポート生成クラス
    
    LLMを使用して営業状況レポートを生成します。
    OpenAI APIまたはGoogle Gemini APIに対応しています。
    """
    
    def __init__(self, provider: Optional[str] = None):
        """ReportGeneratorの初期化
        
        Args:
            provider: LLMプロバイダー（'openai' または 'gemini'）
        """
        self.provider = provider or settings.llm_provider
        self.model = settings.llm_model
        
        if self.provider == "openai":
            self._init_openai()
        elif self.provider == "gemini":
            self._init_gemini()
        else:
            raise ValueError(f"サポートされていないプロバイダー: {self.provider}")
    
    def _init_openai(self) -> None:
        """OpenAI APIの初期化"""
        try:
            import openai
            api_key = settings.openai_api_key
            if not api_key:
                raise ValueError("OPENAI_API_KEYが設定されていません")
            self.client = openai.OpenAI(api_key=api_key)
            logger.info("OpenAI APIを初期化しました")
        except ImportError:
            raise ImportError("openaiパッケージがインストールされていません")
        except Exception as e:
            logger.error(f"OpenAI APIの初期化に失敗: {e}")
            raise
    
    def _init_gemini(self) -> None:
        """Google Gemini APIの初期化"""
        try:
            import google.generativeai as genai
            api_key = settings.gemini_api_key
            if not api_key:
                raise ValueError("GEMINI_API_KEYが設定されていません")
            genai.configure(api_key=api_key)
            self.client = genai.GenerativeModel(self.model)
            logger.info("Google Gemini APIを初期化しました")
        except ImportError:
            raise ImportError("google-generativeaiパッケージがインストールされていません")
        except Exception as e:
            logger.error(f"Gemini APIの初期化に失敗: {e}")
            raise
    
    def _create_prompt(self, analysis: Dict[str, Any]) -> str:
        """LLM用のプロンプトを作成
        
        Args:
            analysis: 分析結果の辞書
        
        Returns:
            プロンプト文字列
        """
        sales_progress = analysis.get("sales_progress", {})
        
        # データを整形
        current_month = sales_progress.get("current_month", "不明")
        target_amount = sales_progress.get("target_amount", {})
        actual_amount = sales_progress.get("actual_amount", {})
        achievement_rate = sales_progress.get("achievement_rate", {})
        gap = sales_progress.get("gap", {})
        concerns = sales_progress.get("concerns", [])
        highlights = sales_progress.get("highlights", [])
        trends = sales_progress.get("trends", {})
        
        prompt = f"""あなたは営業管理の専門家です。以下の営業データを分析して、社長向けの日次レポートを作成してください。

## 営業データ

### 現在の月: {current_month}

### 目標受注額（各月）
{json.dumps(target_amount, ensure_ascii=False, indent=2)}

### 受注実績（各月）
{json.dumps(actual_amount, ensure_ascii=False, indent=2)}

### 達成率（各月）
{json.dumps(achievement_rate, ensure_ascii=False, indent=2)}

### GAP（目標-実績、各月）
{json.dumps(gap, ensure_ascii=False, indent=2)}

### トレンド分析
{json.dumps(trends, ensure_ascii=False, indent=2)}

### 検出された懸念点
{chr(10).join(f"- {c}" for c in concerns) if concerns else "なし"}

### 検出されたハイライト
{chr(10).join(f"- {h}" for h in highlights) if highlights else "なし"}

## レポート要件

以下の形式でレポートを作成してください：

1. **エグゼクティブサマリー**（3-5行）
   - 現在の営業状況の概要
   - 最重要なポイント

2. **数値のハイライト**
   - 直近3ヶ月の達成率とGAP
   - トレンドの説明

3. **懸念点とリスク**
   - 具体的な懸念点
   - リスクの深刻度評価
   - 影響範囲

4. **ツッコミポイント**（社長が確認すべき点）
   - データから見える問題点
   - 確認が必要な項目
   - アクションが必要な領域

5. **改善提案**
   - 具体的な改善策
   - 優先度の高いアクション
   - 短期・中期の対策

6. **次のステップ**
   - 今週・今月に実施すべきこと
   - フォローアップ項目

レポートは簡潔で、具体的な数値とアクションアイテムを含めてください。
社長が迅速に判断できる形式にしてください。
"""
        
        return prompt
    
    def generate_report(self, analysis: Dict[str, Any]) -> str:
        """レポートを生成
        
        Args:
            analysis: 分析結果の辞書
        
        Returns:
            生成されたレポート文字列
        """
        logger.info("レポートの生成を開始します")
        
        prompt = self._create_prompt(analysis)
        
        try:
            if self.provider == "openai":
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": "あなたは営業管理の専門家で、データ分析とビジネス洞察に優れています。"},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.7,
                    max_tokens=2000
                )
                report = response.choices[0].message.content
                
            elif self.provider == "gemini":
                response = self.client.generate_content(
                    prompt,
                    generation_config={
                        "temperature": 0.7,
                        "max_output_tokens": 2000,
                    }
                )
                report = response.text
            
            logger.info("レポートの生成が完了しました")
            return report
            
        except Exception as e:
            logger.error(f"レポートの生成中にエラーが発生: {e}")
            raise
    
    def save_report(self, report: str, analysis: Dict[str, Any], output_path: Optional[str] = None) -> str:
        """レポートをファイルに保存
        
        Args:
            report: レポート文字列
            analysis: 分析結果の辞書
            output_path: 出力先パス（Noneの場合は設定から取得）
        
        Returns:
            保存されたファイルのパス
        """
        import os
        
        output_dir = output_path or settings.report_output_path
        os.makedirs(output_dir, exist_ok=True)
        
        # ファイル名を生成（日付付き）
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"sales_report_{timestamp}.md"
        filepath = os.path.join(output_dir, filename)
        
        # レポートを整形
        full_report = f"""# 営業状況レポート

**生成日時**: {datetime.now().strftime("%Y年%m月%d日 %H:%M:%S")}
**分析日時**: {analysis.get('analysis_date', '不明')}

---

{report}

---

## 参考データ

### 分析結果サマリー
```json
{json.dumps(analysis, ensure_ascii=False, indent=2)}
```
"""
        
        # ファイルに保存
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(full_report)
        
        logger.info(f"レポートを保存しました: {filepath}")
        return filepath


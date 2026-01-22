"""
設定管理モジュール

環境変数から設定を読み込み、アプリケーション全体で使用する設定を管理します。
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# .envファイルを読み込む
load_dotenv()


class Settings(BaseSettings):
    """アプリケーション設定クラス
    
    Attributes:
        google_sheets_id: GoogleスプレッドシートのID
        openai_api_key: OpenAI APIキー（オプション）
        gemini_api_key: Google Gemini APIキー（オプション）
        llm_provider: 使用するLLMプロバイダー（'openai' または 'gemini'）
        llm_model: 使用するLLMモデル名
        report_output_path: レポート出力先パス
        google_credentials_path: Google認証情報のパス
    """
    
    google_sheets_id: str = os.getenv("GOOGLE_SHEETS_ID", "")
    openai_api_key: Optional[str] = os.getenv("OPENAI_API_KEY")
    gemini_api_key: Optional[str] = os.getenv("GEMINI_API_KEY")
    llm_provider: str = os.getenv("LLM_PROVIDER", "openai")  # 'openai' or 'gemini'
    llm_model: str = os.getenv("LLM_MODEL", "gpt-4-turbo-preview")
    report_output_path: str = os.getenv("REPORT_OUTPUT_PATH", "./reports")
    google_credentials_path: str = os.getenv("GOOGLE_CREDENTIALS_PATH", "./credentials.json")
    google_token_path: str = os.getenv("GOOGLE_TOKEN_PATH", "./token.json")
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# グローバル設定インスタンス
settings = Settings()


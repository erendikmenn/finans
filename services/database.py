"""
Veritabanı Bağlantı ve Session Yönetimi
=======================================
SQLAlchemy ile SQLite veritabanı yönetimi.

Özellikler:
    - WAL (Write-Ahead Logging) modu aktif
    - Context Manager ile güvenli session yönetimi
    - Thread-safe connection pooling
    - Otomatik tablo oluşturma
"""

import os
from contextlib import contextmanager
from typing import Generator, Optional
from pathlib import Path

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from models.models import Base

# Varsayılan veritabanı yolu
DEFAULT_DB_PATH = "data/finance.db"


class DatabaseManager:
    """
    Veritabanı Yöneticisi
    =====================
    SQLite veritabanı bağlantısını ve session'ları yönetir.
    
    Attributes:
        db_path (str): Veritabanı dosya yolu
        engine: SQLAlchemy engine objesi
        SessionLocal: Session factory
    
    Örnek Kullanım:
        ```python
        db = DatabaseManager()
        
        # Context manager ile
        with db.get_session() as session:
            assets = session.query(Asset).all()
        
        # Veya doğrudan session
        session = db.create_session()
        try:
            # işlemler...
            session.commit()
        finally:
            session.close()
        ```
    """
    
    def __init__(self, db_path: Optional[str] = None) -> None:
        """
        DatabaseManager'ı başlatır.
        
        Args:
            db_path: Veritabanı dosya yolu. None ise varsayılan kullanılır.
        """
        self.db_path = db_path or DEFAULT_DB_PATH
        self._ensure_data_directory()
        
        # SQLite connection string
        db_url = f"sqlite:///{self.db_path}"
        
        # Engine oluştur
        self.engine = create_engine(
            db_url,
            echo=False,  # SQL loglamasını kapat (debug için True yap)
            connect_args={
                "check_same_thread": False,  # Streamlit için gerekli
                "timeout": 30,  # Bağlantı timeout (saniye)
            },
            poolclass=StaticPool,  # Tek bağlantı havuzu (SQLite için önerilen)
        )
        
        # WAL modunu aktif et
        self._enable_wal_mode()
        
        # Session factory
        self.SessionLocal = sessionmaker(
            bind=self.engine,
            autocommit=False,
            autoflush=False,
            expire_on_commit=False,
        )
        
        # Tabloları oluştur
        self.create_tables()
    
    def _ensure_data_directory(self) -> None:
        """Data klasörünün var olduğundan emin olur."""
        data_dir = Path(self.db_path).parent
        data_dir.mkdir(parents=True, exist_ok=True)
    
    def _enable_wal_mode(self) -> None:
        """
        SQLite WAL (Write-Ahead Logging) modunu aktif eder.
        
        WAL modu avantajları:
            - Daha iyi eşzamanlılık (concurrent reads/writes)
            - Daha hızlı yazma işlemleri
            - Çökme durumunda daha güvenli recovery
        """
        @event.listens_for(self.engine, "connect")
        def set_sqlite_pragma(dbapi_connection, connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA synchronous=NORMAL")
            cursor.execute("PRAGMA cache_size=-64000")  # 64MB cache
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
    
    def create_tables(self) -> None:
        """Tüm tabloları oluşturur (yoksa)."""
        Base.metadata.create_all(bind=self.engine)
    
    def drop_tables(self) -> None:
        """Tüm tabloları siler. DİKKAT: Tüm veri kaybolur!"""
        Base.metadata.drop_all(bind=self.engine)
    
    def create_session(self) -> Session:
        """
        Yeni bir session oluşturur.
        
        Returns:
            Session: SQLAlchemy session objesi
        
        Not:
            Session'ı kullandıktan sonra close() çağrılmalı.
            Mümkünse get_session() context manager'ını kullan.
        """
        return self.SessionLocal()
    
    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """
        Context manager ile güvenli session yönetimi.
        
        Yields:
            Session: SQLAlchemy session objesi
        
        Örnek:
            ```python
            with db.get_session() as session:
                asset = Asset(symbol="AAPL", name="Apple Inc.")
                session.add(asset)
                session.commit()
            ```
        """
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
    
    def check_connection(self) -> bool:
        """
        Veritabanı bağlantısını kontrol eder.
        
        Returns:
            bool: Bağlantı başarılı ise True
        """
        try:
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return True
        except Exception as e:
            print(f"Veritabanı bağlantı hatası: {e}")
            return False
    
    def get_db_info(self) -> dict:
        """
        Veritabanı bilgilerini döndürür.
        
        Returns:
            dict: Veritabanı meta bilgileri
        """
        info = {
            "path": self.db_path,
            "exists": os.path.exists(self.db_path),
            "size_mb": 0,
            "tables": [],
            "wal_mode": False,
        }
        
        if info["exists"]:
            info["size_mb"] = round(os.path.getsize(self.db_path) / (1024 * 1024), 2)
        
        try:
            with self.engine.connect() as conn:
                # Tablo listesi
                result = conn.execute(text(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                ))
                info["tables"] = [row[0] for row in result]
                
                # WAL modu kontrolü
                result = conn.execute(text("PRAGMA journal_mode"))
                info["wal_mode"] = result.scalar().upper() == "WAL"
        except Exception:
            pass
        
        return info


# Singleton pattern - global database instance
_db_instance: Optional[DatabaseManager] = None


def get_database(db_path: Optional[str] = None) -> DatabaseManager:
    """
    Global DatabaseManager instance'ını döndürür (Singleton).
    
    Args:
        db_path: Veritabanı yolu. İlk çağrıda kullanılır.
    
    Returns:
        DatabaseManager: Veritabanı yöneticisi
    
    Örnek:
        ```python
        db = get_database()
        with db.get_session() as session:
            # işlemler...
        ```
    """
    global _db_instance
    if _db_instance is None:
        _db_instance = DatabaseManager(db_path)
    return _db_instance


def reset_database() -> None:
    """
    Global database instance'ını sıfırlar.
    Test senaryoları için kullanışlı.
    """
    global _db_instance
    _db_instance = None

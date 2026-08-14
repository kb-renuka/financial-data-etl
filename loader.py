"""
Loader module: Inserts transformed data into PostgreSQL database.
Handles batch loading, transaction management, and error recovery.
"""

import pandas as pd
import logging
from typing import Dict, Tuple
from datetime import datetime
from sqlalchemy import create_engine, text, exc
from sqlalchemy.orm import sessionmaker

logger = logging.getLogger(__name__)


class DataLoader:
    """Load cleaned data into PostgreSQL"""
    
    def __init__(self, connection_string: str, batch_size: int = 1000):
        """
        Initialize loader with database connection
        
        Args:
            connection_string: SQLAlchemy connection string
            batch_size: Records to commit in each batch
        """
        self.connection_string = connection_string
        self.batch_size = batch_size
        self.records_loaded = 0
        self.records_failed = 0
        
        try:
            self.engine = create_engine(connection_string)
            self.Session = sessionmaker(bind=self.engine)
            logger.info("Database connection established")
        except exc.ArgumentError as e:
            logger.error(f"Invalid connection string: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            raise
    
    def load_to_database(self, df: pd.DataFrame, table_name: str = 'daily_trades') -> Tuple[int, int]:
        """
        Load DataFrame into PostgreSQL
        
        Args:
            df: Cleaned DataFrame to load
            table_name: Target table name
            
        Returns:
            Tuple of (records_loaded, records_failed)
            
        Raises:
            ValueError: If DataFrame is empty
            Exception: If database operation fails
        """
        if df.empty:
            logger.warning("DataFrame is empty - nothing to load")
            return 0, 0
        
        logger.info(f"Starting data load to table '{table_name}'...")
        logger.info(f"Total records to load: {len(df)}")
        
        self.records_loaded = 0
        self.records_failed = 0
        
        try:
            # Prepare data
            df_prepared = self._prepare_dataframe(df)
            
            # Load in batches
            for i in range(0, len(df_prepared), self.batch_size):
                batch = df_prepared.iloc[i:i + self.batch_size]
                success, failed = self._load_batch(batch, table_name)
                self.records_loaded += success
                self.records_failed += failed
                
                # Log progress
                total_batches = (len(df_prepared) + self.batch_size - 1) // self.batch_size
                current_batch = (i // self.batch_size) + 1
                logger.info(f"Batch {current_batch}/{total_batches}: "
                           f"{success} loaded, {failed} failed")
            
            logger.info(f"Load complete: {self.records_loaded} records loaded, "
                       f"{self.records_failed} failed")
            
            return self.records_loaded, self.records_failed
            
        except Exception as e:
            logger.error(f"Load operation failed: {e}")
            raise
    
    def _prepare_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Prepare DataFrame for database insertion"""
        df = df.copy()
        
        # Rename columns to match database schema
        column_mapping = {
            'date': 'trade_date',
            'open': 'open_price',
            'high': 'high_price',
            'low': 'low_price',
            'close': 'close_price'
        }
        df = df.rename(columns=column_mapping)
        
        # Select only columns needed for database
        db_columns = ['ticker', 'trade_date', 'open_price', 'high_price', 
                     'low_price', 'close_price', 'volume']
        df = df[db_columns]
        
        # Convert date to string format for SQL
        df['trade_date'] = df['trade_date'].dt.strftime('%Y-%m-%d')
        
        logger.debug(f"DataFrame prepared: {len(df)} rows, {len(df.columns)} columns")
        
        return df
    
    def _load_batch(self, batch: pd.DataFrame, table_name: str) -> Tuple[int, int]:
        """
        Load a batch of records using raw SQL for performance
        
        Args:
            batch: DataFrame batch to load
            table_name: Target table name
            
        Returns:
            Tuple of (loaded_count, failed_count)
        """
        session = self.Session()
        loaded = 0
        failed = 0
        
        try:
            # Use to_sql with if_exists='append' for insert
            batch.to_sql(table_name, 
                        self.engine, 
                        if_exists='append', 
                        index=False,
                        method='multi')
            
            loaded = len(batch)
            logger.debug(f"Successfully loaded batch of {loaded} records")
            
        except exc.IntegrityError as e:
            # Handle unique constraint violation (duplicate date-ticker)
            logger.warning(f"Integrity error (duplicate record): {e}")
            failed = len(batch)
            
            # Try inserting records one by one, skip duplicates
            loaded, failed = self._load_single_records(batch, table_name)
            
        except Exception as e:
            logger.error(f"Batch load failed: {e}")
            failed = len(batch)
            
        finally:
            session.close()
        
        return loaded, failed
    
    def _load_single_records(self, batch: pd.DataFrame, table_name: str) -> Tuple[int, int]:
        """
        Load records one by one, skipping duplicates
        
        Args:
            batch: DataFrame batch
            table_name: Target table name
            
        Returns:
            Tuple of (loaded_count, failed_count)
        """
        loaded = 0
        failed = 0
        
        for idx, row in batch.iterrows():
            try:
                # Use ON CONFLICT DO NOTHING for duplicate handling
                row_df = pd.DataFrame([row])
                row_df.to_sql(table_name, 
                            self.engine, 
                            if_exists='append', 
                            index=False)
                loaded += 1
                
            except exc.IntegrityError:
                # Duplicate record - skip it
                logger.debug(f"Skipped duplicate record: {row['ticker']} on {row['trade_date']}")
                failed += 1
                
            except Exception as e:
                logger.warning(f"Failed to load record: {e}")
                failed += 1
        
        return loaded, failed
    
    def log_pipeline_execution(self, 
                              stage: str,
                              status: str,
                              records_processed: int,
                              records_failed: int,
                              duration_seconds: float) -> bool:
        """
        Log pipeline execution details to database
        
        Args:
            stage: Pipeline stage name
            status: 'success' or 'failed'
            records_processed: Records processed in this stage
            records_failed: Records failed in this stage
            duration_seconds: Execution time
            
        Returns:
            True if logged successfully
        """
        try:
            with self.engine.connect() as conn:
                query = text("""
                    INSERT INTO pipeline_logs 
                    (stage, status, records_processed, records_failed, duration_seconds)
                    VALUES (:stage, :status, :records_processed, :records_failed, :duration)
                """)
                
                conn.execute(query, {
                    'stage': stage,
                    'status': status,
                    'records_processed': records_processed,
                    'records_failed': records_failed,
                    'duration': duration_seconds
                })
                conn.commit()
                
                logger.info(f"Logged execution: {stage} - {status}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to log execution: {e}")
            return False
    
    def get_table_stats(self, table_name: str = 'daily_trades') -> Dict:
        """Get statistics about loaded data"""
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text(f"""
                    SELECT 
                        COUNT(*) as total_records,
                        COUNT(DISTINCT ticker) as unique_tickers,
                        MIN(trade_date) as earliest_date,
                        MAX(trade_date) as latest_date,
                        AVG(close_price) as avg_close_price,
                        SUM(volume) as total_volume
                    FROM {table_name}
                """))
                
                stats = dict(result.fetchone())
                return stats
                
        except Exception as e:
            logger.error(f"Failed to fetch table stats: {e}")
            return {}
    
    def get_loader_summary(self) -> Dict:
        """Get summary of loading statistics"""
        return {
            'records_loaded': self.records_loaded,
            'records_failed': self.records_failed,
            'total_attempted': self.records_loaded + self.records_failed,
            'success_rate': (self.records_loaded / (self.records_loaded + self.records_failed) * 100 
                           if (self.records_loaded + self.records_failed) > 0 else 0)
        }
    
    def close(self):
        """Close database connection"""
        self.engine.dispose()
        logger.info("Database connection closed")

"""
Pipeline module: Orchestrates the ETL workflow.
Coordinates extraction, transformation, and loading stages.
"""

import logging
import time
from typing import Dict, Tuple
from datetime import datetime

from .extractor import DataExtractor
from .transformer import DataTransformer
from .loader import DataLoader

logger = logging.getLogger(__name__)


class ETLPipeline:
    """Main ETL pipeline orchestrator"""
    
    def __init__(self, config):
        """
        Initialize ETL pipeline
        
        Args:
            config: Configuration object with database and pipeline settings
        """
        self.config = config
        
        # Initialize components
        self.extractor = DataExtractor(batch_size=config.BATCH_SIZE)
        self.transformer = DataTransformer(
            required_columns=config.REQUIRED_COLUMNS,
            min_price=config.MIN_PRICE,
            max_volume=config.MAX_VOLUME
        )
        self.loader = DataLoader(
            connection_string=config.DATABASE_URL,
            batch_size=config.BATCH_SIZE
        )
        
        # Execution tracking
        self.start_time = None
        self.end_time = None
        self.execution_summary = {}
    
    def run_from_csv(self, csv_path: str) -> Dict:
        """
        Execute full ETL pipeline from CSV source
        
        Args:
            csv_path: Path to CSV file
            
        Returns:
            Dictionary with execution summary
        """
        self.start_time = time.time()
        logger.info("=" * 60)
        logger.info("ETL PIPELINE STARTED")
        logger.info("=" * 60)
        logger.info(f"Source: {csv_path}")
        logger.info(f"Database: {self.config.DB_HOST}:{self.config.DB_PORT}/{self.config.DB_NAME}")
        
        try:
            # EXTRACT
            logger.info("\n[STAGE 1] EXTRACTION")
            logger.info("-" * 60)
            extract_start = time.time()
            
            df_raw, record_count = self.extractor.extract_from_csv(csv_path)
            
            extract_duration = time.time() - extract_start
            logger.info(f"✓ Extraction completed in {extract_duration:.2f}s")
            logger.info(f"  Records extracted: {record_count}")
            
            # TRANSFORM
            logger.info("\n[STAGE 2] TRANSFORMATION")
            logger.info("-" * 60)
            transform_start = time.time()
            
            df_clean, invalid_records = self.transformer.transform(df_raw)
            transform_duration = time.time() - transform_start
            
            logger.info(f"✓ Transformation completed in {transform_duration:.2f}s")
            summary = self.transformer.get_transformation_summary()
            logger.info(f"  Valid records: {summary['records_valid']}")
            logger.info(f"  Invalid records: {summary['records_invalid']}")
            logger.info(f"  Success rate: {summary['records_valid']/summary['total_processed']*100:.1f}%")
            
            # LOAD
            logger.info("\n[STAGE 3] LOADING")
            logger.info("-" * 60)
            load_start = time.time()
            
            loaded, failed = self.loader.load_to_database(df_clean)
            load_duration = time.time() - load_start
            
            logger.info(f"✓ Loading completed in {load_duration:.2f}s")
            summary = self.loader.get_loader_summary()
            logger.info(f"  Records loaded: {summary['records_loaded']}")
            logger.info(f"  Records failed: {summary['records_failed']}")
            logger.info(f"  Success rate: {summary['success_rate']:.1f}%")
            
            # Get table statistics
            logger.info("\n[STAGE 4] VERIFICATION")
            logger.info("-" * 60)
            stats = self.loader.get_table_stats()
            logger.info(f"✓ Database verification complete")
            logger.info(f"  Total records in database: {stats.get('total_records', 0)}")
            logger.info(f"  Unique tickers: {stats.get('unique_tickers', 0)}")
            logger.info(f"  Date range: {stats.get('earliest_date', 'N/A')} to {stats.get('latest_date', 'N/A')}")
            
            # Log pipeline execution
            self.end_time = time.time()
            total_duration = self.end_time - self.start_time
            
            self.loader.log_pipeline_execution(
                stage='full_pipeline',
                status='success',
                records_processed=loaded,
                records_failed=failed,
                duration_seconds=total_duration
            )
            
            # Build summary
            self.execution_summary = {
                'status': 'SUCCESS',
                'timestamp': datetime.now().isoformat(),
                'total_duration_seconds': total_duration,
                'extraction': {
                    'records_extracted': record_count,
                    'duration_seconds': extract_duration
                },
                'transformation': {
                    'records_valid': summary.get('records_valid', 0),
                    'records_invalid': summary.get('records_invalid', 0),
                    'duration_seconds': transform_duration
                },
                'loading': {
                    'records_loaded': loaded,
                    'records_failed': failed,
                    'duration_seconds': load_duration
                },
                'database_stats': stats
            }
            
            # Final summary
            logger.info("\n" + "=" * 60)
            logger.info("ETL PIPELINE COMPLETED SUCCESSFULLY")
            logger.info("=" * 60)
            logger.info(f"Total duration: {total_duration:.2f}s")
            logger.info(f"Overall throughput: {record_count/total_duration:.0f} records/sec")
            
            return self.execution_summary
            
        except Exception as e:
            self.end_time = time.time()
            logger.error("\n" + "=" * 60)
            logger.error("ETL PIPELINE FAILED")
            logger.error("=" * 60)
            logger.error(f"Error: {str(e)}")
            
            self.execution_summary = {
                'status': 'FAILED',
                'timestamp': datetime.now().isoformat(),
                'error': str(e),
                'total_duration_seconds': self.end_time - self.start_time
            }
            
            # Log failure
            self.loader.log_pipeline_execution(
                stage='full_pipeline',
                status='failed',
                records_processed=0,
                records_failed=record_count,
                duration_seconds=self.end_time - self.start_time
            )
            
            raise
        
        finally:
            self.loader.close()
    
    def get_execution_summary(self) -> Dict:
        """Get summary of pipeline execution"""
        return self.execution_summary


class PipelineBuilder:
    """Fluent interface for building pipelines"""
    
    def __init__(self, config):
        self.config = config
    
    def with_csv_source(self, path: str):
        """Configure CSV data source"""
        self.csv_path = path
        return self
    
    def build(self) -> ETLPipeline:
        """Build the pipeline"""
        return ETLPipeline(self.config)

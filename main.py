#!/usr/bin/env python3
"""
Main entry point for Financial Data ETL Pipeline
Run: python main.py
"""

import logging
import sys
import argparse
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from config import config
from src.pipeline import ETLPipeline


def setup_logging(log_level: str = 'INFO'):
    """Configure logging"""
    logging.basicConfig(
        level=log_level,
        format='[%(asctime)s] [%(levelname)s] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('pipeline.log')
        ]
    )
    return logging.getLogger(__name__)


def main():
    """Main pipeline execution"""
    parser = argparse.ArgumentParser(
        description='Financial Data ETL Pipeline',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                          # Run with default CSV
  python main.py --data data/raw/my_data.csv
  python main.py --dry-run                # Show what would happen
        """
    )
    
    parser.add_argument(
        '--data',
        type=str,
        default=config.RAW_DATA_PATH,
        help=f'Path to CSV data file (default: {config.RAW_DATA_PATH})'
    )
    
    parser.add_argument(
        '--log-level',
        type=str,
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        default=config.LOG_LEVEL,
        help=f'Logging level (default: {config.LOG_LEVEL})'
    )
    
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Preview without loading to database'
    )
    
    args = parser.parse_args()
    
    # Setup logging
    logger = setup_logging(args.log_level)
    
    logger.info("Financial Data ETL Pipeline")
    logger.info(f"Python version: {sys.version.split()[0]}")
    
    try:
        # Verify CSV file exists
        csv_path = Path(args.data)
        if not csv_path.exists():
            logger.error(f"CSV file not found: {args.data}")
            logger.info(f"Please check the file path and try again")
            sys.exit(1)
        
        logger.info(f"CSV file found: {csv_path}")
        
        # Initialize pipeline
        pipeline = ETLPipeline(config)
        
        if args.dry_run:
            logger.info("DRY RUN MODE - No data will be loaded to database")
            # Just do extraction and transformation
            from src.extractor import DataExtractor
            from src.transformer import DataTransformer
            
            extractor = DataExtractor()
            df_raw, count = extractor.extract_from_csv(str(csv_path))
            
            transformer = DataTransformer(
                required_columns=config.REQUIRED_COLUMNS,
                min_price=config.MIN_PRICE,
                max_volume=config.MAX_VOLUME
            )
            df_clean, invalid = transformer.transform(df_raw)
            
            logger.info("\nDRY RUN RESULTS:")
            logger.info(f"  Extracted: {count} records")
            logger.info(f"  Valid: {len(df_clean)} records")
            logger.info(f"  Invalid: {len(invalid)} records")
            logger.info(f"  Would load: {len(df_clean)} records to database")
            
            if not df_clean.empty:
                logger.info("\nSample of data to be loaded:")
                logger.info(df_clean.head(3).to_string())
            
            return 0
        
        # Run full pipeline
        summary = pipeline.run_from_csv(str(csv_path))
        
        # Print summary
        print("\n" + "=" * 70)
        print("EXECUTION SUMMARY")
        print("=" * 70)
        print(f"Status: {summary['status']}")
        print(f"Duration: {summary['total_duration_seconds']:.2f}s")
        print(f"\nExtraction: {summary['extraction']['records_extracted']} records")
        print(f"Transformation: {summary['transformation']['records_valid']} valid, "
              f"{summary['transformation']['records_invalid']} invalid")
        print(f"Loading: {summary['loading']['records_loaded']} loaded, "
              f"{summary['loading']['records_failed']} failed")
        print(f"\nDatabase: {summary['database_stats'].get('total_records', 0)} total records")
        print(f"Tickers: {summary['database_stats'].get('unique_tickers', 0)} unique")
        print("=" * 70)
        
        return 0 if summary['status'] == 'SUCCESS' else 1
        
    except KeyboardInterrupt:
        logger.info("\nPipeline interrupted by user")
        return 130
    
    except Exception as e:
        logger.exception(f"Pipeline failed: {e}")
        return 1


if __name__ == '__main__':
    sys.exit(main())

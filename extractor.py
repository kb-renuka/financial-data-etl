"""
Extractor module: Reads raw data from various sources (CSV, APIs, databases).
Handles file I/O and initial data loading.
"""

import pandas as pd
import logging
from pathlib import Path
from typing import List, Dict, Tuple
import requests

logger = logging.getLogger(__name__)


class DataExtractor:
    """Extract raw data from multiple sources"""
    
    def __init__(self, batch_size: int = 1000):
        """
        Initialize extractor
        
        Args:
            batch_size: Number of records to process at a time
        """
        self.batch_size = batch_size
        self.records_extracted = 0
        
    def extract_from_csv(self, file_path: str) -> Tuple[pd.DataFrame, int]:
        """
        Extract data from CSV file
        
        Args:
            file_path: Path to CSV file
            
        Returns:
            Tuple of (DataFrame, record_count)
            
        Raises:
            FileNotFoundError: If CSV file doesn't exist
            pd.errors.ParserError: If CSV is malformed
        """
        try:
            file_path = Path(file_path)
            
            if not file_path.exists():
                raise FileNotFoundError(f"CSV file not found: {file_path}")
            
            logger.info(f"Extracting data from {file_path}...")
            
            # Read CSV in chunks for large files
            df = pd.read_csv(file_path)
            
            self.records_extracted = len(df)
            logger.info(f"Extracted {self.records_extracted} records from CSV")
            
            return df, self.records_extracted
            
        except FileNotFoundError as e:
            logger.error(f"File error: {e}")
            raise
        except pd.errors.ParserError as e:
            logger.error(f"CSV parsing error: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error during extraction: {e}")
            raise
    
    def extract_from_api(self, 
                        api_url: str, 
                        params: Dict = None,
                        headers: Dict = None) -> Tuple[pd.DataFrame, int]:
        """
        Extract data from REST API
        
        Args:
            api_url: API endpoint URL
            params: Query parameters
            headers: Request headers
            
        Returns:
            Tuple of (DataFrame, record_count)
            
        Raises:
            requests.RequestException: If API call fails
        """
        try:
            logger.info(f"Extracting data from API: {api_url}")
            
            response = requests.get(api_url, params=params, headers=headers, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            # Handle common API response formats
            if isinstance(data, list):
                records = data
            elif 'data' in data:
                records = data['data']
            elif 'records' in data:
                records = data['records']
            else:
                logger.warning("Unexpected API response format")
                records = []
            
            df = pd.DataFrame(records)
            self.records_extracted = len(df)
            
            logger.info(f"Extracted {self.records_extracted} records from API")
            return df, self.records_extracted
            
        except requests.RequestException as e:
            logger.error(f"API request failed: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error during API extraction: {e}")
            raise
    
    def extract_from_database(self, 
                             connection_string: str,
                             query: str) -> Tuple[pd.DataFrame, int]:
        """
        Extract data from another database
        
        Args:
            connection_string: Database connection string
            query: SQL query to execute
            
        Returns:
            Tuple of (DataFrame, record_count)
        """
        try:
            logger.info(f"Extracting data from database query...")
            
            df = pd.read_sql(query, connection_string)
            self.records_extracted = len(df)
            
            logger.info(f"Extracted {self.records_extracted} records from database")
            return df, self.records_extracted
            
        except Exception as e:
            logger.error(f"Database extraction failed: {e}")
            raise
    
    def get_extraction_summary(self) -> Dict:
        """Get summary of extraction statistics"""
        return {
            'records_extracted': self.records_extracted,
            'batch_size': self.batch_size
        }

"""
Structured logging system for DITA RAG
Logs queries, responses, and performance metrics
"""

import logging
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any


class RAGLogger:
    """Structured logger for RAG system"""

    def __init__(self, log_dir: str = "./logs"):
        """
        Initialize logger

        Args:
            log_dir: Directory to store log files
        """
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)

        # Setup JSON logger
        self.json_logger = self._setup_json_logger()

        # Setup console logger
        self.console_logger = self._setup_console_logger()

    def _setup_json_logger(self) -> logging.Logger:
        """Setup JSON file logger"""
        logger = logging.getLogger('rag_json')
        logger.setLevel(logging.INFO)

        # Create file handler with date
        log_file = self.log_dir / f"rag_{datetime.now().strftime('%Y%m%d')}.jsonl"
        handler = logging.FileHandler(log_file, encoding='utf-8')

        # No formatter needed for JSON
        logger.addHandler(handler)

        return logger

    def _setup_console_logger(self) -> logging.Logger:
        """Setup console logger"""
        logger = logging.getLogger('rag_console')
        logger.setLevel(logging.INFO)

        # Console handler
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '[%(asctime)s] %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

        return logger

    def log_query(
        self,
        question: str,
        language: str,
        num_chunks_retrieved: int,
        response_time: float,
        answer_length: int,
        sources: list
    ):
        """
        Log a query with all metadata

        Args:
            question: User question
            language: Detected language
            num_chunks_retrieved: Number of chunks retrieved
            response_time: Time taken to generate response
            answer_length: Length of answer in characters
            sources: List of source documents
        """
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'event': 'query',
            'question': question,
            'language': language,
            'metrics': {
                'num_chunks_retrieved': num_chunks_retrieved,
                'response_time_seconds': round(response_time, 2),
                'answer_length': answer_length
            },
            'sources': [
                {
                    'file': src['metadata'].get('source_file', 'N/A'),
                    'title': src['metadata'].get('title', 'N/A'),
                    'type': src['metadata'].get('type', 'N/A')
                }
                for src in sources
            ]
        }

        # Log to JSON file
        self.json_logger.info(json.dumps(log_entry, ensure_ascii=False))

        # Log to console
        self.console_logger.info(
            f"Query: '{question[:50]}...' | Lang: {language} | "
            f"Time: {response_time:.2f}s | Sources: {num_chunks_retrieved}"
        )

    def log_error(self, error_type: str, error_message: str, context: Dict[str, Any] = None):
        """
        Log an error

        Args:
            error_type: Type of error
            error_message: Error message
            context: Additional context
        """
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'event': 'error',
            'error_type': error_type,
            'error_message': error_message,
            'context': context or {}
        }

        self.json_logger.error(json.dumps(log_entry, ensure_ascii=False))
        self.console_logger.error(f"Error: {error_type} - {error_message}")

    def log_system_event(self, event_type: str, details: Dict[str, Any]):
        """
        Log a system event

        Args:
            event_type: Type of event
            details: Event details
        """
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'event': event_type,
            'details': details
        }

        self.json_logger.info(json.dumps(log_entry, ensure_ascii=False))
        self.console_logger.info(f"System: {event_type}")

    def get_statistics(self, days: int = 1) -> Dict[str, Any]:
        """
        Get statistics from logs

        Args:
            days: Number of days to analyze

        Returns:
            Statistics dictionary
        """
        stats = {
            'total_queries': 0,
            'avg_response_time': 0,
            'languages': {'fr': 0, 'en': 0},
            'errors': 0,
            'most_used_sources': {}
        }

        # Read recent log files
        for log_file in self.log_dir.glob('rag_*.jsonl'):
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        try:
                            entry = json.loads(line)

                            if entry['event'] == 'query':
                                stats['total_queries'] += 1
                                stats['languages'][entry['language']] = \
                                    stats['languages'].get(entry['language'], 0) + 1

                                # Track response times
                                rt = entry['metrics']['response_time_seconds']
                                stats['avg_response_time'] += rt

                            elif entry['event'] == 'error':
                                stats['errors'] += 1

                        except (json.JSONDecodeError, KeyError):
                            continue

            except Exception:
                continue

        # Calculate averages
        if stats['total_queries'] > 0:
            stats['avg_response_time'] /= stats['total_queries']
            stats['avg_response_time'] = round(stats['avg_response_time'], 2)

        return stats


# Global logger instance
_logger_instance = None


def get_logger() -> RAGLogger:
    """Get global logger instance"""
    global _logger_instance
    if _logger_instance is None:
        _logger_instance = RAGLogger()
    return _logger_instance

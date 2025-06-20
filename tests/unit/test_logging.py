"""
Unit tests for logging functionality in AI Rails.
"""
import os
import json
import pytest
from pathlib import Path
from datetime import datetime
from unittest.mock import patch, mock_open, MagicMock
import tempfile
import shutil


class TestLogEvent:
    """Test cases for the log_event function."""
    
    def test_log_basic_event(self, temp_dir, mock_time):
        """Test logging a basic event."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import log_event
        
        # Set up log directory
        log_dir = temp_dir / "logs"
        log_dir.mkdir(exist_ok=True)
        log_file = log_dir / "test_session.json"
        
        # Log an event
        log_event(
            event_type="test_event",
            data={"message": "Test message", "value": 42},
            log_file=str(log_file)
        )
        
        # Verify log file was created and contains event
        assert log_file.exists()
        
        with open(log_file, 'r') as f:
            logs = [json.loads(line) for line in f]
        
        assert len(logs) == 1
        assert logs[0]["event_type"] == "test_event"
        assert logs[0]["data"]["message"] == "Test message"
        assert logs[0]["data"]["value"] == 42
        assert "timestamp" in logs[0]
    
    def test_log_multiple_events(self, temp_dir):
        """Test logging multiple events to the same file."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import log_event
        
        log_file = temp_dir / "logs" / "multi_event.json"
        log_file.parent.mkdir(exist_ok=True)
        
        # Log multiple events
        events = [
            ("start", {"status": "initializing"}),
            ("progress", {"percent": 50}),
            ("complete", {"status": "success", "duration": 10.5})
        ]
        
        for event_type, data in events:
            log_event(event_type, data, str(log_file))
        
        # Read and verify all events
        with open(log_file, 'r') as f:
            logs = [json.loads(line) for line in f]
        
        assert len(logs) == 3
        assert logs[0]["event_type"] == "start"
        assert logs[1]["data"]["percent"] == 50
        assert logs[2]["data"]["duration"] == 10.5
    
    def test_log_event_creates_directory(self, temp_dir):
        """Test that log_event creates the log directory if it doesn't exist."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import log_event
        
        # Use a non-existent directory
        log_file = temp_dir / "new_logs" / "subdir" / "test.json"
        
        assert not log_file.parent.exists()
        
        # Log event should create directory
        log_event("test", {"data": "value"}, str(log_file))
        
        assert log_file.parent.exists()
        assert log_file.exists()
    
    def test_log_event_with_complex_data(self, temp_dir):
        """Test logging events with complex nested data structures."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import log_event
        
        log_file = temp_dir / "logs" / "complex.json"
        log_file.parent.mkdir(exist_ok=True)
        
        complex_data = {
            "user": {
                "id": 123,
                "name": "Test User",
                "roles": ["admin", "developer"]
            },
            "request": {
                "method": "POST",
                "path": "/api/test",
                "headers": {
                    "Content-Type": "application/json",
                    "Authorization": "Bearer token"
                }
            },
            "response": {
                "status": 200,
                "data": {
                    "results": [
                        {"id": 1, "value": "first"},
                        {"id": 2, "value": "second"}
                    ]
                }
            }
        }
        
        log_event("api_call", complex_data, str(log_file))
        
        # Verify complex data is properly serialized
        with open(log_file, 'r') as f:
            log = json.loads(f.readline())
        
        assert log["data"]["user"]["roles"] == ["admin", "developer"]
        assert log["data"]["response"]["data"]["results"][0]["value"] == "first"
    
    def test_log_event_with_none_values(self, temp_dir):
        """Test logging events with None values in data."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import log_event
        
        log_file = temp_dir / "logs" / "none_values.json"
        log_file.parent.mkdir(exist_ok=True)
        
        data_with_none = {
            "result": None,
            "error": None,
            "count": 0,
            "flag": False
        }
        
        log_event("test", data_with_none, str(log_file))
        
        with open(log_file, 'r') as f:
            log = json.loads(f.readline())
        
        assert log["data"]["result"] is None
        assert log["data"]["count"] == 0
        assert log["data"]["flag"] is False
    
    def test_log_event_file_permissions(self, temp_dir):
        """Test handling of file permission errors."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import log_event
        
        # Create a read-only directory
        readonly_dir = temp_dir / "readonly"
        readonly_dir.mkdir()
        log_file = readonly_dir / "test.json"
        
        # Make directory read-only (skip on Windows)
        if os.name != 'nt':
            os.chmod(readonly_dir, 0o444)
            
            # Attempt to log should handle permission error gracefully
            try:
                log_event("test", {"data": "value"}, str(log_file))
            except PermissionError:
                # Expected behavior
                pass
            finally:
                # Restore permissions for cleanup
                os.chmod(readonly_dir, 0o755)
    
    def test_log_event_concurrent_writes(self, temp_dir):
        """Test concurrent writes to the same log file."""
        import sys
        import threading
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import log_event
        
        log_file = temp_dir / "logs" / "concurrent.json"
        log_file.parent.mkdir(exist_ok=True)
        
        def write_logs(thread_id, count):
            for i in range(count):
                log_event(
                    f"thread_{thread_id}",
                    {"iteration": i, "thread": thread_id},
                    str(log_file)
                )
        
        # Create multiple threads writing to same file
        threads = []
        for i in range(3):
            t = threading.Thread(target=write_logs, args=(i, 5))
            threads.append(t)
            t.start()
        
        # Wait for all threads
        for t in threads:
            t.join()
        
        # Verify all logs were written
        with open(log_file, 'r') as f:
            logs = [json.loads(line) for line in f]
        
        assert len(logs) == 15  # 3 threads * 5 logs each
        
        # Check that logs from all threads are present
        thread_counts = {0: 0, 1: 0, 2: 0}
        for log in logs:
            thread_id = log["data"]["thread"]
            thread_counts[thread_id] += 1
        
        assert all(count == 5 for count in thread_counts.values())
    
    def test_log_event_timestamp_format(self, temp_dir, mock_time):
        """Test timestamp format in logged events."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import log_event
        
        log_file = temp_dir / "logs" / "timestamp.json"
        log_file.parent.mkdir(exist_ok=True)
        
        log_event("test", {"data": "value"}, str(log_file))
        
        with open(log_file, 'r') as f:
            log = json.loads(f.readline())
        
        # Check timestamp format (ISO 8601)
        timestamp = log["timestamp"]
        # Should be able to parse it
        dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
        assert dt.year == 2024
        assert dt.month == 1
        assert dt.day == 1
    
    def test_log_event_special_characters(self, temp_dir):
        """Test logging data with special characters."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import log_event
        
        log_file = temp_dir / "logs" / "special_chars.json"
        log_file.parent.mkdir(exist_ok=True)
        
        special_data = {
            "message": 'Special characters: "quotes" \n newline \t tab',
            "unicode": "émojis: 😀 🚀 ✨",
            "escaped": "backslash: \\ and more",
            "json_like": '{"nested": "json"}',
        }
        
        log_event("special", special_data, str(log_file))
        
        # Read and verify special characters are preserved
        with open(log_file, 'r') as f:
            log = json.loads(f.readline())
        
        assert '"quotes"' in log["data"]["message"]
        assert "\\n" in repr(log["data"]["message"])  # Newline is escaped in JSON
        assert "😀" in log["data"]["unicode"]
        assert "\\" in log["data"]["escaped"]
    
    def test_log_event_large_data(self, temp_dir):
        """Test logging very large data structures."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import log_event
        
        log_file = temp_dir / "logs" / "large.json"
        log_file.parent.mkdir(exist_ok=True)
        
        # Create large data structure
        large_data = {
            "items": [{"id": i, "data": f"Item {i}" * 100} for i in range(100)],
            "metadata": {
                "count": 100,
                "description": "Large dataset for testing"
            }
        }
        
        log_event("large_data", large_data, str(log_file))
        
        # Verify it was written correctly
        with open(log_file, 'r') as f:
            log = json.loads(f.readline())
        
        assert len(log["data"]["items"]) == 100
        assert log["data"]["metadata"]["count"] == 100
    
    def test_log_event_error_handling(self, temp_dir, monkeypatch):
        """Test error handling in log_event function."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import log_event
        
        log_file = temp_dir / "logs" / "error.json"
        log_file.parent.mkdir(exist_ok=True)
        
        # Mock json.dumps to raise an error
        original_dumps = json.dumps
        
        def failing_dumps(*args, **kwargs):
            raise ValueError("JSON serialization failed")
        
        monkeypatch.setattr(json, "dumps", failing_dumps)
        
        # Should handle the error gracefully (not crash)
        try:
            log_event("test", {"data": "value"}, str(log_file))
        except ValueError:
            # Expected if error is propagated
            pass
        finally:
            # Restore original function
            monkeypatch.setattr(json, "dumps", original_dumps)
    
    def test_log_session_tracking(self, temp_dir):
        """Test session tracking in logs."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        from ai_rails_backend import log_event
        
        # Simulate different sessions
        session1_file = temp_dir / "logs" / "session1.json"
        session2_file = temp_dir / "logs" / "session2.json"
        
        for f in [session1_file, session2_file]:
            f.parent.mkdir(exist_ok=True)
        
        # Log events to different sessions
        log_event("start", {"session": "1"}, str(session1_file))
        log_event("start", {"session": "2"}, str(session2_file))
        log_event("end", {"session": "1"}, str(session1_file))
        log_event("end", {"session": "2"}, str(session2_file))
        
        # Verify sessions are kept separate
        with open(session1_file, 'r') as f:
            session1_logs = [json.loads(line) for line in f]
        
        with open(session2_file, 'r') as f:
            session2_logs = [json.loads(line) for line in f]
        
        assert len(session1_logs) == 2
        assert len(session2_logs) == 2
        assert all(log["data"]["session"] == "1" for log in session1_logs)
        assert all(log["data"]["session"] == "2" for log in session2_logs)
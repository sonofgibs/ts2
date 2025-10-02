#!/usr/bin/env python3
"""
Unit tests for TS2 Remote Download Feature

Tests the network module, settings management, and error handling.
Does not require a running server (uses mocks where appropriate).

Usage:
    python test_download_feature.py
"""

import sys
import os
import tempfile
import shutil
import json
from unittest.mock import Mock, patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 
                                'ts2-89a42761fbd305026fe9a83798a8688588e9773e'))

from ts2.network.downloadmanager import DownloadManager, NetworkError
from ts2.xobjects.xsettings import (
    XSettings, DEFAULT_SERVER_URL, DEFAULT_DOWNLOAD_DIR, 
    DEFAULT_CONNECTION_TIMEOUT
)


class TestResults:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
    
    def add_pass(self, test_name):
        self.passed += 1
        print(f"✓ {test_name}")
    
    def add_fail(self, test_name, error):
        self.failed += 1
        self.errors.append((test_name, error))
        print(f"✗ {test_name}: {error}")
    
    def summary(self):
        total = self.passed + self.failed
        print("\n" + "=" * 60)
        print(f"Test Results: {self.passed}/{total} passed")
        if self.failed > 0:
            print(f"\nFailed tests:")
            for name, error in self.errors:
                print(f"  - {name}: {error}")
        print("=" * 60)
        return self.failed == 0


def test_settings_defaults(results):
    try:
        settings = XSettings()
        
        assert settings.get_server_url() == DEFAULT_SERVER_URL
        assert settings.get_download_dir() == DEFAULT_DOWNLOAD_DIR
        assert settings.get_connection_timeout() == DEFAULT_CONNECTION_TIMEOUT
        
        results.add_pass("Settings defaults")
    except Exception as e:
        results.add_fail("Settings defaults", str(e))


def test_settings_set_get(results):
    try:
        settings = XSettings()
        
        test_url = "http://test.example.com"
        settings.set_server_url(test_url)
        assert settings.get_server_url() == test_url
        
        test_dir = "/tmp/test-downloads"
        settings.set_download_dir(test_dir)
        assert settings.get_download_dir() == test_dir
        
        test_timeout = 60
        settings.set_connection_timeout(test_timeout)
        assert settings.get_connection_timeout() == test_timeout
        
        results.add_pass("Settings set/get")
    except Exception as e:
        results.add_fail("Settings set/get", str(e))


def test_settings_invalid_values(results):
    try:
        settings = XSettings()
        
        settings.set_connection_timeout(-10)
        
        settings.set_connection_timeout(0)
        
        results.add_pass("Settings invalid values handled")
    except Exception as e:
        results.add_fail("Settings invalid values handled", str(e))


def test_download_manager_creation(results):
    try:
        dm = DownloadManager()
        assert dm is not None
        assert dm._timeout == 30
        
        results.add_pass("DownloadManager creation")
    except Exception as e:
        results.add_fail("DownloadManager creation", str(e))


def test_download_manager_timeout(results):
    try:
        dm = DownloadManager()
        dm.set_timeout(60)
        assert dm._timeout == 60
        
        dm.set_timeout(-10)
        assert dm._timeout == 30
        
        results.add_pass("DownloadManager timeout")
    except Exception as e:
        results.add_fail("DownloadManager timeout", str(e))


def test_empty_url_error(results):
    try:
        dm = DownloadManager()
        
        try:
            dm.fetch_simulation_list("")
            results.add_fail("Empty URL error", "Should raise NetworkError")
        except NetworkError as e:
            if "empty" in str(e).lower():
                results.add_pass("Empty URL error")
            else:
                results.add_fail("Empty URL error", f"Wrong error: {e}")
    except Exception as e:
        results.add_fail("Empty URL error", str(e))


def test_invalid_json_response(results):
    try:
        dm = DownloadManager()
        
        with patch('urllib.request.urlopen') as mock_urlopen:
            mock_response = MagicMock()
            mock_response.read.return_value = b"Not valid JSON"
            mock_response.headers.get.return_value = "application/json"
            mock_response.__enter__.return_value = mock_response
            mock_urlopen.return_value = mock_response
            
            try:
                dm.fetch_simulation_list("http://test.com")
                results.add_fail("Invalid JSON", "Should raise NetworkError")
            except NetworkError as e:
                if "json" in str(e).lower():
                    results.add_pass("Invalid JSON error")
                else:
                    results.add_fail("Invalid JSON", f"Wrong error: {e}")
    except Exception as e:
        results.add_fail("Invalid JSON error", str(e))


def test_valid_json_list(results):
    try:
        dm = DownloadManager()
        
        test_data = [
            {"name": "Test Sim", "url": "http://test.com/sim.ts2"}
        ]
        
        with patch('urllib.request.urlopen') as mock_urlopen:
            mock_response = MagicMock()
            mock_response.read.return_value = json.dumps(test_data).encode()
            mock_response.headers.get.return_value = "application/json"
            mock_response.__enter__.return_value = mock_response
            mock_urlopen.return_value = mock_response
            
            received_data = []
            dm.listFetched.connect(lambda data: received_data.append(data))
            
            result = dm.fetch_simulation_list("http://test.com")
            
            if result == test_data:
                results.add_pass("Valid JSON list parsing")
            else:
                results.add_fail("Valid JSON list parsing", 
                               f"Data mismatch: {result}")
    except Exception as e:
        results.add_fail("Valid JSON list parsing", str(e))


def test_file_already_exists(results):
    try:
        dm = DownloadManager()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            test_file = os.path.join(tmpdir, "test.ts2")
            with open(test_file, 'w') as f:
                f.write("existing")
            
            try:
                dm.download_simulation("http://test.com/test.ts2", 
                                     tmpdir, "test.ts2")
                results.add_fail("File exists error", "Should raise NetworkError")
            except NetworkError as e:
                if "already exists" in str(e).lower():
                    results.add_pass("File exists error")
                else:
                    results.add_fail("File exists error", f"Wrong error: {e}")
    except Exception as e:
        results.add_fail("File exists error", str(e))


def test_invalid_download_url(results):
    try:
        dm = DownloadManager()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            try:
                dm.download_simulation("not-a-url", tmpdir, "test.ts2")
                results.add_fail("Invalid URL error", "Should raise NetworkError")
            except NetworkError as e:
                if "invalid" in str(e).lower() or "url" in str(e).lower():
                    results.add_pass("Invalid URL error")
                else:
                    results.add_fail("Invalid URL error", f"Wrong error: {e}")
    except Exception as e:
        results.add_fail("Invalid URL error", str(e))


def test_file_integrity_check(results):
    try:
        dm = DownloadManager()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            empty_file = os.path.join(tmpdir, "empty.ts2")
            with open(empty_file, 'w') as f:
                pass
            
            assert not dm._verify_file_integrity(empty_file)
            
            valid_file = os.path.join(tmpdir, "valid.ts2")
            with open(valid_file, 'w') as f:
                f.write('{"title": "Test"}')
            
            assert dm._verify_file_integrity(valid_file)
            
            results.add_pass("File integrity check")
    except Exception as e:
        results.add_fail("File integrity check", str(e))


def test_recent_files(results):
    try:
        settings = XSettings()
        
        settings.add_recent("/path/to/file1.ts2")
        recent = settings.get_recent()
        assert "/path/to/file1.ts2" in recent
        
        settings.add_recent("/path/to/file2.ts2")
        recent = settings.get_recent()
        assert recent[0] == "/path/to/file2.ts2"
        
        settings.add_recent("/path/to/file1.ts2")
        recent = settings.get_recent()
        assert recent[0] == "/path/to/file1.ts2"
        
        results.add_pass("Recent files management")
    except Exception as e:
        results.add_fail("Recent files management", str(e))


def main():
    print("=" * 60)
    print("TS2 Remote Download Feature - Unit Tests")
    print("=" * 60)
    print()
    
    results = TestResults()
    
    print("Testing Settings Management...")
    test_settings_defaults(results)
    test_settings_set_get(results)
    test_settings_invalid_values(results)
    test_recent_files(results)
    
    print("\nTesting Download Manager...")
    test_download_manager_creation(results)
    test_download_manager_timeout(results)
    
    print("\nTesting Error Handling...")
    test_empty_url_error(results)
    test_invalid_json_response(results)
    test_invalid_download_url(results)
    test_file_already_exists(results)
    
    print("\nTesting Core Functionality...")
    test_valid_json_list(results)
    test_file_integrity_check(results)
    
    success = results.summary()
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""
Simple HTTP server for testing TS2 remote download feature.

This server serves simulation files and the simulations.json manifest.
Useful for local testing without setting up a full web server.

Usage:
    python test_server.py [port] [directory]

Examples:
    python test_server.py
    python test_server.py 8080
    python test_server.py 8080 /path/to/simulations

Default port: 8080
Default directory: ./test-simulations
"""

import os
import sys
import http.server
import socketserver
from pathlib import Path


class CORSHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', '*')
        
        path = self.translate_path(self.path)
        if path.endswith('.json'):
            self.send_header('Content-Type', 'application/json')
        
        super().end_headers()
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()
    
    def log_message(self, format, *args):
        sys.stdout.write("%s - - [%s] %s\n" %
                        (self.address_string(),
                         self.log_date_time_string(),
                         format % args))


def create_sample_structure(directory):
    os.makedirs(directory, exist_ok=True)
    
    manifest_path = os.path.join(directory, 'simulations.json')
    if not os.path.exists(manifest_path):
        sample_manifest = '''[
    {
        "name": "Test Simulation 1",
        "description": "A simple test simulation for download testing",
        "url": "http://localhost:8080/test1.ts2",
        "filename": "test1.ts2",
        "size": "5 KB"
    },
    {
        "name": "Test Simulation 2",
        "description": "Another test simulation",
        "url": "http://localhost:8080/test2.ts2",
        "filename": "test2.ts2",
        "size": "3 KB"
    }
]'''
        with open(manifest_path, 'w') as f:
            f.write(sample_manifest)
        print(f"Created sample manifest: {manifest_path}")
    
    test1_path = os.path.join(directory, 'test1.ts2')
    if not os.path.exists(test1_path):
        with open(test1_path, 'w') as f:
            f.write('{"title": "Test Simulation 1", "version": 0.6}')
        print(f"Created test file: {test1_path}")
    
    test2_path = os.path.join(directory, 'test2.ts2')
    if not os.path.exists(test2_path):
        with open(test2_path, 'w') as f:
            f.write('{"title": "Test Simulation 2", "version": 0.6}')
        print(f"Created test file: {test2_path}")


def main():
    port = 8080
    directory = './test-simulations'
    
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print(f"Error: Invalid port number '{sys.argv[1]}'")
            sys.exit(1)
    
    if len(sys.argv) > 2:
        directory = sys.argv[2]
    
    print("=" * 60)
    print("TS2 Test Server")
    print("=" * 60)
    print()
    
    create_sample_structure(directory)
    
    original_dir = os.getcwd()
    os.chdir(directory)
    
    print()
    print(f"Serving directory: {os.path.abspath(directory)}")
    print(f"Server address: http://localhost:{port}")
    print()
    print("Available endpoints:")
    print(f"  - Manifest: http://localhost:{port}/simulations.json")
    print(f"  - Files: http://localhost:{port}/<filename>.ts2")
    print()
    print("Use this URL in TS2 Download Settings:")
    print(f"  http://localhost:{port}")
    print()
    print("Press Ctrl+C to stop the server")
    print("=" * 60)
    print()
    
    try:
        with socketserver.TCPServer(("", port), CORSHTTPRequestHandler) as httpd:
            httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n\nServer stopped.")
        os.chdir(original_dir)
    except OSError as e:
        print(f"\nError starting server: {e}")
        print(f"Port {port} may already be in use.")
        os.chdir(original_dir)
        sys.exit(1)


if __name__ == "__main__":
    main()

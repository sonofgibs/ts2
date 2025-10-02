#
#   Copyright (C) 2008-2015 by Nicolas Piganeau
#   npi@m4x.org
#
#   This program is free software; you can redistribute it and/or modify
#   it under the terms of the GNU General Public License as published by
#   the Free Software Foundation; either version 2 of the License, or
#   (at your option) any later version.
#
#   This program is distributed in the hope that it will be useful,
#   but WITHOUT ANY WARRANTY; without even the implied warranty of
#   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#   GNU General Public License for more details.
#
#   You should have received a copy of the GNU General Public License
#   along with this program; if not, write to the
#   Free Software Foundation, Inc.,
#   59 Temple Place - Suite 330, Boston, MA  02111-1307, USA.
#

import os
import hashlib
import shutil
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError
import socket
import simplejson as json

from Qt import QtCore, QtWidgets


class NetworkError(Exception):
    pass


class DownloadManager(QtCore.QObject):
    
    progressChanged = QtCore.pyqtSignal(int, int)
    downloadComplete = QtCore.pyqtSignal(str)
    downloadError = QtCore.pyqtSignal(str)
    listFetched = QtCore.pyqtSignal(list)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._timeout = 30
        self._buffer_size = 8192
        self._user_agent = 'TS2-Client/1.0'
        
    def set_timeout(self, timeout):
        if timeout > 0:
            self._timeout = timeout
        else:
            self._timeout = 30
    
    def fetch_simulation_list(self, server_url):
        try:
            if not server_url:
                raise NetworkError("Server URL is empty")
            
            if not server_url.startswith(('http://', 'https://')):
                server_url = 'http://' + server_url
            
            if not server_url.endswith('/'):
                server_url += '/'
            
            list_url = server_url + 'simulations.json'
            
            req = Request(list_url)
            req.add_header('User-Agent', self._user_agent)
            
            with urlopen(req, timeout=self._timeout) as response:
                data = response.read()
                
                content_type = response.headers.get('Content-Type', '')
                if 'application/json' not in content_type and 'text' not in content_type:
                    raise NetworkError("Invalid content type: expected JSON")
                
                sim_list = json.loads(data.decode('utf-8'))
                
                if not isinstance(sim_list, list):
                    raise NetworkError("Invalid JSON format: expected a list")
                
                for item in sim_list:
                    if not isinstance(item, dict):
                        raise NetworkError("Invalid simulation entry format")
                    if 'name' not in item or 'url' not in item:
                        raise NetworkError("Missing required fields in simulation entry")
                
                self.listFetched.emit(sim_list)
                return sim_list
                
        except HTTPError as e:
            error_msg = f"HTTP Error {e.code}: {e.reason}"
            self.downloadError.emit(error_msg)
            raise NetworkError(error_msg)
        except URLError as e:
            if isinstance(e.reason, socket.timeout):
                error_msg = "Connection timeout: server did not respond"
            else:
                error_msg = f"Connection error: {e.reason}"
            self.downloadError.emit(error_msg)
            raise NetworkError(error_msg)
        except socket.timeout:
            error_msg = "Connection timeout: server did not respond"
            self.downloadError.emit(error_msg)
            raise NetworkError(error_msg)
        except json.JSONDecodeError as e:
            error_msg = f"Invalid JSON response: {str(e)}"
            self.downloadError.emit(error_msg)
            raise NetworkError(error_msg)
        except Exception as e:
            error_msg = f"Unexpected error: {str(e)}"
            self.downloadError.emit(error_msg)
            raise NetworkError(error_msg)
    
    def download_simulation(self, url, destination_dir, filename=None):
        temp_file = None
        try:
            if not url:
                raise NetworkError("Download URL is empty")
            
            if not url.startswith(('http://', 'https://')):
                raise NetworkError("Invalid URL format")
            
            if not os.path.exists(destination_dir):
                try:
                    os.makedirs(destination_dir, exist_ok=True)
                except OSError as e:
                    raise NetworkError(f"Cannot create destination directory: {str(e)}")
            
            if not os.access(destination_dir, os.W_OK):
                raise NetworkError("Destination directory is not writable")
            
            if filename is None:
                filename = os.path.basename(url)
                if not filename or filename == '':
                    filename = 'simulation.ts2'
            
            if not filename.endswith(('.ts2', '.tsg', '.json')):
                filename += '.ts2'
            
            destination_path = os.path.join(destination_dir, filename)
            
            if os.path.exists(destination_path):
                raise NetworkError(f"File already exists: {filename}")
            
            stat = os.statvfs(destination_dir)
            free_space = stat.f_bavail * stat.f_frsize
            min_required_space = 10 * 1024 * 1024
            if free_space < min_required_space:
                raise NetworkError("Insufficient disk space")
            
            temp_file = destination_path + '.tmp'
            
            req = Request(url)
            req.add_header('User-Agent', self._user_agent)
            
            with urlopen(req, timeout=self._timeout) as response:
                total_size = int(response.headers.get('Content-Length', 0))
                
                if total_size > 0:
                    required_space = total_size + 1024 * 1024
                    if free_space < required_space:
                        raise NetworkError("Insufficient disk space for this download")
                
                downloaded_size = 0
                
                with open(temp_file, 'wb') as f:
                    while True:
                        buffer = response.read(self._buffer_size)
                        if not buffer:
                            break
                        
                        f.write(buffer)
                        downloaded_size += len(buffer)
                        
                        if total_size > 0:
                            self.progressChanged.emit(downloaded_size, total_size)
            
            if downloaded_size == 0:
                if os.path.exists(temp_file):
                    os.remove(temp_file)
                raise NetworkError("Downloaded file is empty")
            
            if not self._verify_file_integrity(temp_file):
                if os.path.exists(temp_file):
                    os.remove(temp_file)
                raise NetworkError("Downloaded file is corrupted or invalid")
            
            shutil.move(temp_file, destination_path)
            
            self.downloadComplete.emit(destination_path)
            return destination_path
            
        except HTTPError as e:
            if temp_file and os.path.exists(temp_file):
                os.remove(temp_file)
            error_msg = f"HTTP Error {e.code}: {e.reason}"
            self.downloadError.emit(error_msg)
            raise NetworkError(error_msg)
        except URLError as e:
            if temp_file and os.path.exists(temp_file):
                os.remove(temp_file)
            if isinstance(e.reason, socket.timeout):
                error_msg = "Download timeout: server did not respond"
            else:
                error_msg = f"Download error: {e.reason}"
            self.downloadError.emit(error_msg)
            raise NetworkError(error_msg)
        except socket.timeout:
            if temp_file and os.path.exists(temp_file):
                os.remove(temp_file)
            error_msg = "Download timeout: server did not respond"
            self.downloadError.emit(error_msg)
            raise NetworkError(error_msg)
        except OSError as e:
            if temp_file and os.path.exists(temp_file):
                os.remove(temp_file)
            error_msg = f"File system error: {str(e)}"
            self.downloadError.emit(error_msg)
            raise NetworkError(error_msg)
        except Exception as e:
            if temp_file and os.path.exists(temp_file):
                os.remove(temp_file)
            error_msg = f"Unexpected error: {str(e)}"
            self.downloadError.emit(error_msg)
            raise NetworkError(error_msg)
    
    def _verify_file_integrity(self, file_path):
        try:
            if not os.path.exists(file_path):
                return False
            
            if os.path.getsize(file_path) == 0:
                return False
            
            with open(file_path, 'rb') as f:
                header = f.read(100)
                
                if header.startswith(b'PK\x03\x04'):
                    return True
                
                try:
                    content = header.decode('utf-8', errors='ignore')
                    if '{' in content or '[' in content:
                        return True
                except:
                    pass
            
            return True
            
        except Exception:
            return False

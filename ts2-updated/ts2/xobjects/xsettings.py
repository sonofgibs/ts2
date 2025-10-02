
from Qt import QtCore, Qt

import ts2.utils

DEFAULT_SERVER_URL = ""
DEFAULT_DOWNLOAD_DIR = "data"
DEFAULT_CONNECTION_TIMEOUT = 30
DEFAULT_AUTO_CHECK_UPDATES = False
DEFAULT_MAX_RECENT_FILES = 10


class XSettings(QtCore.QSettings):
    
    def __init__(self):
        super().__init__()
    
    def get_recent(self):
        """List of recent files
        
        :rtype: list of str's
        """
        try:
            s = self.value("recent")
            if s is None or s == "":
                return []
            return ts2.utils.from_json(s)
        except Exception:
            return []
    
    def add_recent(self, file_path):
        """Add a recent file to the list, moving it to front if already present"""
        try:
            lst = self.get_recent()
            if file_path in lst:
                lst.remove(file_path)
            lst.insert(0, file_path)
            
            max_recent = self.get_max_recent_files()
            if len(lst) > max_recent:
                lst = lst[:max_recent]
            
            self.setValue("recent", ts2.utils.to_json(lst))
            self.sync()
            return lst
        except Exception:
            return []
    
    def save_window(self, window):
        """Save window geometry and state"""
        try:
            object_name = window.objectName()
            if object_name:
                self.setValue(f"window/{object_name}/geometry", 
                             window.saveGeometry())
                self.setValue(f"window/{object_name}/state", 
                             window.saveState())
                self.sync()
        except Exception:
            pass
    
    def restore_window(self, window):
        """Restore window geometry and state from saved settings"""
        try:
            object_name = window.objectName()
            if not object_name:
                return
            
            geometry = self.value(f"window/{object_name}/geometry")
            if geometry is not None:
                window.restoreGeometry(geometry)
            
            state = self.value(f"window/{object_name}/state")
            if state is not None:
                window.restoreState(state)
        except Exception:
            pass
    
    def save_splitter(self, window, splitter):
        """Save splitter state"""
        try:
            object_name = window.objectName()
            if object_name:
                self.setValue(f"window/{object_name}/splitter", 
                             splitter.saveState())
                self.sync()
        except Exception:
            pass
    
    def restore_splitter(self, window, splitter):
        """Restore splitter state from saved settings"""
        try:
            object_name = window.objectName()
            if not object_name:
                return
            
            state = self.value(f"window/{object_name}/splitter")
            if state is not None:
                splitter.restoreState(state)
        except Exception:
            pass
    
    def save_tree(self, tree):
        """Save tree header state"""
        try:
            if hasattr(tree, '_settings_ki'):
                self.setValue(f"tree/{tree._settings_ki}", 
                             tree.header().saveState())
                self.sync()
        except Exception:
            pass
    
    def restore_tree(self, tree):
        """Restore tree header state from saved settings"""
        try:
            if hasattr(tree, '_settings_ki'):
                state = self.value(f"tree/{tree._settings_ki}")
                if state is not None:
                    tree.header().restoreState(state)
        except Exception:
            pass
    
    def get_server_url(self):
        """Get the configured data server URL, returns default if not set"""
        try:
            url = self.value("network/server_url", DEFAULT_SERVER_URL)
            return url if url else DEFAULT_SERVER_URL
        except Exception:
            return DEFAULT_SERVER_URL
    
    def set_server_url(self, url):
        """Set the data server URL"""
        try:
            self.setValue("network/server_url", url if url else "")
            self.sync()
        except Exception:
            pass
    
    def get_download_dir(self):
        """Get the download directory for simulations"""
        try:
            directory = self.value("network/download_dir", DEFAULT_DOWNLOAD_DIR)
            return directory if directory else DEFAULT_DOWNLOAD_DIR
        except Exception:
            return DEFAULT_DOWNLOAD_DIR
    
    def set_download_dir(self, directory):
        """Set the download directory for simulations"""
        try:
            self.setValue("network/download_dir", 
                         directory if directory else DEFAULT_DOWNLOAD_DIR)
            self.sync()
        except Exception:
            pass
    
    def get_connection_timeout(self):
        """Get the connection timeout in seconds"""
        try:
            timeout = self.value("network/timeout", DEFAULT_CONNECTION_TIMEOUT)
            timeout_int = int(timeout)
            if timeout_int <= 0:
                return DEFAULT_CONNECTION_TIMEOUT
            return timeout_int
        except (ValueError, TypeError):
            return DEFAULT_CONNECTION_TIMEOUT
    
    def set_connection_timeout(self, timeout):
        """Set the connection timeout in seconds"""
        try:
            if timeout > 0:
                self.setValue("network/timeout", timeout)
                self.sync()
        except Exception:
            pass
    
    def get_auto_check_updates(self):
        """Check if auto-update checking is enabled"""
        try:
            value = self.value("network/auto_check_updates", 
                              DEFAULT_AUTO_CHECK_UPDATES)
            if isinstance(value, bool):
                return value
            return str(value).lower() in ('true', '1', 'yes')
        except Exception:
            return DEFAULT_AUTO_CHECK_UPDATES
    
    def set_auto_check_updates(self, enabled):
        """Enable or disable auto-update checking"""
        try:
            self.setValue("network/auto_check_updates", bool(enabled))
            self.sync()
        except Exception:
            pass
    
    def get_max_recent_files(self):
        """Get maximum number of recent files to keep"""
        try:
            max_files = self.value("ui/max_recent_files", DEFAULT_MAX_RECENT_FILES)
            max_int = int(max_files)
            if max_int <= 0:
                return DEFAULT_MAX_RECENT_FILES
            return max_int
        except (ValueError, TypeError):
            return DEFAULT_MAX_RECENT_FILES
    
    def set_max_recent_files(self, max_files):
        """Set maximum number of recent files to keep"""
        try:
            if max_files > 0:
                self.setValue("ui/max_recent_files", max_files)
                self.sync()
        except Exception:
            pass

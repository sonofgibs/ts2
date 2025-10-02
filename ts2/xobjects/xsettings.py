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

"""Enhanced settings management for TS2."""

import os
from typing import Any, List, Dict, Optional

from Qt import QtCore, Qt

import ts2.utils


class XSettings(QtCore.QSettings):
    """Enhanced settings class with improved error handling and defaults.
    
    This class extends QSettings to provide better management of TS2 settings,
    including network configuration, download preferences, and UI state.
    """
    
    # Default settings
    DEFAULTS = {
        "network/dataServerUrl": "http://localhost:8080/api",
        "network/downloadDirectory": os.path.join(QtCore.QDir.homePath(), "TS2", "simulations"),
        "network/enableAutoUpdate": True,
        "network/connectionTimeout": 30000,  # 30 seconds
        "network/maxConcurrentDownloads": 3,
        "network/verifyChecksums": True,
        "network/cacheSimulationList": True,
        "network/cacheTimeout": 3600,  # 1 hour in seconds
        "ui/showDownloadProgress": True,
        "ui/autoLoadLastSimulation": False,
        "ui/confirmBeforeDownload": True,
        "ui/showNetworkStatus": True,
        "general/language": "en",
        "general/checkUpdates": True,
        "general/maxRecentFiles": 10,
    }
    
    def __init__(self):
        """Initialize XSettings with application organization and name."""
        super().__init__("TS2", "TrainSignallingSimulation")
        self._ensure_defaults()
    
    def _ensure_defaults(self):
        """Ensure all default settings are present."""
        for key, default_value in self.DEFAULTS.items():
            if not self.contains(key):
                self.setValue(key, default_value)
    
    def value(self, key: str, defaultValue: Any = None, type: type = None) -> Any:
        """Get a setting value with proper type conversion and default handling.
        
        Args:
            key: Setting key
            defaultValue: Default value if key doesn't exist
            type: Expected type for type conversion
            
        Returns:
            Setting value or default
        """
        # Use our defaults if no default provided
        if defaultValue is None and key in self.DEFAULTS:
            defaultValue = self.DEFAULTS[key]
        
        # Get value from parent
        val = super().value(key, defaultValue)
        
        # Handle None or empty values
        if val is None or val == "":
            return defaultValue
        
        # Type conversion if requested
        if type is not None:
            try:
                if type == bool:
                    # Special handling for bool
                    if isinstance(val, bool):
                        return val
                    if isinstance(val, str):
                        return val.lower() in ('true', '1', 'yes', 'on')
                    return bool(val)
                else:
                    return type(val)
            except (TypeError, ValueError):
                return defaultValue
        
        return val
    
    def get_recent(self) -> List[str]:
        """Get list of recent files.
        
        Returns:
            List of recent file paths
        """
        s = self.value("recent")
        if s is None or s == "":
            return []
        
        try:
            recent_list = ts2.utils.from_json(s)
            if not isinstance(recent_list, list):
                return []
            
            # Filter out non-existent files
            valid_files = [f for f in recent_list if os.path.exists(f)]
            
            # Limit to max recent files
            max_recent = self.value("general/maxRecentFiles", 10, int)
            return valid_files[:max_recent]
        except Exception:
            return []
    
    def add_recent(self, file_path: str) -> List[str]:
        """Add a file to recent files list.
        
        Args:
            file_path: Path to add to recent files
            
        Returns:
            Updated list of recent files
        """
        if not os.path.exists(file_path):
            return self.get_recent()
        
        lst = self.get_recent()
        if file_path in lst:
            # Already in list, move to front
            lst.remove(file_path)
        
        # Insert at front
        lst.insert(0, file_path)
        
        # Limit list size
        max_recent = self.value("general/maxRecentFiles", 10, int)
        lst = lst[:max_recent]
        
        # Save updated list
        self.setValue("recent", ts2.utils.to_json(lst))
        return lst
    
    def clear_recent(self):
        """Clear the recent files list."""
        self.setValue("recent", "[]")
    
    def save_window(self, window):
        """Save window geometry and state.
        
        Args:
            window: QMainWindow or QWidget to save state for
        """
        if not window or not window.objectName():
            return
        
        try:
            self.setValue(f"window/{window.objectName()}/geometry", window.saveGeometry())
            
            # Save state for QMainWindow
            if hasattr(window, 'saveState'):
                self.setValue(f"window/{window.objectName()}/state", window.saveState())
        except Exception as e:
            QtCore.qWarning(f"Failed to save window state: {str(e)}")
    
    def restore_window(self, window):
        """Restore window geometry and state.
        
        Args:
            window: QMainWindow or QWidget to restore state for
        """
        if not window or not window.objectName():
            return
        
        try:
            # Restore geometry
            geometry = self.value(f"window/{window.objectName()}/geometry")
            if geometry:
                window.restoreGeometry(geometry)
            
            # Restore state for QMainWindow
            if hasattr(window, 'restoreState'):
                state = self.value(f"window/{window.objectName()}/state")
                if state:
                    window.restoreState(state)
        except Exception as e:
            QtCore.qWarning(f"Failed to restore window state: {str(e)}")
    
    def save_splitter(self, window, splitter):
        """Save splitter state.
        
        Args:
            window: Parent window
            splitter: QSplitter to save state for
        """
        if not window or not window.objectName() or not splitter:
            return
        
        try:
            self.setValue(f"window/{window.objectName()}/splitter", splitter.saveState())
        except Exception as e:
            QtCore.qWarning(f"Failed to save splitter state: {str(e)}")
    
    def restore_splitter(self, window, splitter):
        """Restore splitter state.
        
        Args:
            window: Parent window
            splitter: QSplitter to restore state for
        """
        if not window or not window.objectName() or not splitter:
            return
        
        try:
            state = self.value(f"window/{window.objectName()}/splitter")
            if state:
                if hasattr(state, 'toByteArray'):
                    splitter.restoreState(state.toByteArray())
                else:
                    splitter.restoreState(state)
        except Exception as e:
            QtCore.qWarning(f"Failed to restore splitter state: {str(e)}")
    
    def save_tree(self, tree):
        """Save tree view header state.
        
        Args:
            tree: QTreeView to save header state for
        """
        if not tree or not hasattr(tree, '_settings_ki'):
            return
        
        try:
            self.setValue(f"tree/{tree._settings_ki}", tree.header().saveState())
        except Exception as e:
            QtCore.qWarning(f"Failed to save tree state: {str(e)}")
    
    def restore_tree(self, tree):
        """Restore tree view header state.
        
        Args:
            tree: QTreeView to restore header state for
        """
        if not tree or not hasattr(tree, '_settings_ki'):
            return
        
        try:
            state = self.value(f"tree/{tree._settings_ki}")
            if state:
                if hasattr(state, 'toByteArray'):
                    tree.header().restoreState(state.toByteArray())
                else:
                    tree.header().restoreState(state)
        except Exception as e:
            QtCore.qWarning(f"Failed to restore tree state: {str(e)}")
    
    # Network settings helpers
    
    def get_data_server_url(self) -> str:
        """Get the data server URL.
        
        Returns:
            Data server URL
        """
        return self.value("network/dataServerUrl", type=str)
    
    def set_data_server_url(self, url: str):
        """Set the data server URL.
        
        Args:
            url: New data server URL
        """
        self.setValue("network/dataServerUrl", url.rstrip('/'))
    
    def get_download_directory(self) -> str:
        """Get the download directory path.
        
        Returns:
            Download directory path
        """
        return self.value("network/downloadDirectory", type=str)
    
    def set_download_directory(self, path: str):
        """Set the download directory path.
        
        Args:
            path: New download directory path
        """
        self.setValue("network/downloadDirectory", path)
    
    def get_network_settings(self) -> Dict[str, Any]:
        """Get all network-related settings.
        
        Returns:
            Dictionary of network settings
        """
        return {
            "dataServerUrl": self.get_data_server_url(),
            "downloadDirectory": self.get_download_directory(),
            "enableAutoUpdate": self.value("network/enableAutoUpdate", type=bool),
            "connectionTimeout": self.value("network/connectionTimeout", type=int),
            "maxConcurrentDownloads": self.value("network/maxConcurrentDownloads", type=int),
            "verifyChecksums": self.value("network/verifyChecksums", type=bool),
            "cacheSimulationList": self.value("network/cacheSimulationList", type=bool),
            "cacheTimeout": self.value("network/cacheTimeout", type=int),
        }
    
    def set_network_settings(self, settings: Dict[str, Any]):
        """Update network-related settings.
        
        Args:
            settings: Dictionary of network settings to update
        """
        for key, value in settings.items():
            self.setValue(f"network/{key}", value)
    
    def reset_to_defaults(self, prefix: str = None):
        """Reset settings to defaults.
        
        Args:
            prefix: If provided, only reset settings with this prefix
        """
        if prefix:
            # Reset only settings with the given prefix
            for key, value in self.DEFAULTS.items():
                if key.startswith(prefix):
                    self.setValue(key, value)
        else:
            # Reset all settings
            for key, value in self.DEFAULTS.items():
                self.setValue(key, value)
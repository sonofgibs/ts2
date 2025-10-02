# TS2 Remote Simulation Download Feature

## Overview

This document describes the implementation of the remote simulation download feature for TS2 (Train Signalling Simulation). This feature allows users to download simulation files from a remote data server at runtime, eliminating the need to bundle all simulations locally.

## Features

### 1. Network Communication
- Connect to a configurable data server URL
- Fetch list of available simulations in JSON format
- Download selected simulation files
- Save files to local simulations directory
- Configurable connection timeout (default: 30 seconds)

### 2. User Interface
- Download dialog accessible via File menu (Ctrl+D)
- Server URL configuration
- List view of available simulations with name, description, and size
- Real-time download progress bar
- Status messages and error notifications
- Settings dialog for advanced configuration

### 3. Settings Management
- Persistent storage of server URL
- Configurable download directory
- Connection timeout settings
- Auto-check for updates option
- All settings with graceful fallback to defaults

### 4. Error Handling
The implementation handles the following edge cases:
- Server unreachable: Shows user-friendly error message
- Malformed JSON response: Validates and reports format errors
- Connection timeout: Configurable timeout with clear error message
- File already exists: Prevents overwriting existing files
- Insufficient disk space: Checks available space before download
- Corrupted downloads: Basic file integrity verification
- Invalid URLs: Validates URL format before attempting connection

### 5. Backward Compatibility
- Application works normally if server is not configured
- Local simulations always available
- No changes to existing simulation loading logic
- Network feature is completely optional

## Architecture

### Module Structure

```
ts2/
├── network/
│   ├── __init__.py
│   └── downloadmanager.py    # Core networking functionality
├── gui/
│   └── dialogs.py             # Enhanced with download dialogs
├── xobjects/
│   └── xsettings.py           # Extended settings management
└── mainwindow.py              # Integrated download menu action
```

### Key Components

#### 1. DownloadManager (ts2/network/downloadmanager.py)
- **Purpose**: Handles all network communication
- **Key Methods**:
  - `fetch_simulation_list(server_url)`: Retrieves simulation list from server
  - `download_simulation(url, destination_dir, filename)`: Downloads a simulation file
  - `_verify_file_integrity(file_path)`: Validates downloaded files
- **Signals**:
  - `listFetched`: Emitted when simulation list is successfully retrieved
  - `progressChanged`: Emitted during download with progress updates
  - `downloadComplete`: Emitted when download finishes successfully
  - `downloadError`: Emitted on any error with descriptive message

#### 2. XSettings (ts2/xobjects/xsettings.py)
- **Purpose**: Extended settings management with network configuration
- **New Methods**:
  - `get_server_url()` / `set_server_url(url)`: Server URL management
  - `get_download_dir()` / `set_download_dir(directory)`: Download location
  - `get_connection_timeout()` / `set_connection_timeout(timeout)`: Timeout config
  - `get_auto_check_updates()` / `set_auto_check_updates(enabled)`: Auto-update flag
- **Improvements**:
  - All methods include exception handling
  - Automatic fallback to default values
  - Proper type conversion and validation
  - Fixed sync() calls to persist settings

#### 3. DownloadSimulationDialog (ts2/gui/dialogs.py)
- **Purpose**: Main user interface for downloading simulations
- **Features**:
  - Server URL input with refresh button
  - Table view of available simulations
  - Progress bar with status text
  - Download and settings buttons
- **User Flow**:
  1. Enter server URL
  2. Click "Refresh List" to fetch available simulations
  3. Select desired simulation from list
  4. Click "Download Selected" to start download
  5. Monitor progress in real-time
  6. Receive notification on completion or error

#### 4. NetworkSettingsDialog (ts2/gui/dialogs.py)
- **Purpose**: Advanced network configuration interface
- **Settings**:
  - Server URL
  - Download directory with browse button
  - Connection timeout (5-300 seconds)
  - Auto-check for updates checkbox
- **Validation**: All settings validated before saving

## Server API Requirements

### Expected JSON Format

The server must provide a `simulations.json` file at the configured URL with the following structure:

```json
[
    {
        "name": "Liverpool Street Station",
        "description": "Complex station simulation with multiple platforms",
        "url": "http://example.com/simulations/liverpool-st.ts2",
        "filename": "liverpool-st.ts2",
        "size": "125 KB"
    },
    {
        "name": "Drain Junction",
        "description": "Junction scenario with timing challenges",
        "url": "http://example.com/simulations/drain.ts2",
        "filename": "drain.ts2",
        "size": "89 KB"
    }
]
```

### Required Fields
- `name` (string): Display name of the simulation
- `url` (string): Direct download URL for the simulation file
- `description` (string): Brief description (optional)
- `filename` (string): Suggested filename for local storage (optional)
- `size` (string): Human-readable file size (optional)

### Server Requirements
- Must support HTTP GET requests
- Should set appropriate Content-Type header (application/json for list)
- Should set Content-Length header for downloads
- Must be accessible without authentication (or implement custom auth)
- Should support CORS if accessed from different origin

## Usage Guide

### For End Users

#### Setting Up Remote Downloads

1. Launch TS2 application
2. Go to **File → Download Simulations** (or press Ctrl+D)
3. Click **Settings** button
4. Enter the server URL (e.g., `http://example.com/simulations`)
5. Optionally configure:
   - Download directory (default: `data/`)
   - Connection timeout (default: 30 seconds)
   - Auto-check for updates on startup
6. Click **OK** to save settings

#### Downloading a Simulation

1. Open the Download Simulations dialog (File → Download Simulations)
2. The server URL from settings is pre-filled
3. Click **Refresh List** to fetch available simulations
4. Browse the list and select a simulation
5. Click **Download Selected**
6. Monitor the progress bar
7. When complete, the file is saved to the configured directory
8. Close the dialog and open the simulation normally (File → Open)

### For Server Administrators

#### Setting Up a Simulation Server

1. Create a web-accessible directory
2. Place simulation files (.ts2, .tsg, .json) in the directory
3. Create a `simulations.json` file listing all available simulations
4. Ensure the web server serves JSON with correct Content-Type
5. Test accessibility with curl or browser
6. Provide the server URL to users

#### Example Apache Configuration

```apache
<Directory /var/www/ts2-simulations>
    Options +Indexes
    AddType application/json .json
    Header set Access-Control-Allow-Origin "*"
</Directory>
```

#### Example Nginx Configuration

```nginx
location /ts2-simulations/ {
    add_header Content-Type application/json;
    add_header Access-Control-Allow-Origin *;
    autoindex on;
}
```

## Error Messages Reference

| Error Message | Cause | Solution |
|--------------|-------|----------|
| "Server URL is empty" | No URL configured | Enter a valid server URL |
| "HTTP Error 404: Not Found" | Server or file doesn't exist | Verify server URL and file availability |
| "Connection timeout: server did not respond" | Server is slow or unreachable | Check internet connection; increase timeout |
| "Invalid JSON response" | Server returned non-JSON data | Verify server configuration |
| "Invalid content type: expected JSON" | Wrong Content-Type header | Server must set Content-Type correctly |
| "File already exists" | Simulation already downloaded | Delete existing file or rename |
| "Insufficient disk space" | Not enough space on disk | Free up disk space |
| "Downloaded file is corrupted or invalid" | File integrity check failed | Retry download; check server |
| "Destination directory is not writable" | Permission issue | Check directory permissions |

## Code Quality and Standards

### PEP8 Compliance
- All code follows PEP8 style guidelines
- Line length limited to 79 characters where practical
- Proper indentation (4 spaces)
- Consistent naming conventions (snake_case for functions/variables)

### Documentation
- All classes and methods include docstrings
- Complex logic includes inline comments
- Assumptions clearly documented
- Edge cases explained in comments

### Error Handling
- Try-except blocks around all network operations
- All exceptions properly caught and handled
- User-friendly error messages
- No silent failures
- Temporary files cleaned up on errors

### Security Considerations
- No credentials stored in code
- URL validation before connections
- File path validation to prevent directory traversal
- Temporary files use secure naming
- Downloaded files verified before moving to final location

## Testing Recommendations

### Unit Tests
```python
# Test server URL validation
test_empty_url()
test_invalid_url_format()
test_valid_url()

# Test download functionality
test_download_success()
test_download_timeout()
test_download_corrupted()
test_insufficient_space()

# Test settings persistence
test_save_and_load_settings()
test_default_values()
test_invalid_values()
```

### Integration Tests
- Test with real HTTP server
- Test with mock JSON responses
- Test network failures
- Test UI interactions
- Test settings dialog

### Manual Testing Checklist
- [ ] Download dialog opens correctly
- [ ] Server URL can be configured
- [ ] Refresh list fetches simulations
- [ ] Progress bar updates during download
- [ ] Download completes successfully
- [ ] Error messages display correctly
- [ ] Settings persist after restart
- [ ] Downloaded files can be opened
- [ ] App works without network connection
- [ ] App works with invalid server URL

## Known Limitations

1. **Authentication**: No built-in authentication support. Server must be publicly accessible or behind separate auth layer.

2. **Resume Downloads**: Interrupted downloads cannot be resumed. User must restart download.

3. **Bandwidth Limiting**: No bandwidth throttling. Downloads use full available bandwidth.

4. **Concurrent Downloads**: Only one download at a time supported.

5. **Version Checking**: No automatic version compatibility checking. Users may download incompatible simulations.

6. **Checksums**: Basic integrity checking only. No MD5/SHA verification against server checksums.

## Future Enhancements

- [ ] Support for authenticated servers
- [ ] Resume interrupted downloads
- [ ] Concurrent downloads
- [ ] Download queue management
- [ ] Automatic simulation updates
- [ ] Checksum verification (MD5/SHA256)
- [ ] Simulation preview/screenshots
- [ ] User ratings and reviews
- [ ] Search and filter functionality
- [ ] Category/tag-based organization
- [ ] Bandwidth limiting options
- [ ] Download history

## Troubleshooting

### Common Issues

**Problem**: "Connection timeout" error
**Solution**: 
- Check internet connection
- Verify server URL is correct
- Increase timeout in settings
- Check firewall/proxy settings

**Problem**: Downloaded simulations don't appear in file list
**Solution**:
- Check download directory setting
- Ensure directory exists and is readable
- Restart application to refresh file list

**Problem**: "File already exists" error
**Solution**:
- Delete or rename existing file
- Download to different directory
- Check if previous download was successful

## Conclusion

This implementation provides a robust, user-friendly solution for downloading simulations from remote servers. The modular architecture ensures easy maintenance and future enhancements, while comprehensive error handling ensures a smooth user experience even when network issues occur.

The backward compatibility guarantees that existing functionality remains unaffected, making this a safe addition to the TS2 application.

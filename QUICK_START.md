# TS2 Remote Download Feature - Quick Start Guide

## What's New?

TS2 can now download simulation files from a remote server at runtime! No more manual downloads or bundled files.

## For End Users

### How to Use

1. **Launch TS2**
   - Start the application normally

2. **Open Download Dialog**
   - Go to **File → Download Simulations** or press **Ctrl+D**

3. **Configure Server** (first time only)
   - Click **Settings** button
   - Enter your server URL (e.g., `http://simulations.ts2.com`)
   - Click **OK**

4. **Download Simulations**
   - Click **Refresh List** to see available simulations
   - Select a simulation from the list
   - Click **Download Selected**
   - Wait for download to complete
   - File is saved to your `data/` directory

5. **Open Downloaded Simulation**
   - Use **File → Open** as normal
   - Downloaded simulations appear alongside local ones

### Troubleshooting

**Problem:** "Connection timeout" error  
**Solution:** Check internet connection, verify server URL, increase timeout in settings

**Problem:** No simulations appear in list  
**Solution:** Verify server URL is correct, click Refresh List again

**Problem:** Can't download (button disabled)  
**Solution:** Select a simulation from the list first

## For Server Administrators

### Quick Server Setup

1. **Create a directory for simulations**
   ```bash
   mkdir ts2-simulations
   cd ts2-simulations
   ```

2. **Add your .ts2 files**
   ```bash
   cp /path/to/*.ts2 .
   ```

3. **Create simulations.json**
   ```json
   [
       {
           "name": "My Simulation",
           "description": "A great simulation",
           "url": "http://your-server.com/my-sim.ts2",
           "filename": "my-sim.ts2",
           "size": "100 KB"
       }
   ]
   ```

4. **Start test server** (included)
   ```bash
   python test_server.py 8080
   ```

5. **Share URL with users**
   ```
   http://your-server.com:8080
   ```

### Production Server

For production, use Apache or Nginx (see REMOTE_DOWNLOAD_FEATURE.md for config examples).

## For Developers

### Installation

1. **Backup original files**
   ```bash
   cp ts2/mainwindow.py ts2/mainwindow.py.backup
   cp ts2/gui/dialogs.py ts2/gui/dialogs.py.backup
   cp ts2/xobjects/xsettings.py ts2/xobjects/xsettings.py.backup
   ```

2. **Copy updated files**
   ```bash
   cp -r ts2-updated/ts2/* your-ts2/ts2/
   ```

3. **Test**
   ```bash
   python start-ts2.py
   ```

### Running Tests

```bash
python test_download_feature.py
```

## File Structure

```
ts2-updated/
├── ts2/
│   ├── network/              # NEW: Network module
│   │   ├── __init__.py
│   │   └── downloadmanager.py
│   ├── gui/
│   │   └── dialogs.py        # MODIFIED: Added download dialogs
│   ├── xobjects/
│   │   └── xsettings.py      # MODIFIED: Fixed and extended
│   └── mainwindow.py         # MODIFIED: Added download menu
├── REMOTE_DOWNLOAD_FEATURE.md  # Full documentation
├── IMPLEMENTATION_README.md     # Implementation details
├── QUICK_START.md              # This file
├── sample_simulations.json     # Example server response
├── test_server.py              # Test server script
└── test_download_feature.py    # Unit tests
```

## Key Features

✓ Download simulations from remote server  
✓ Real-time progress tracking  
✓ Configurable server URL  
✓ Comprehensive error handling  
✓ Works offline (falls back to local files)  
✓ No new dependencies required  
✓ Fully backward compatible  

## Settings

All settings saved automatically:
- **Server URL**: Where to fetch simulations from
- **Download Directory**: Where to save files (default: `data/`)
- **Connection Timeout**: How long to wait (default: 30 seconds)
- **Auto-check Updates**: Check for new simulations on startup

## Default Values

```python
Server URL: (empty - must be configured)
Download Directory: data/
Connection Timeout: 30 seconds
Auto-check Updates: False
```

## API Format

Server must provide `simulations.json`:

```json
[
    {
        "name": "Simulation Name",
        "description": "Description text",
        "url": "http://server.com/file.ts2",
        "filename": "file.ts2",
        "size": "125 KB"
    }
]
```

## Support

For issues, questions, or contributions:
1. Check REMOTE_DOWNLOAD_FEATURE.md for detailed documentation
2. Check IMPLEMENTATION_README.md for technical details
3. Run test_download_feature.py to verify installation

## License

GNU General Public License v2.0 (same as TS2)

---

**Ready to use!** Just launch TS2 and try File → Download Simulations.

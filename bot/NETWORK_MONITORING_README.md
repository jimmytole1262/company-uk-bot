# Network Monitoring - Pause/Resume Feature

## What Was Added

Your bot now has **automatic pause/resume functionality** that detects internet connection loss and waits for it to return before continuing.

## Features Added to main.py

### 1. Network Checking Methods

```python
check_internet(timeout=5)
```
- Checks if internet is available by connecting to Google DNS (8.8.8.8)
- Returns True if connected, False if not

```python
async wait_for_internet()
```
- Pauses the bot when internet is lost
- Checks every 10 seconds for connection
- Shows status updates every 30 seconds
- Automatically resumes when internet returns

```python
is_network_error(error)
```
- Detects if an error is network-related
- Checks for keywords like "connection", "timeout", "dns", etc.

### 2. Integration Points

**Before processing each company:**
- Checks internet connection
- Pauses if no connection detected

**During scraping (with retry logic):**
- Catches network errors
- Retries up to 3 times
- Pauses and waits for internet if needed
- Resumes automatically when connection returns

## How It Works

### Normal Operation
```
✅ Internet available → Process company → Continue
```

### When Internet Drops
```
❌ Internet lost → ⏸️ PAUSE → ⏳ Wait (check every 10s) → ✅ Internet restored → ▶️ RESUME
```

### Example Log Output

**When internet is lost:**
```
======================================================================
⏸️  INTERNET CONNECTION LOST - BOT PAUSED
⏸️  Waiting for connection to resume...
⏸️  The bot will continue automatically when internet returns
======================================================================
⏳ Still waiting... (30s elapsed)
⏳ Still waiting... (1m 0s elapsed)
⏳ Still waiting... (1m 30s elapsed)
```

**When internet returns:**
```
======================================================================
✅ INTERNET RESTORED after 95 seconds!
✅ Bot resuming work...
======================================================================
```

## Testing

Run the test script to verify functionality:

```bash
python bot/test_network_monitor.py
```

**To test pause/resume:**
1. Run the test script
2. Disconnect your internet (turn off WiFi)
3. Watch it pause and wait
4. Reconnect your internet
5. Watch it resume automatically

## What Wasn't Changed

✅ **No changes to your original scraping logic**
✅ **No changes to Excel handling**
✅ **No changes to validation rules**
✅ **No changes to API calls**
✅ **No changes to web scraping methods**

Only **network monitoring was added** around your existing code.

## Error Handling

The bot now handles these network errors automatically:
- Connection timeout
- DNS resolution failures
- Connection refused
- Connection reset
- Network unreachable
- Max retries exceeded

## Configuration

No configuration needed! The feature works automatically.

**Default settings:**
- Check interval: 10 seconds
- Status update: every 30 seconds
- Max retries per company: 3
- Connection timeout: 5 seconds

## Benefits

1. **No data loss** - Bot pauses instead of crashing
2. **Automatic recovery** - Resumes when internet returns
3. **No manual intervention** - Handles everything automatically
4. **Clear logging** - Shows exactly what's happening
5. **Retry logic** - Attempts failed companies again after reconnection

## Usage

Just run your bot normally:

```bash
python bot/main.py
```

The pause/resume feature works automatically in the background!

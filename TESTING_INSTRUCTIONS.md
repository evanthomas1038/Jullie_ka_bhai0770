# Testing Instructions - Caption Fix

## Step 1: Run Debug Test First

```bash
python test_caption_debug.py
```

**What this does:**
- Creates 1 test post with detailed logging
- Takes screenshots at every step
- Pauses before clicking Share so you can verify
- Saves everything to `logs/` folder

**What to check:**
1. Watch the console output - it will show each step
2. When it pauses, check the browser window - is the caption visible?
3. Check `logs/` folder for screenshots
4. Press Enter to continue and let it click Share
5. Go to Instagram profile and check if caption is on the post

## Step 2: If Test Passes, Run Full Automation

```bash
python main.py
```

**What this does:**
- Processes all emails in `data/emails.txt`
- Creates 10 posts per account
- Automatically verifies caption before each Share
- Saves screenshots for any issues

## Step 3: Monitor the Process

Watch for these console messages:

### ✅ Good Signs:
```
[*] Finished typing all XXX characters.
[*] ✓ Caption verified: XXX characters present and saved!
[*] ✓ Pre-share verification passed: XXX characters present
[*] Clicked the PUBLISH Share button!
[*] Post X/10 shared successfully!
```

### ❌ Warning Signs:
```
[!] WARNING: Caption appears too short!
[!] CRITICAL: Caption disappeared or is too short!
[!] Could not verify caption
```

If you see warnings, the script will pause and ask you to manually add the caption.

## Step 4: Verify Results

After automation completes:

1. **Check logs folder:**
   ```
   logs/after_caption_post_1.png
   logs/after_caption_post_2.png
   ...
   ```
   Each screenshot should show the caption in the text field.

2. **Check Instagram profile:**
   - Open the account in a browser
   - Go to profile
   - Click on each post
   - Verify caption is present

## Troubleshooting

### If caption is visible in screenshot but not on Instagram:

**Possible causes:**
1. Instagram rate limiting (posting too fast)
2. Account flagged for automation
3. Network issues during save

**Solutions:**
1. Increase delay between posts (currently 15-25s)
2. Use a different account
3. Run with fewer posts (modify `total_posts = 10` to `total_posts = 3`)

### If caption disappears from field before Share:

**Possible causes:**
1. Instagram's React state not updating
2. Focus loss happening too early
3. Backend sync not completing

**Solutions:**
1. Increase wait times in code
2. Run debug test to see exact step where it fails
3. Check console for JavaScript errors

### If Share button clicks wrong button:

**Possible causes:**
1. Multiple Share buttons on page
2. Position detection failing

**Solutions:**
1. Check `logs/before_share_post_X.png`
2. Script will show button positions in console
3. Manual intervention prompt will appear

## Expected Timing

Per post:
- Upload image: ~5s
- Crop/Filters: ~6s
- Type caption: ~10-15s (depends on caption length)
- Verify and save: ~10s
- Click Share: ~5s
- Wait for confirmation: ~5s
- **Total: ~40-45 seconds per post**

For 10 posts: ~7-8 minutes per account

## Success Criteria

✅ All 10 posts created
✅ All posts have captions
✅ No manual intervention needed
✅ No errors in console
✅ Screenshots show captions in all posts

## If All Else Fails

1. Check `CAPTION_FIX_EXPLAINED.md` for technical details
2. Run with `total_posts = 1` to test single post
3. Manually verify each step in browser
4. Check Instagram's web console (F12) for errors
5. Try a different browser/account

## Contact/Debug Info

If caption still doesn't save after all fixes:

1. Save all screenshots from `logs/`
2. Copy console output
3. Note which step fails (typing, blur, save, share)
4. Check if it's consistent or random
5. Test with a brand new Instagram account

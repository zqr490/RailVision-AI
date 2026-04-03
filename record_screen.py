"""
Record a full demo of the ForeignGuard system using Playwright.
Navigates all pages, interacts with elements, and saves as video.
"""
import os
import time

CHROME = '/root/.cache/ms-playwright/chromium-1208/chrome-linux64/chrome'
BASE_URL = 'http://localhost:8890'
OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))


def record():
    from playwright.sync_api import sync_playwright

    video_path = os.path.join(OUTPUT_DIR, 'demo_recording')
    os.makedirs(video_path, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            executable_path=CHROME,
            args=['--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage']
        )
        context = browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            record_video_dir=video_path,
            record_video_size={'width': 1920, 'height': 1080},
        )
        page = context.new_page()

        print("1. Dashboard...")
        page.goto(f'{BASE_URL}/#/dashboard', wait_until='networkidle', timeout=20000)
        page.wait_for_timeout(4000)
        page.screenshot(path=os.path.join(OUTPUT_DIR, 'screen_01_dashboard.png'))

        # Hover over map
        print("   - Hovering map...")
        page.mouse.move(350, 350)
        page.wait_for_timeout(1000)
        page.mouse.move(400, 300)
        page.wait_for_timeout(1000)
        page.mouse.move(320, 400)
        page.wait_for_timeout(1500)

        # Hover stat cards
        print("   - Hovering stats...")
        for x in [200, 380, 560, 740, 920]:
            page.mouse.move(x, 135)
            page.wait_for_timeout(600)

        page.wait_for_timeout(1000)

        print("2. Video Detection page...")
        page.click('text=视频检测')
        page.wait_for_timeout(3000)
        page.screenshot(path=os.path.join(OUTPUT_DIR, 'screen_02_monitor.png'))

        # Select a video
        print("   - Selecting video...")
        video_items = page.query_selector_all('.el-icon--video-play, [class*="VideoPlay"]')
        if not video_items:
            # Click on video list items
            items = page.query_selector_all('text=.mp4')
            if items:
                items[0].click()
                page.wait_for_timeout(2000)
                page.screenshot(path=os.path.join(OUTPUT_DIR, 'screen_03_video_selected.png'))

        page.wait_for_timeout(2000)

        print("3. Alerts page...")
        page.click('text=警报中心')
        page.wait_for_timeout(3000)
        page.screenshot(path=os.path.join(OUTPUT_DIR, 'screen_04_alerts.png'))

        print("4. Settings page...")
        page.click('text=系统设置')
        page.wait_for_timeout(3000)
        page.screenshot(path=os.path.join(OUTPUT_DIR, 'screen_05_settings.png'))

        # Go back to dashboard for final shot
        print("5. Back to Dashboard...")
        page.click('text=仪表盘')
        page.wait_for_timeout(3000)

        # Interact with time range
        btns = page.query_selector_all('.el-radio-button')
        for btn in btns:
            btn.click()
            page.wait_for_timeout(800)

        page.wait_for_timeout(2000)
        page.screenshot(path=os.path.join(OUTPUT_DIR, 'screen_06_final.png'))

        print("Closing browser...")
        context.close()
        browser.close()

    # Find the recorded video
    videos = [f for f in os.listdir(video_path) if f.endswith('.webm')]
    if videos:
        src = os.path.join(video_path, videos[0])
        dst = os.path.join(OUTPUT_DIR, 'demo_screen_recording.webm')
        os.rename(src, dst)
        size_mb = os.path.getsize(dst) / 1024 / 1024

        # Convert to mp4 for wider compatibility
        mp4_dst = os.path.join(OUTPUT_DIR, 'demo_screen_recording.mp4')
        os.system(f'ffmpeg -y -i "{dst}" -c:v libx264 -preset fast -crf 23 -pix_fmt yuv420p "{mp4_dst}" 2>/dev/null')

        if os.path.exists(mp4_dst):
            mp4_size = os.path.getsize(mp4_dst) / 1024 / 1024
            print(f"\n=== Recording Complete ===")
            print(f"WebM: {dst} ({size_mb:.1f} MB)")
            print(f"MP4:  {mp4_dst} ({mp4_size:.1f} MB)")
        else:
            print(f"\nWebM saved: {dst} ({size_mb:.1f} MB)")
    else:
        print("No video recorded")

    # Clean up temp dir
    import shutil
    shutil.rmtree(video_path, ignore_errors=True)

    print("\nScreenshots saved:")
    for f in sorted(os.listdir(OUTPUT_DIR)):
        if f.startswith('screen_') and f.endswith('.png'):
            print(f"  {f}")


if __name__ == '__main__':
    record()

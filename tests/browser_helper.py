"""Launch Playwright Chromium using its managed browser or a system Chromium fallback."""
import os, shutil

def launch_chromium(playwright, **kwargs):
    executable = os.environ.get('CHROMIUM_EXECUTABLE')
    if not executable:
        executable = shutil.which('chromium') or shutil.which('chromium-browser') or shutil.which('google-chrome')
    if executable:
        kwargs.setdefault('args', ['--no-sandbox', '--disable-dev-shm-usage'])
        return playwright.chromium.launch(executable_path=executable, **kwargs)
    return playwright.chromium.launch(**kwargs)

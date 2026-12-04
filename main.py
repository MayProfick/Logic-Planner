import os
import sys
import webview

def get_resource_path(relative_path):
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

if __name__ == '__main__':
    html_file = get_resource_path("index.html")
    icon_file = get_resource_path("icon.ico")
    
    webview.create_window('Logic Planner', url=html_file, width=1920, height=1080)
    webview.start(icon=icon_file)

"""Capture d'une page HTML locale avec Edge sans interface. shot(html, png, w, h, scale)."""
import os, subprocess, pathlib
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
def shot(html, png, w, h, scale=2):
    html, png = os.path.abspath(html), os.path.abspath(png)
    if os.path.exists(png): os.remove(png)
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--force-device-scale-factor={scale}",
                    f"--window-size={w},{h}", f"--screenshot={png}", pathlib.Path(html).as_uri()],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    assert os.path.exists(png), png
if __name__ == "__main__":
    import sys; shot(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]) if len(sys.argv) > 5 else 2)

"""Make the 2D copy of the theme: ../neuraldsp-jp-theme-2d (+ .zip).
It is the main theme with Theme settings → 3D models → Homepage hero set to "2D photos" (config/settings_data.json),
so both stay in sync: edit the main theme / apply_theme_extras.py, then re-run this. To go back to 3D later, upload the
main theme, or switch the setting in the theme editor.
Usage: python3 tools/make_2d_theme.py"""
import json, shutil, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
src, dst = ROOT / 'neuraldsp-jp-theme', ROOT / 'neuraldsp-jp-theme-2d'
if dst.exists(): shutil.rmtree(dst)
shutil.copytree(src, dst, ignore=shutil.ignore_patterns('.DS_Store'))
sd = dst / 'config/settings_data.json'; d = json.loads(sd.read_text())
cur = d.get('current', 'Default')
if isinstance(cur, str): d.setdefault('presets', {}).setdefault(cur, {})['hero_mode'] = '2d'
else: cur['hero_mode'] = '2d'
sd.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
z = ROOT / 'neuraldsp-jp-theme-2d.zip'; z.unlink(missing_ok=True)
subprocess.run(['zip', '-qr', str(z), '.', '-x', '*.DS_Store'], cwd=dst, check=True)
print('2D theme:', dst, '+', z.name)

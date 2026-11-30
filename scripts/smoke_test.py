import json
import os
import sys
import tempfile
import traceback

lang = sys.argv[1] if len(sys.argv) > 1 else "en"
os.environ["APPDATA"] = tempfile.mkdtemp()
cfg_dir = os.path.join(os.environ["APPDATA"], "Kolorsync")
os.makedirs(cfg_dir)
with open(os.path.join(cfg_dir, "config.json"), "w", encoding="utf-8") as f:
    json.dump({"language": lang, "profiles": {"cs2.exe": {"name": "CS2"}}}, f)

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import Kolorsync as K

errors = []


def report(self, *exc):
    traceback.print_exception(*exc)
    errors.append(exc)


K.App.report_callback_exception = report
assert K.LANG == lang, (K.LANG, lang)

app = K.App()
app.update()
for exe in (K.DESKTOP, "cs2.exe"):
    app.load_profile(exe)
    app.update()
for name in K.PRESETS:
    app.apply_preset(name)
app.set_dirty(False)
app.tick()
app.open_add_dialog()
app.update()
app.open_scan_dialog()
app.update()
app.draw_preview()
app.after(3000, lambda: (app.cleanup(), app.destroy()))
app.mainloop()

if errors:
    sys.exit(f"smoke test failed ({lang}): {len(errors)} error(s)")
print(f"smoke test ok ({lang})")

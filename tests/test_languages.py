import contextlib
import io
import json
import unittest
from unittest.mock import patch

import gpu_cli
import gpu_desktop
import gpu_inspector
from desktop_languages import LANGUAGES, TEXT


class LanguageTests(unittest.TestCase):
    def test_language_list_does_not_read_hardware(self):
        output=io.StringIO()
        with contextlib.redirect_stdout(output),patch.object(gpu_cli,"engine_main") as engine:
            self.assertEqual(gpu_cli.main(["--languages"]),0)
        engine.assert_not_called()
        for name in ("English","Italiano","繁體中文"):
            self.assertIn(name,output.getvalue())

    def test_direct_language_choice_works_without_a_tty(self):
        output=io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(gpu_cli.main(["--demo","--summary","--language","zh-Hant","--plain"]),0)
        self.assertIn("已啟用 CUDA 核心: 6,144",output.getvalue())
        self.assertIn("+4.17%",output.getvalue())

    def test_interactive_selector_chooses_italian_and_defaults_to_english(self):
        for choice,expected in [("2","Core CUDA accesi"),("","Enabled CUDA cores")]:
            with self.subTest(choice=choice):
                output=io.StringIO()
                with contextlib.redirect_stdout(output),contextlib.redirect_stderr(io.StringIO()),patch("sys.stdin.isatty",return_value=True),patch("builtins.input",return_value=choice):
                    self.assertEqual(gpu_cli.main(["-language","--demo","--summary","--plain"]),0)
                self.assertIn(expected,output.getvalue())

    def test_interactive_selector_refuses_pipes_without_hanging(self):
        with patch("sys.stdin.isatty",return_value=False),contextlib.redirect_stderr(io.StringIO()),patch.object(gpu_cli,"engine_main") as engine:
            self.assertEqual(gpu_cli.main(["-language"]),1)
        engine.assert_not_called()

    def test_interactive_menu_keeps_json_output_clean(self):
        output=io.StringIO()
        with contextlib.redirect_stdout(output),contextlib.redirect_stderr(io.StringIO()),patch("sys.stdin.isatty",return_value=True),patch("builtins.input",return_value="3"):
            self.assertEqual(gpu_cli.main(["-language","--demo","--json"]),0)
        self.assertEqual(json.loads(output.getvalue())["configuration"]["cuda_cores"]["active"],6144)

    def test_desktop_accepts_every_report_language(self):
        for language, label in LANGUAGES:
            with self.subTest(language=language),patch.object(gpu_desktop,"run_gui",return_value=0) as gui:
                self.assertEqual(gpu_desktop.main(["--lang",language]),0)
                gui.assert_called_once_with(language)

    def test_desktop_translations_have_all_keys_and_format_parameters(self):
        import string
        for language, entries in TEXT.items():
            self.assertEqual(set(entries),set(TEXT["en"]),language)
            for key, value in entries.items():
                fields=lambda text: {field for _,field,_,_ in string.Formatter().parse(text) if field}
                self.assertEqual(fields(value),fields(TEXT["en"][key]),(language,key))

    def test_desktop_selector_changes_window_and_report_before_generation(self):
        import os
        if os.name != "nt" and not os.environ.get("DISPLAY"):
            self.skipTest("Tk desktop integration needs a display")
        import tkinter as tk
        from tkinter import ttk
        from pathlib import Path
        from unittest.mock import Mock
        observation=gpu_inspector.Observation(index=0,name="NVIDIA GeForce RTX 5070",active_sms=48,
            active_cuda_cores=6144,pci_device_id=0x2F04,compute_capability="12.0")
        original_mainloop=tk.Tk.mainloop
        for index,(language,label) in enumerate(LANGUAGES):
            errors=[]
            output=[]
            def mainloop(root):
                def check():
                    try:
                        widgets=[]
                        def descend(widget):
                            widgets.append(widget)
                            for child in widget.winfo_children(): descend(child)
                        descend(root)
                        selector=next(w for w in widgets if isinstance(w,ttk.Combobox) and label in w.cget("values"))
                        selector.current(index)
                        selector.event_generate("<<ComboboxSelected>>")
                        root.update_idletasks()
                        button=next(w for w in widgets if isinstance(w,ttk.Button))
                        self.assertEqual(button.cget("text"),TEXT[language]["save"])
                        self.assertEqual(str(button.cget("state")),"normal")
                        button.invoke()
                        self.assertEqual(len(output),1)
                        self.assertIn(f'<html lang="{language}">',output[0])
                        import re
                        payload=re.search(r'<script id="report-data" type="application/json">(.*?)</script>',output[0],re.S)
                        self.assertEqual(json.loads(payload[1])["configuration"]["cuda_cores"]["active"],6144)
                    except BaseException as error:
                        errors.append(error)
                    finally:
                        root.quit()
                root.after(200,check)
                original_mainloop(root)
                for identifier in root.tk.call("after","info"):
                    root.after_cancel(identifier)
                root.destroy()
            def thread(*args,**kwargs):
                return Mock(start=kwargs["target"])
            def write(report,path,language,**kwargs):
                output.append(gpu_inspector.render_html(report,language))
                return path
            with self.subTest(language=language),patch.object(tk.Tk,"mainloop",mainloop), \
                 patch.object(gpu_inspector,"collect_observations",return_value=[observation]), \
                 patch.object(gpu_inspector.threading,"Thread",side_effect=thread), \
                 patch("tkinter.filedialog.asksaveasfilename",return_value=str(Path.cwd()/"test-report.html")), \
                 patch.object(gpu_inspector,"write_report",side_effect=write), \
                 patch.object(gpu_inspector.webbrowser,"open"):
                gpu_inspector.run_gui("en")
                if errors: raise errors[0]


if __name__=="__main__":
    unittest.main()

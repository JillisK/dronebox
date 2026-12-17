import gi

from UI import sensor_data

gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402


class MainWindow(Gtk.ApplicationWindow):
    def __init__(self, latest, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.latest = latest
        self.fullscreen()
        self.text = "N/A"

        #available sample types to cycle through when clicked let me know if i need to add more
        self.sample_types = ["Blood", "Plasma", "Urine", "Saliva", "Tissue"]
        self.sample_type_text = "Blood"

        self.stack = Gtk.Stack()
        self.set_child(self.stack)

        css = Gtk.CssProvider()
        css.load_from_data(b"""
            window { background: #050709; color: #00ffff; }
            .box { background: #0b0f12; border: 1px solid #00ffff; border-radius: 0px; padding: 12px; }
            button { background: #0b0f12; color: #00ffff; border: 1px solid #00ffff; border-radius: 0px; font-size: 16px; font-weight: bold; }
            button:hover, button:active, button:checked { background: #0b0f12; color: #00ffff; }
            label { color: #00ffff; font-size: 16px; }
            .title { font-size: 20px; font-weight: bold; }
            .warning-box { color: #ff3366; border: 1px solid #ff3366; background-color: rgba(255, 51, 102, 0.1); }
        """)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        # main page
        # the top status bar
        m_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=15, valign=Gtk.Align.CENTER, halign=Gtk.Align.CENTER)

        status = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5, halign=Gtk.Align.CENTER)
        status.add_css_class("box")
        #some initial values for testing in case data file is missing
        self.lbl_batt = Gtk.Label(label="Batt: 90%")
        self.lbl_temp = Gtk.Label(label="Temp: 8°C")
        self.lbl_spill = Gtk.Label(label="Spillage: None")

        #sample type button
        self.btn_type = Gtk.Button(label=f"Sample Type: {self.sample_type_text}", width_request=120)
        self.btn_type.connect("clicked", self.on_sample_type_clicked)

        status.append(self.lbl_batt)
        status.append(self.lbl_temp)
        status.append(self.lbl_spill)
        status.append(self.btn_type)

        m_box.append(status)

        # the id part
        id_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, halign=Gtk.Align.CENTER)
        id_box.add_css_class("box")
        self.main_lbl = Gtk.Label(label=f"Sample ID: {self.text}", margin_top=12, margin_bottom=12)
        self.main_lbl.add_css_class("title")
        id_box.append(self.main_lbl)
        m_box.append(id_box)

        # edit button
        btn_edit = Gtk.Button(label="Edit Sample ID", width_request=240, height_request=48, halign=Gtk.Align.CENTER)
        btn_edit.connect("clicked", lambda w: self.stack.set_visible_child_name("keypad"))
        m_box.append(btn_edit)

        # exit button
        btn_exit = Gtk.Button(label="Exit App", width_request=240, height_request=48, halign=Gtk.Align.CENTER)
        btn_exit.connect("clicked", lambda w: self.close())
        m_box.append(btn_exit)

        self.stack.add_named(m_box, "main")

        # keypad
        k_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=15, valign=Gtk.Align.CENTER, halign=Gtk.Align.CENTER)

        k_id_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, halign=Gtk.Align.CENTER)
        k_id_box.add_css_class("box")
        self.edit_lbl = Gtk.Label(label=f"Sample ID: {self.text}", margin_top=12, margin_bottom=12)
        self.edit_lbl.add_css_class("title")
        k_id_box.append(self.edit_lbl)
        k_box.append(k_id_box)

        grid = Gtk.Grid(row_spacing=8, column_spacing=8, halign=Gtk.Align.CENTER)
        buttons = [
            ("Delete", 0, 0), ("0", 1, 0), ("Done", 2, 0),
            ("1", 0, 1), ("2", 1, 1), ("3", 2, 1),
            ("4", 0, 2), ("5", 1, 2), ("6", 2, 2),
            ("7", 0, 3), ("8", 1, 3), ("9", 2, 3)
        ]
        for text, c, r in buttons:
            b = Gtk.Button(label=text, width_request=95, height_request=42)
            b.connect("clicked", self.on_keypad_click, text)
            grid.attach(b, c, r, 1, 1)
        k_box.append(grid)

        self.stack.add_named(k_box, "keypad")

        # load file on startup and refresh every 30 seconds and update log every minute
        self.load_from_latest()
        self.save_to_latest()
        GLib.timeout_add_seconds(2, self.periodic_reload)
        GLib.timeout_add_seconds(60, self.periodic_log_snapshot)

    def load_from_latest(self):
        data = self.latest.snapshot()
        sensors = data.get("sensors", {})
        sample = data.get("sample", {})

        # update status labels
        batt = sensors.get("battery_percent", sensors.get("battery"))
        if batt is not None:
            self.lbl_batt.set_text(f"Batt: {batt}%")

        temp = sensors.get("temperature_c", sensors.get("temperature"))
        if temp is not None:
            self.lbl_temp.set_text(f"Temp: {temp}°C")

        #cool spillage warning
        spill = sensors.get("spillage_detected", sensors.get("spillage"))
        if spill is not None:
            if spill in (True, 1, "1", "true", "True"):
                self.lbl_spill.set_text("Spillage: Yes")
                self.lbl_spill.add_css_class("warning-box")
            else:
                self.lbl_spill.set_text("Spillage: None")
                self.lbl_spill.remove_css_class("warning-box")

        if "sample_type" in sample:
            self.sample_type_text = str(sample["sample_type"])
            self.btn_type.set_label(f"Sample Type: {self.sample_type_text}")

        # only update sample ID from file if you are on the main screen
        if "sample_id" in sample and self.stack.get_visible_child_name() == "main":
            self.text = str(sample["sample_id"])
            self.main_lbl.set_text(f"Sample ID: {self.text}")
            self.edit_lbl.set_text(f"Sample ID: {self.text}")

    def periodic_reload(self):
        self.load_from_latest()
        return True # keep the timer looping

    def periodic_log_snapshot(self):
        sensor_data.log_snapshot(self.latest.snapshot())
        return True # keep the timer looping

    def save_to_latest(self):
        self.latest.update("sample", sample_id=self.text, sample_type=self.sample_type_text)

    def on_sample_type_clicked(self, btn):
        current_idx = self.sample_types.index(self.sample_type_text) if self.sample_type_text in self.sample_types else 0
        next_idx = (current_idx + 1) % len(self.sample_types)
        self.sample_type_text = self.sample_types[next_idx]

        self.btn_type.set_label(f"Sample Type: {self.sample_type_text}")
        self.save_to_latest()

    def on_keypad_click(self, btn, val):
        if val == "Done":
            self.main_lbl.set_text(f"Sample ID: {self.text}")
            self.save_to_latest() # save new ID
            self.stack.set_visible_child_name("main") # return to main screen
        elif val == "Delete":
            if self.text:
                self.text = self.text[:-1]
        else:
            self.text += val
        self.edit_lbl.set_text(f"Sample ID: {self.text}")

class App(Gtk.Application):
    def __init__(self, latest):
        super().__init__(application_id="com.app.sample")
        self.latest = latest

    def do_activate(self):
        MainWindow(self.latest, application=self).present()

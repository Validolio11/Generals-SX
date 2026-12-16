# OUTDATED, do not run: replaced by build_game_ui.py; this script would write the old menus over the new ones.
"""Apply the Generals SX Launcher design system (Contra_S/Docs/Launcher_design.md)
to in-game lobby and game-options menus:
  - LanLobbyMenu.wnd
  - LanGameOptionsMenu.wnd
  - SkirmishGameOptionsMenu.wnd

Palette (Theme):
  Page / Panel:    #232829 -> 35 40 41
  Dark surface:    #1A1E1F -> 26 30 31
  Control / Field: #2F3637 -> 47 54 55
  Border hairline: #3D4648 -> 61 70 72
  Text primary:    #E9EBE6 -> 233 235 230
  Text muted:      #A5ADA8 -> 165 173 168
  Text disabled:   #6E7773 -> 110 119 115
  Olive selected:  #4D5C39 -> 77 92 57
  Olive accent:    #A3B87A -> 163 184 122
  Olive action:    #7F9454 -> 127 148 84
"""
import os
import re
import struct

GAME_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MENUS_DIR = os.path.join(GAME_DIR, "Contra_S", "Gameplay", "Window", "Menus")

# RGBA tuples as strings for .wnd
C_PANEL = "35 40 41 238"
C_DARK = "26 30 31 245"
C_DARK_LIST = "26 30 31 248"
C_CTRL = "47 54 55 245"
C_CTRL_DIS = "35 40 41 180"
C_BORDER = "61 70 72 255"
C_BORDER_SOFT = "52 60 62 255"
C_BORDER_DIS = "48 55 57 180"
C_OLIVE_SEL = "77 92 57 255"
C_OLIVE_ACT = "127 148 84 255"
C_OLIVE_ACT_HI = "147 170 100 255"
C_OLIVE_ACC = "163 184 122 255"
C_TRANSP = "0 0 0 0"

T_MAIN = "233 235 230 255"
T_MUTED = "165 173 168 255"
T_DIS = "110 119 115 255"
T_ACCENT = "163 184 122 255"
T_DARK_SHADOW = "18 22 23 190"


def read_big_file(arc, target):
    if not os.path.exists(arc):
        return None
    with open(arc, "rb") as f:
        hdr = f.read(16)
        if hdr[:4] != b"BIGF":
            return None
        count = struct.unpack(">I", hdr[8:12])[0]
        for _ in range(count):
            off, sz = struct.unpack(">II", f.read(8))
            nb = bytearray()
            while True:
                b = f.read(1)
                if not b or b == b"\x00":
                    break
                nb.append(b[0])
            if nb.decode("latin1").lower() == target.lower():
                f.seek(off)
                return f.read(sz)
    return None


class WndNode:
    def __init__(self, indent):
        self.indent = indent
        self.props = []  # raw lines before CHILD or END
        self.children = []

    def get_prop(self, key):
        pat = re.compile(rf"^\s*{key}\s*=\s*(.*);")
        for l in self.props:
            m = pat.match(l)
            if m:
                return m.group(1).strip()
        return None

    def name(self):
        v = self.get_prop("NAME")
        if v and v.startswith('"') and v.endswith('"'):
            return v[1:-1]
        return ""

    def short_name(self):
        n = self.name()
        return n.split(":")[-1] if ":" in n else n

    def wtype(self):
        return self.get_prop("WINDOWTYPE") or ""

    def text_key(self):
        v = self.get_prop("TEXT")
        if v and v.startswith('"') and v.endswith('"'):
            return v[1:-1]
        return ""

    def set_rect(self, x1, y1, x2, y2):
        new_props = []
        i = 0
        while i < len(self.props):
            l = self.props[i]
            if "SCREENRECT =" in l:
                ind = l[: len(l) - len(l.lstrip())]
                new_props.append(f"{ind}SCREENRECT = UPPERLEFT: {x1} {y1},")
                new_props.append(f"{ind}             BOTTOMRIGHT: {x2} {y2},")
                new_props.append(f"{ind}             CREATIONRESOLUTION: 800 600;")
                i += 1
                while i < len(self.props) and ";" not in self.props[i]:
                    i += 1
                i += 1
            else:
                new_props.append(l)
                i += 1
        self.props = new_props

    def set_status_no_image(self):
        for idx, l in enumerate(self.props):
            m = re.match(r"^(\s*STATUS\s*=\s*)([^;]+)(;.*)$", l)
            if m:
                tokens = [t.strip() for t in m.group(2).split("+") if t.strip() and t.strip() != "IMAGE"]
                if not tokens:
                    tokens = ["ENABLED"]
                self.props[idx] = f"{m.group(1)}{'+'.join(tokens)}{m.group(3)}"
                break

    def set_text_color(self, en=T_MAIN, en_b=T_DARK_SHADOW, dis=T_DIS, dis_b=T_DARK_SHADOW, hi=T_MAIN, hi_b=T_DARK_SHADOW):
        new_props = []
        i = 0
        while i < len(self.props):
            l = self.props[i]
            if "TEXTCOLOR =" in l:
                ind = l[: len(l) - len(l.lstrip())]
                new_props.append(f"{ind}TEXTCOLOR = ENABLED:  {en}, ENABLEDBORDER:  {en_b},")
                new_props.append(f"{ind}            DISABLED: {dis}, DISABLEDBORDER: {dis_b},")
                new_props.append(f"{ind}            HILITE:   {hi}, HILITEBORDER:   {hi_b};")
                i += 1
                while i < len(self.props) and ";" not in self.props[i]:
                    i += 1
                i += 1
            else:
                new_props.append(l)
                i += 1
        self.props = new_props

    def _replace_drawdata(self, key, slots):
        """slots: list of 9 tuples (img, color, border)"""
        key_re = re.compile(rf"^\s*{re.escape(key)}\s*=")
        new_props = []
        i = 0
        while i < len(self.props):
            l = self.props[i]
            if key_re.match(l):
                ind = l[: len(l) - len(l.lstrip())]
                pad = " " * (len(key) + 3)
                for s_i, (img, col, brd) in enumerate(slots):
                    sep = ";" if s_i == len(slots) - 1 else ","
                    if s_i == 0:
                        new_props.append(f"{ind}{key} = IMAGE: {img}, COLOR: {col}, BORDERCOLOR: {brd}{sep}")
                    else:
                        new_props.append(f"{ind}{pad}IMAGE: {img}, COLOR: {col}, BORDERCOLOR: {brd}{sep}")
                while i < len(self.props) and ";" not in self.props[i]:
                    i += 1
                i += 1
            else:
                new_props.append(l)
                i += 1
        self.props = new_props

    def set_flat_draw(self, en_bg, en_brd, hi_bg=None, hi_brd=None, dis_bg=C_CTRL_DIS, dis_brd=C_BORDER_DIS,
                      en_slot1=None, hi_slot1=None, keep_image=False):
        if hi_bg is None:
            hi_bg = en_bg
        if hi_brd is None:
            hi_brd = en_brd
        if not keep_image:
            self.set_status_no_image()
        empty = ("NoImage", C_TRANSP, C_TRANSP)
        en = [("NoImage", en_bg, en_brd)] + [en_slot1 if en_slot1 else empty] + [empty] * 7
        hi = [("NoImage", hi_bg, hi_brd)] + [hi_slot1 if hi_slot1 else empty] + [empty] * 7
        dis = [("NoImage", dis_bg, dis_brd)] + [empty] * 8
        self._replace_drawdata("ENABLEDDRAWDATA", en)
        self._replace_drawdata("HILITEDRAWDATA", hi)
        self._replace_drawdata("DISABLEDDRAWDATA", dis)

    def set_font(self, name, size, bold=0):
        for idx, l in enumerate(self.props):
            if re.match(r"^\s*FONT\s*=", l):
                ind = l[: len(l) - len(l.lstrip())]
                self.props[idx] = f'{ind}FONT = NAME: "{name}", SIZE: {size}, BOLD: {bold};'
                break

    def serialize(self):
        out = [f"{self.indent}WINDOW"]
        out.extend(self.props)
        if self.children:
            for ch in self.children:
                out.append(f"{self.indent}  CHILD")
                out.extend(ch.serialize())
            out.append(f"{self.indent}  ENDALLCHILDREN")
        out.append(f"{self.indent}END")
        return out


def parse_wnd(text):
    lines = text.splitlines()
    header = []
    i = 0
    while i < len(lines) and lines[i].strip() != "WINDOW":
        header.append(lines[i])
        i += 1

    def parse_node(idx):
        assert lines[idx].strip() == "WINDOW", f"Expected WINDOW at {idx}: {lines[idx]}"
        indent = lines[idx][: len(lines[idx]) - len(lines[idx].lstrip())]
        node = WndNode(indent)
        idx += 1
        in_child = False
        while idx < len(lines):
            s = lines[idx].strip()
            if s == "END":
                return node, idx + 1
            elif s == "CHILD":
                in_child = True
                idx += 1
            elif s == "ENDALLCHILDREN":
                in_child = False
                idx += 1
            elif s == "WINDOW":
                ch, idx = parse_node(idx)
                node.children.append(ch)
            else:
                if not in_child:
                    node.props.append(lines[idx])
                idx += 1
        return node, idx

    root, _ = parse_node(i)
    return header, root


def walk(node):
    yield node
    for ch in node.children:
        yield from walk(ch)


def _style_listbox_scrollbar_track(node):
    """Style the flat scrollbar track of a SCROLLLISTBOX/COMBOBOX while preserving button/thumb images."""
    empty = ("NoImage", C_TRANSP, C_TRANSP)
    node._replace_drawdata("LISTBOXENABLEDSLIDERDRAWDATA", [("NoImage", C_DARK, C_BORDER_SOFT)] + [empty] * 8)
    node._replace_drawdata("LISTBOXHILITESLIDERDRAWDATA", [("NoImage", C_DARK, C_OLIVE_ACC)] + [empty] * 8)
    node._replace_drawdata("LISTBOXDISABLEDSLIDERDRAWDATA", [("NoImage", C_CTRL_DIS, C_BORDER_DIS)] + [empty] * 8)


def style_scrollbar_or_list(node):
    """Apply clean flat launcher colors to listbox and its internal scrollbar track."""
    wt = node.wtype()
    if wt == "SCROLLLISTBOX":
        node.set_flat_draw(
            C_DARK_LIST, C_BORDER_SOFT,
            C_DARK_LIST, C_OLIVE_ACC,
            C_CTRL_DIS, C_BORDER_DIS,
            en_slot1=("NoImage", C_OLIVE_SEL, C_OLIVE_ACC),
            hi_slot1=("NoImage", C_OLIVE_SEL, C_OLIVE_ACC),
        )
        node.set_text_color(T_MAIN, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_ACCENT, T_DARK_SHADOW)
    _style_listbox_scrollbar_track(node)


def style_combobox(node, rect=None):
    """Apply launcher design system to a COMBOBOX and its runtime sub-control drawdata."""
    if rect is not None:
        node.set_rect(*rect)

    node.set_flat_draw(C_DARK, C_BORDER, C_DARK, C_OLIVE_ACC, C_CTRL_DIS, C_BORDER_DIS)
    node.set_text_color(T_MAIN, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_ACCENT, T_DARK_SHADOW)

    empty = ("NoImage", C_TRANSP, C_TRANSP)
    node._replace_drawdata(
        "COMBOBOXDROPDOWNBUTTONENABLEDDRAWDATA",
        [("NoImage", C_CTRL, C_BORDER), ("NoImage", C_OLIVE_ACT, C_OLIVE_ACC)] + [empty] * 7,
    )
    node._replace_drawdata(
        "COMBOBOXDROPDOWNBUTTONHILITEDRAWDATA",
        [("NoImage", C_OLIVE_SEL, C_OLIVE_ACC), ("NoImage", C_OLIVE_ACT_HI, T_MAIN)] + [empty] * 7,
    )
    node._replace_drawdata(
        "COMBOBOXDROPDOWNBUTTONDISABLEDDRAWDATA",
        [("NoImage", C_CTRL_DIS, C_BORDER_DIS)] + [empty] * 8,
    )
    node._replace_drawdata("COMBOBOXEDITBOXENABLEDDRAWDATA", [("NoImage", C_DARK, C_BORDER)] + [empty] * 8)
    node._replace_drawdata("COMBOBOXEDITBOXHILITEDRAWDATA", [("NoImage", C_DARK, C_OLIVE_ACC)] + [empty] * 8)
    node._replace_drawdata("COMBOBOXEDITBOXDISABLEDDRAWDATA", [("NoImage", C_CTRL_DIS, C_BORDER_DIS)] + [empty] * 8)
    node._replace_drawdata(
        "COMBOBOXLISTBOXENABLEDDRAWDATA",
        [("NoImage", C_DARK_LIST, C_BORDER_SOFT), ("NoImage", C_OLIVE_SEL, C_OLIVE_ACC)] + [empty] * 7,
    )
    node._replace_drawdata(
        "COMBOBOXLISTBOXHILITEDRAWDATA",
        [("NoImage", C_DARK_LIST, C_OLIVE_ACC), ("NoImage", C_OLIVE_SEL, C_OLIVE_ACC)] + [empty] * 7,
    )
    node._replace_drawdata(
        "COMBOBOXLISTBOXDISABLEDDRAWDATA",
        [("NoImage", C_CTRL_DIS, C_BORDER_DIS)] + [empty] * 8,
    )
    _style_listbox_scrollbar_track(node)


def style_button(node, primary=False, olive=False):
    if primary:
        node.set_flat_draw(C_OLIVE_ACT, C_OLIVE_ACC, C_OLIVE_ACT_HI, T_MAIN, C_CTRL_DIS, C_BORDER_DIS)
        node.set_text_color("20 24 25 255", C_TRANSP, T_DIS, T_DARK_SHADOW, "20 24 25 255", C_TRANSP)
    elif olive:
        node.set_flat_draw(C_OLIVE_SEL, C_OLIVE_ACC, C_OLIVE_ACT, T_MAIN, C_CTRL_DIS, C_BORDER_DIS)
        node.set_text_color(T_MAIN, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_MAIN, T_DARK_SHADOW)
    else:
        node.set_flat_draw(C_CTRL, C_BORDER, C_OLIVE_SEL, C_OLIVE_ACC, C_CTRL_DIS, C_BORDER_DIS)
        node.set_text_color(T_MAIN, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_MAIN, T_DARK_SHADOW)


def style_entry(node):
    node.set_flat_draw(C_DARK, C_BORDER, C_DARK, C_OLIVE_ACC, C_CTRL_DIS, C_BORDER_DIS)
    node.set_text_color(T_MAIN, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_MAIN, T_DARK_SHADOW)


def style_checkbox(node):
    node.set_status_no_image()
    # WIN_COLOR_UNDEFINED ("255 255 255 0") in slot 1 skips drawing "X" when unchecked; slot 2 draws checked "X".
    undef = "255 255 255 0"
    empty = ("NoImage", C_TRANSP, C_TRANSP)
    en = [("NoImage", C_TRANSP, C_TRANSP), ("NoImage", undef, C_BORDER), ("NoImage", C_OLIVE_ACT, C_OLIVE_ACC)] + [empty] * 6
    hi = [("NoImage", C_TRANSP, C_TRANSP), ("NoImage", undef, C_OLIVE_ACC), ("NoImage", C_OLIVE_ACT_HI, T_MAIN)] + [empty] * 6
    dis = [("NoImage", C_TRANSP, C_TRANSP), ("NoImage", undef, C_BORDER_DIS), ("NoImage", C_OLIVE_SEL, C_BORDER_DIS)] + [empty] * 6
    node._replace_drawdata("ENABLEDDRAWDATA", en)
    node._replace_drawdata("HILITEDRAWDATA", hi)
    node._replace_drawdata("DISABLEDDRAWDATA", dis)
    node.set_text_color(T_MAIN, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_ACCENT, T_DARK_SHADOW)


def style_horz_slider(node):
    """Apply clean flat launcher track and olive thumb to HORZSLIDER (preserving SLIDERDATA)."""
    node.set_flat_draw(C_DARK, C_BORDER, C_DARK, C_OLIVE_ACC, C_CTRL_DIS, C_BORDER_DIS)
    empty = ("NoImage", C_TRANSP, C_TRANSP)
    t_en = [("NoImage", C_OLIVE_ACT, C_OLIVE_ACC), ("NoImage", C_OLIVE_SEL, C_OLIVE_ACC)] + [empty] * 7
    t_hi = [("NoImage", C_OLIVE_ACT_HI, T_MAIN), ("NoImage", C_OLIVE_ACT, T_MAIN)] + [empty] * 7
    t_dis = [("NoImage", C_CTRL_DIS, C_BORDER_DIS), ("NoImage", C_CTRL_DIS, C_BORDER_DIS)] + [empty] * 7
    node._replace_drawdata("SLIDERTHUMBENABLEDDRAWDATA", t_en)
    node._replace_drawdata("SLIDERTHUMBHILITEDRAWDATA", t_hi)
    node._replace_drawdata("SLIDERTHUMBDISABLEDDRAWDATA", t_dis)


def make_slot_num_widget(menu_prefix, idx, y1, y2, indent="    "):
    n = WndNode(indent)
    ind = indent + "  "
    n.props = [
        f"{ind}WINDOWTYPE = STATICTEXT;",
        f"{ind}SCREENRECT = UPPERLEFT: 48 {y1},",
        f"{ind}             BOTTOMRIGHT: 64 {y2},",
        f"{ind}             CREATIONRESOLUTION: 800 600;",
        f'{ind}NAME = "{menu_prefix}:StaticTextSlotNum{idx}";',
        f"{ind}STATUS = ENABLED+NOINPUT+NOFOCUS;",
        f"{ind}STYLE = STATICTEXT;",
        f'{ind}SYSTEMCALLBACK = "[None]";',
        f'{ind}INPUTCALLBACK = "[None]";',
        f'{ind}TOOLTIPCALLBACK = "[None]";',
        f'{ind}DRAWCALLBACK = "[None]";',
        f'{ind}FONT = NAME: "Arial", SIZE: 11, BOLD: 1;',
        f'{ind}HEADERTEMPLATE = "[NONE]";',
        f"{ind}TOOLTIPDELAY = -1;",
        f"{ind}TEXTCOLOR = ENABLED:  {T_ACCENT}, ENABLEDBORDER:  {T_DARK_SHADOW},",
        f"{ind}            DISABLED: {T_DIS}, DISABLEDBORDER: {T_DARK_SHADOW},",
        f"{ind}            HILITE:   {T_ACCENT}, HILITEBORDER:   {T_DARK_SHADOW};",
        f"{ind}ENABLEDDRAWDATA = IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0,",
        f"{ind}                  IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0,",
        f"{ind}                  IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0,",
        f"{ind}                  IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0,",
        f"{ind}                  IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0,",
        f"{ind}                  IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0,",
        f"{ind}                  IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0,",
        f"{ind}                  IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0,",
        f"{ind}                  IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0;",
        f"{ind}DISABLEDDRAWDATA = IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0,",
        f"{ind}                   IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0,",
        f"{ind}                   IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0,",
        f"{ind}                   IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0,",
        f"{ind}                   IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0,",
        f"{ind}                   IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0,",
        f"{ind}                   IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0,",
        f"{ind}                   IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0,",
        f"{ind}                   IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0;",
        f"{ind}HILITEDRAWDATA = IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0,",
        f"{ind}                 IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0,",
        f"{ind}                 IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0,",
        f"{ind}                 IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0,",
        f"{ind}                 IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0,",
        f"{ind}                 IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0,",
        f"{ind}                 IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0,",
        f"{ind}                 IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0,",
        f"{ind}                 IMAGE: NoImage, COLOR: 0 0 0 0, BORDERCOLOR: 0 0 0 0;",
        f"{ind}STATICTEXTDATA = CENTERED: 1;",
    ]
    return n


def transform_lan_lobby():
    data = None
    for arc in ["!!ContraXBeta2_Patch1.ctr", "!!ContraXBeta2_Patch1.big", "!ContraXBeta2_Window.ctr", "!ContraXBeta2_Window.big"]:
        data = read_big_file(os.path.join(GAME_DIR, arc), r"Window\Menus\LanLobbyMenu.wnd")
        if data:
            break
    assert data is not None, "Could not find LanLobbyMenu.wnd in Contra archives"
    header, root = parse_wnd(data.decode("latin1"))

    parent = root.children[0]  # GadgetParent
    parent.set_rect(36, 34, 764, 566)
    parent.set_flat_draw(C_PANEL, C_BORDER)

    # Identify unnamed static texts by their TEXT key
    for ch in parent.children:
        sn = ch.short_name()
        tk = ch.text_key()
        if sn == "Line":
            ch.set_rect(36, 76, 764, 77)
            ch.set_flat_draw(C_BORDER, C_BORDER)
        elif sn == "Clock":
            ch.set_rect(632, 44, 746, 68)
            ch.set_flat_draw(C_DARK, C_BORDER_SOFT)
            ch.set_text_color(T_MUTED, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_ACCENT, T_DARK_SHADOW)
        elif sn == "TextEntryPlayerName":
            ch.set_rect(104, 86, 314, 112)
            style_entry(ch)
        elif sn == "ButtonClear":
            ch.set_rect(322, 86, 396, 112)
            style_button(ch)
        elif sn == "ListboxGames":
            ch.set_rect(54, 144, 314, 496)
            style_scrollbar_or_list(ch)
        elif sn == "StaticTextGameInfo":
            ch.set_rect(326, 144, 568, 300)
            ch.set_flat_draw(C_DARK, C_BORDER_SOFT)
            ch.set_text_color(T_MAIN, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_ACCENT, T_DARK_SHADOW)
        elif sn == "ListboxPlayers":
            ch.set_rect(580, 144, 746, 300)
            style_scrollbar_or_list(ch)
        elif sn == "ListboxChatWindowLanLobby":
            ch.set_rect(326, 310, 746, 462)
            style_scrollbar_or_list(ch)
        elif sn == "TextEntryChat":
            ch.set_rect(326, 470, 700, 496)
            style_entry(ch)
        elif sn == "ButtonEmote":
            ch.set_rect(708, 470, 746, 496)
            style_button(ch)
        elif sn == "ButtonHost":
            ch.set_rect(54, 512, 218, 548)
            style_button(ch, primary=True)
        elif sn == "ButtonJoin":
            ch.set_rect(230, 512, 394, 548)
            style_button(ch, olive=True)
        elif sn == "ButtonDirectConnect":
            ch.set_rect(406, 512, 570, 548)
            style_button(ch)
        elif sn == "ButtonBack":
            ch.set_rect(582, 512, 746, 548)
            style_button(ch)
        elif ch.wtype() == "STATICTEXT" and sn == "":
            ch.set_flat_draw(C_TRANSP, C_TRANSP)
            if "Lobby" in tk or "LAN" in tk:
                ch.set_rect(54, 42, 610, 72)
                ch.set_text_color(T_MAIN, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_MAIN, T_DARK_SHADOW)
            elif "Name" in tk or "Nick" in tk:
                ch.set_rect(54, 88, 100, 110)
                ch.set_text_color(T_MUTED, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_MUTED, T_DARK_SHADOW)
            elif "Games" in tk:
                ch.set_rect(54, 122, 314, 142)
                ch.set_text_color(T_MUTED, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_MUTED, T_DARK_SHADOW)
            elif "GameInfo" in tk or "Info" in tk:
                ch.set_rect(326, 122, 568, 142)
                ch.set_text_color(T_MUTED, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_MUTED, T_DARK_SHADOW)
            elif "Players" in tk:
                ch.set_rect(580, 122, 746, 142)
                ch.set_text_color(T_MUTED, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_MUTED, T_DARK_SHADOW)

    out_path = os.path.join(MENUS_DIR, "LanLobbyMenu.wnd")
    out_text = "\r\n".join(header + root.serialize()) + "\r\n"
    open(out_path, "wb").write(out_text.encode("latin1"))
    print(f"Wrote {out_path} ({len(out_text)} bytes)")


def transform_game_options(filename, is_skirmish=False):
    path = os.path.join(MENUS_DIR, filename)
    text = open(path, "rb").read().decode("latin1")
    header, root = parse_wnd(text)
    parent = root.children[0]  # GadgetParent / SubParent
    parent.set_rect(36, 34, 764, 566)
    parent.set_flat_draw(C_PANEL, C_BORDER)

    # Remove previously added StaticTextSlotNum* if re-running script
    parent.children = [c for c in parent.children if not c.short_name().startswith("StaticTextSlotNum")]

    # Row geometry for 8 players
    def row_y(idx):
        y1 = 108 + idx * 25
        return y1, y1 + 22

    for ch in parent.children:
        sn = ch.short_name()
        tk = ch.text_key()
        if sn == "Line":
            ch.set_rect(36, 76, 764, 77)
            ch.set_flat_draw(C_BORDER, C_BORDER)
        elif sn == "StaticTextTitle":
            ch.set_rect(54, 42, 610, 72)
            ch.set_flat_draw(C_TRANSP, C_TRANSP)
            ch.set_text_color(T_MAIN, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_MAIN, T_DARK_SHADOW)
        elif sn == "Clock":
            ch.set_rect(632, 44, 746, 68)
            ch.set_flat_draw(C_DARK, C_BORDER_SOFT)
            ch.set_text_color(T_MUTED, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_ACCENT, T_DARK_SHADOW)
        elif sn == "StaticTextPlayers":
            ch.set_rect(88, 86, 236, 104)
            ch.set_flat_draw(C_TRANSP, C_TRANSP)
            ch.set_text_color(T_MUTED, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_MUTED, T_DARK_SHADOW)
        elif sn == "StaticTextColor":
            ch.set_rect(242, 86, 314, 104)
            ch.set_flat_draw(C_TRANSP, C_TRANSP)
            ch.set_text_color(T_MUTED, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_MUTED, T_DARK_SHADOW)
        elif sn == "StaticTextFaction":
            ch.set_rect(320, 86, 502, 104)
            ch.set_flat_draw(C_TRANSP, C_TRANSP)
            ch.set_text_color(T_MUTED, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_MUTED, T_DARK_SHADOW)
        elif sn == "StaticTextTeam":
            ch.set_rect(508, 86, 572, 104)
            ch.set_flat_draw(C_TRANSP, C_TRANSP)
            ch.set_text_color(T_MUTED, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_MUTED, T_DARK_SHADOW)
        elif sn == "StaticTextMapPreview":
            ch.set_rect(586, 86, 746, 104)
            ch.set_flat_draw(C_TRANSP, C_TRANSP)
            ch.set_text_color(T_MUTED, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_MUTED, T_DARK_SHADOW)
        elif sn == "MapWindow":
            ch.set_rect(586, 108, 746, 250)
            # Keep image for map preview, only update border color
            for idx_l, l in enumerate(ch.props):
                if "BORDERCOLOR:" in l:
                    ch.props[idx_l] = re.sub(r"BORDERCOLOR:\s*\d+\s+\d+\s+\d+\s+\d+", f"BORDERCOLOR: {C_BORDER}", l)
        elif sn == "TextEntryMapDisplay":
            ch.set_rect(586, 254, 746, 274)
            ch.set_flat_draw(C_TRANSP, C_TRANSP)
            ch.set_text_color(T_MAIN, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_MAIN, T_DARK_SHADOW)
        elif sn == "ButtonSelectMap":
            ch.set_rect(586, 280, 662, 306)
            style_button(ch)
        elif sn == "ButtonRandomMap":
            ch.set_rect(670, 280, 746, 306)
            style_button(ch, olive=True)
        elif sn == "TextEntryPlayerName" and is_skirmish:
            y1, y2 = row_y(0)
            ch.set_rect(88, y1, 236, y2)
            style_entry(ch)
        elif re.match(r"^ButtonAccept(\d)$", sn):
            i = int(sn[-1])
            y1, y2 = row_y(i)
            ch.set_rect(66, y1 + 2, 84, y2 - 2)
        elif re.match(r"^ComboBoxPlayer(\d)$", sn):
            i = int(sn[-1])
            y1, y2 = row_y(i)
            style_combobox(ch, (88, y1, 236, y2))
        elif re.match(r"^ComboBoxColor(\d)$", sn):
            i = int(sn[-1])
            y1, y2 = row_y(i)
            style_combobox(ch, (242, y1, 314, y2))
        elif re.match(r"^ComboBoxPlayerTemplate(\d)$", sn):
            i = int(sn[-1])
            y1, y2 = row_y(i)
            style_combobox(ch, (320, y1, 502, y2))
        elif re.match(r"^ComboBoxTeam(\d)$", sn):
            i = int(sn[-1])
            y1, y2 = row_y(i)
            style_combobox(ch, (508, y1, 572, y2))
        elif sn == "ComboBoxStartingCash":
            style_combobox(ch, (108, 320, 186, 344))
        elif sn == "StaticTextGameSpeed":
            ch.set_rect(198, 320, 272, 344)
            ch.set_flat_draw(C_TRANSP, C_TRANSP)
            ch.set_text_color(T_MUTED, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_MUTED, T_DARK_SHADOW)
        elif sn == "ComboBoxGameSpeed":
            style_combobox(ch, (276, 320, 350, 344))
        elif sn == "SliderGameSpeed":
            ch.set_rect(276, 320, 350, 344)
            style_horz_slider(ch)
        elif sn == "CheckboxLimitSuperweapons":
            ch.set_rect(364, 320, 496, 344)
            style_checkbox(ch)
        elif sn == "CheckboxContraSXHardRank":
            ch.set_rect(504, 320, 628, 344)
            style_checkbox(ch)
        elif sn == "ListboxChatWindowLanGame":
            ch.set_rect(54, 356, 572, 466)
            style_scrollbar_or_list(ch)
        elif sn == "TextEntryChat":
            ch.set_rect(54, 472, 526, 498)
            style_entry(ch)
        elif sn == "ButtonEmote":
            ch.set_rect(534, 472, 572, 498)
            style_button(ch)
        elif sn == "NoticeBorder":
            ch.set_rect(586, 356, 746, 498)
            ch.set_flat_draw(C_DARK, C_BORDER_SOFT)
        elif sn == "StaticNoticeHeader":
            ch.set_rect(592, 362, 740, 398)
            ch.set_flat_draw(C_TRANSP, C_TRANSP)
            ch.set_text_color(T_ACCENT, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_ACCENT, T_DARK_SHADOW)
        elif sn == "StaticNoticeText":
            ch.set_rect(592, 400, 740, 494)
            ch.set_flat_draw(C_TRANSP, C_TRANSP)
            ch.set_text_color(T_MUTED, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_MUTED, T_DARK_SHADOW)
        elif sn == "ButtonStart":
            ch.set_rect(54, 512, 240, 548)
            style_button(ch, primary=True)
        elif sn == "ButtonBack":
            ch.set_rect(586, 512, 746, 548)
            style_button(ch)
        elif ch.wtype() == "STATICTEXT" and "StartingMoney" in tk:
            ch.set_rect(54, 320, 104, 344)
            ch.set_flat_draw(C_TRANSP, C_TRANSP)
            ch.set_text_color(T_MUTED, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_MUTED, T_DARK_SHADOW)

    # Add 8 slot number labels (1..8) beside each player row
    for i in range(8):
        y1, y2 = row_y(i)
        parent.children.append(make_slot_num_widget(filename, i, y1, y2))

    out_text = "\r\n".join(header + root.serialize()) + "\r\n"
    open(path, "wb").write(out_text.encode("latin1"))
    print(f"Wrote {path} ({len(out_text)} bytes)")


def transform_main_menu():
    data = None
    for arc in ["!!ContraXBeta2_Patch1.ctr", "!!ContraXBeta2_Patch1.big", "!ContraXBeta2_Window.ctr", "!ContraXBeta2_Window.big"]:
        data = read_big_file(os.path.join(GAME_DIR, arc), r"Window\Menus\MainMenu.wnd")
        if data:
            break
    assert data is not None, "Could not find MainMenu.wnd in Contra archives"
    header, root = parse_wnd(data.decode("latin1"))

    primary_buttons = {"ButtonSinglePlayer", "ButtonSkirmish", "ButtonNetwork"}
    olive_buttons = {"ButtonMultiplayer", "ButtonChallenge", "ButtonOnline", "ButtonLoadGame", "ButtonReplay"}
    map_borders = {"MapBorder", "MapBorder1", "MapBorder2", "MapBorder3", "MapBorder4"}
    earth_maps = {"EarthMap", "EarthMap1", "EarthMap2", "EarthMap3", "EarthMap4"}

    for node in walk(root):
        sn = node.short_name()
        wt = node.wtype()
        if sn in map_borders:
            node.set_flat_draw(C_PANEL, C_BORDER)
        elif sn in earth_maps:
            node.set_flat_draw(C_TRANSP, C_TRANSP)
        elif sn == "DifficultyInfoBorder":
            node.set_flat_draw(C_DARK, C_BORDER_SOFT)
        elif sn == "StaticTextDifficultyInfoHeader":
            node.set_flat_draw(C_TRANSP, C_TRANSP)
            node.set_text_color(T_ACCENT, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_ACCENT, T_DARK_SHADOW)
        elif sn == "StaticTextDifficultyInfo":
            node.set_flat_draw(C_TRANSP, C_TRANSP)
            node.set_text_color(T_MUTED, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_MUTED, T_DARK_SHADOW)
        elif sn == "StaticTextSelectDifficulty":
            node.set_flat_draw(C_TRANSP, C_TRANSP)
            node.set_text_color(T_MAIN, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_MAIN, T_DARK_SHADOW)
        elif wt == "PUSHBUTTON":
            if sn in primary_buttons:
                style_button(node, primary=True)
            elif sn in olive_buttons:
                style_button(node, olive=True)
            else:
                style_button(node)

    out_path = os.path.join(MENUS_DIR, "MainMenu.wnd")
    out_text = "\r\n".join(header + root.serialize()) + "\r\n"
    open(out_path, "wb").write(out_text.encode("latin1"))
    print(f"Wrote {out_path} ({len(out_text)} bytes)")


def transform_options_menu():
    path = os.path.join(MENUS_DIR, "OptionsMenu.wnd")
    text = open(path, "rb").read().decode("latin1")
    header, root = parse_wnd(text)

    # Root dim backdrop
    root.set_flat_draw("14 17 18 165", C_TRANSP)

    card_containers = {"VideoParent", "AudioParent", "ScrollParent", "NetworkParent", "LowResWin", "ParticleCapWin"}
    divider_names = {
        "Line", "Line1", "Line2", "Line3", "Line4",
        "AdvanceOptionsLine", "ToggleOnOffLine", "LowResLine", "ParticleCapLine",
    }
    section_headers = {
        "GUI:DisplayOptions", "GUI:AudioOptions", "GUI:ControlOptions", "GUI:NetworkOptions",
        "GUI:AdvancedOptionsToggleOnOff", "GUI:LowResSlider", "GUI:ParticleCap",
    }
    title_headers = {"GUI:Options", "GUI:AdvanceDisplayOptions"}

    def style_opt_node(node):
        sn = node.short_name()
        wt = node.wtype()
        tk = node.text_key()

        if wt == "COMBOBOX":
            style_combobox(node)
            return  # children already styled by style_combobox

        if sn == "OptionsMenuParentOld":
            node.set_flat_draw("35 40 41 244", C_BORDER)
        elif sn == "WinAdvancedDisplayOptions":
            node.set_flat_draw("35 40 41 250", C_BORDER)
        elif sn in card_containers:
            node.set_flat_draw("26 30 31 190", C_BORDER_SOFT)
        elif wt == "USER" and sn == "" and node is not root:
            # Unnamed toggle-on-off container inside WinAdvancedDisplayOptions
            node.set_flat_draw("26 30 31 200", C_BORDER_SOFT)
        elif sn in divider_names:
            node.set_flat_draw(C_BORDER, C_BORDER)
        elif wt == "HORZSLIDER":
            style_horz_slider(node)
            return
        elif wt == "CHECKBOX":
            style_checkbox(node)
            return
        elif wt == "ENTRYFIELD":
            style_entry(node)
            return
        elif wt == "PUSHBUTTON":
            if sn in ("ButtonAccept", "ButtonAdvanceAccept"):
                style_button(node, primary=True)
            elif sn == "ButtonFirewallRefresh":
                style_button(node, olive=True)
            else:
                style_button(node)
            return
        elif wt == "RADIOBUTTON":
            style_button(node)
            return
        elif wt == "STATICTEXT":
            node.set_flat_draw(C_TRANSP, C_TRANSP)
            if tk in title_headers:
                node.set_text_color(T_MAIN, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_MAIN, T_DARK_SHADOW)
            elif tk in section_headers:
                node.set_text_color(T_ACCENT, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_ACCENT, T_DARK_SHADOW)
            else:
                node.set_text_color(T_MUTED, T_DARK_SHADOW, T_DIS, T_DARK_SHADOW, T_MAIN, T_DARK_SHADOW)
            return

        for ch in node.children:
            style_opt_node(ch)

    for ch in root.children:
        style_opt_node(ch)

    out_text = "\r\n".join(header + root.serialize()) + "\r\n"
    open(path, "wb").write(out_text.encode("latin1"))
    print(f"Wrote {path} ({len(out_text)} bytes)")


if __name__ == "__main__":
    transform_main_menu()
    transform_options_menu()
    transform_lan_lobby()
    transform_game_options("LanGameOptionsMenu.wnd", is_skirmish=False)
    transform_game_options("SkirmishGameOptionsMenu.wnd", is_skirmish=True)

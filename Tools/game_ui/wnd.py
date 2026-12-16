# Contra SX: reading, changing and writing the game's .wnd layouts for build_game_ui.py.
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'src')
PAGE = (1280, 720)


class Node:
    def __init__(self):
        self.props, self.children, self.done = [], [], False

    def get(self, key):
        m = next((p for p in self.props if p[0] == key), None)
        return m[1] if m else ''

    def set(self, key, value):
        for p in self.props:
            if p[0] == key:
                p[1] = value
                return
        self.props.append([key, value])

    def drop(self, *keys):
        self.props = [p for p in self.props if p[0] not in keys]

    @property
    def name(self):
        return self.get('NAME').strip('"').split(':')[-1]

    @property
    def text(self):
        return self.get('TEXT').strip('"')

    @property
    def kind(self):
        return self.get('WINDOWTYPE')

    @property
    def status(self):
        return [t.strip() for t in self.get('STATUS').split('+') if t.strip()]

    def walk(self):
        yield self
        for c in self.children:
            yield from c.walk()


def parse(text):
    lines = [l.strip() for l in text.splitlines()]
    first = lines.index('WINDOW')
    pos = [first + 1]

    def window():
        node, value = Node(), None
        while True:
            l = lines[pos[0]]
            pos[0] += 1
            if value is None:
                if l == 'END':
                    return node
                if l == 'WINDOW':
                    node.children.append(window())
                    continue
                if l in ('CHILD', 'ENDALLCHILDREN', ''):
                    continue
                key, value = [p.strip() for p in l.split('=', 1)]
            else:
                value += ' ' + l
            if value.endswith(';'):
                node.props.append([key, re.sub(r'\s+', ' ', value[:-1]).strip()])
                value = None
    return lines[:first], window()


def write(header, root):
    out = list(header)

    def window(node, pad):
        out.append(pad + 'WINDOW')
        out.extend('%s  %s = %s;' % (pad, k, v) for k, v in node.props)
        for c in node.children:
            out.append(pad + '  CHILD')
            window(c, pad + '  ')
        if node.children:
            out.append(pad + '  ENDALLCHILDREN')
        out.append(pad + 'END')
    window(root, '')
    return '\r\n'.join(out) + '\r\n'


def strip_pictures(root):
    # the launcher look has no use for the old pictures and colours (95 % of a file)
    for n in root.walk():
        n.props = [p for p in n.props if not p[0].endswith('DRAWDATA') or p[0] == 'ENABLEDDRAWDATA' and 'IMAGE' in n.status and (n.kind == 'USER' or n.kind == 'CHECKBOX' and 'NOINPUT' in n.status)]
    return root


class Screen:
    """One .wnd file. at() places a window on the 1280x720 page and gives it a style of ContraSXTheme.h."""

    def __init__(self, name, folder='Menus', anchor=''):
        self.name, self.folder, self.anchor = name, folder, anchor
        with open(os.path.join(SRC, name + '.wnd'), encoding='latin1') as f:
            self.header, self.root = parse(f.read())

    def find(self, key):
        """key: short name, '=GUI:Label' for a window without a name, '#3' for the third window of the file, or a node"""
        if isinstance(key, Node):
            return key
        all_ = list(self.root.walk())
        if key.startswith('#'):
            return all_[int(key[1:])]
        hits = [n for n in all_ if (n.text == key[1:] and not n.name if key.startswith('=') else n.name.lower() == key.lower())]
        if len(hits) != 1:
            raise SystemExit('%s: %d windows are called %s' % (self.name, len(hits), key))
        return hits[0]

    def picture(self, key, image):
        """a picture of its own for a window; the menu code may put another one over it"""
        none = 'IMAGE: NoImage, COLOR: 255 255 255 0, BORDERCOLOR: 255 255 255 0'
        self.find(key).props.insert(4, ['ENABLEDDRAWDATA', ', '.join(['IMAGE: %s, COLOR: 255 255 255 0, BORDERCOLOR: 255 255 255 0' % image] + [none] * 8)])

    def place(self, node, x, y, w, h, full=False):
        res = (800, 600) if full else PAGE
        v = 'UPPERLEFT: %d %d, BOTTOMRIGHT: %d %d, CREATIONRESOLUTION: %d %d' % ((x, y, x + w, y + h) + res)
        if self.anchor and not full:
            v += ' ANCHOR: ' + self.anchor
        node.set('SCREENRECT', v)

    def look(self, node, style, draw=()):
        node.drop('SXDRAW', 'SXSTYLE')
        if not style.startswith('Keep'):
            if node.get('DRAWCALLBACK') not in ('', '"[None]"'):
                node.set('DRAWCALLBACK', '"[None]"')
            node.set('STATUS', '+'.join([t for t in node.status if t not in ('BORDER', 'SEE_THRU') and (t != 'IMAGE' or 'Picture' in style)] or ['ENABLED']))
            node.drop('ENABLEDDRAWDATA')
        node.drop('HEADERTEMPLATE')
        for d in draw:
            node.props.append(['SXDRAW', d])
        node.props.append(['SXSTYLE', style.replace('Keep', 'Panel')])
        node.done = True

    def at(self, key, x, y, w, h, style='Panel', *draw, text=None, full=False, tip=None):
        node = self.find(key)
        self.place(node, x, y, w, h, full)
        self.look(node, style, draw)
        if text is not None:
            node.set('TEXT', '"%s"' % text)
        if tip is not None:
            node.set('TOOLTIPTEXT', '"%s"' % tip)
        return node

    def full(self, key, *draw, style='Panel'):
        draw = (['anchor ' + self.anchor] if self.anchor else []) + list(draw)
        return self.at(key, 0, 0, 800, 600, style, *draw, full=True)

    def gone(self, *keys):
        for k in keys:
            node = self.find(k)
            for n in node.walk():
                self.look(n, 'Gone')
                n.set('STATUS', '+'.join(dict.fromkeys(n.status + ['HIDDEN'])))

    def columns(self, key, *percent):
        n = self.find(key)
        widths = iter(percent)
        n.set('LISTBOXDATA', re.sub(r'COLUMNSWIDTH: \d+', lambda m: 'COLUMNSWIDTH: %d' % next(widths), n.get('LISTBOXDATA')))

    def rest_gone(self):
        self.gone(*[n for n in self.root.walk() if not n.done and not any(c.done for c in n.walk())])

    def add(self, parent, kind, name, x, y, w, h, style, *draw, text='', status='ENABLED', data=''):
        parent = self.find(parent)
        node = Node()
        if name and ':' not in name:
            name = '%s.wnd:%s' % (self.name, name)
        types = {'STATICTEXT': 'GadgetStaticText', 'PUSHBUTTON': 'GadgetPushButton', 'CHECKBOX': 'GadgetCheckBox'}
        node.props = [['WINDOWTYPE', kind], ['SCREENRECT', ''], ['NAME', '"%s"' % name], ['STATUS', status], ['STYLE', kind],
                      ['SYSTEMCALLBACK', '"[None]"'], ['INPUTCALLBACK', '"[None]"'], ['TOOLTIPCALLBACK', '"[None]"'], ['DRAWCALLBACK', '"[None]"'],
                      ['FONT', 'NAME: "Arial", SIZE: 10, BOLD: 0'], ['TOOLTIPDELAY', '-1']]
        if text:
            node.props.append(['TEXT', '"%s"' % text])
        if kind == 'STATICTEXT':
            node.props.append(['STATICTEXTDATA', 'CENTERED: 0'])
        self.place(node, x, y, w, h)
        self.look(node, style, draw)
        parent.children.append(node)
        return node

    def move(self, key, parent):
        node = self.find(key)
        for n in self.root.walk():
            if node in n.children:
                n.children.remove(node)
        self.find(parent).children.append(node)
        return node

    def lists_on_top(self):
        """The game draws later windows over earlier ones (and gives them the click), so a combo box has to come after
        everything its open list covers. Windows that start hidden (popups over the page) keep their place."""
        def box(n):
            return [int(v) for v in re.findall(r'\d+', n.get('SCREENRECT'))]

        for parent in self.root.walk():
            kids = parent.children
            for c in sorted((n for n in kids if n.kind == 'COMBOBOX'), key=lambda n: -box(n)[1]):      # the lowest first
                x0, y0, x1, y1, *page = box(c)
                rows = re.search(r'MAXDISPLAY: (\d+)', c.get('COMBOBOXDATA'))
                end = y1 + (y1 - y0) * int(rows.group(1) if rows else 5)
                under = [i for i, n in enumerate(kids) if n is not c and 'HIDDEN' not in n.status and box(n)[4:] == page
                         and box(n)[0] < x1 and box(n)[2] > x0 and box(n)[1] < end and box(n)[3] > y1]
                if under and max(under) > kids.index(c):
                    kids.insert(max(under), kids.pop(kids.index(c)))

    def finish(self):
        self.lists_on_top()
        left = [n for n in self.root.walk() if not n.done]
        if left:
            print('  %s: not placed: %s' % (self.name, ', '.join('%s %s' % (n.kind, n.name or n.text or '?') for n in left)))
        return write(self.header, self.root).encode('latin1')
